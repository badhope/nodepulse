"""Platform unlock probes and a lightweight download-speed probe for NodePulse.

Clean-room implementation based on public HTTP endpoints and protocol behaviour
observed from the reference projects (subs-check, clash-speedtest, FullTClash);
no GPL/AGPL source code is copied into this MIT project.
"""
from __future__ import annotations

import json
import re
import secrets
import time
import urllib.parse

import pycountry
import requests

try:
    import socks  # PySocks, BSD-3-Clause
except Exception:  # pragma: no cover
    socks = None

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
IOS_CHATGPT_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 ChatGPT/3.0"
)

PLATFORMS = [
    {"id": "chatgpt", "name": "ChatGPT", "short": "GPT"},
    {"id": "claude", "name": "Claude", "short": "CL"},
    {"id": "gemini", "name": "Gemini", "short": "GM"},
    {"id": "youtube", "name": "YouTube", "short": "YT"},
    {"id": "netflix", "name": "Netflix", "short": "NF"},
    {"id": "disney", "name": "Disney+", "short": "D+"},
    {"id": "spotify", "name": "Spotify", "short": "SP"},
    {"id": "tiktok", "name": "TikTok", "short": "TT"},
    {"id": "wikipedia", "name": "Wikipedia", "short": "WK"},
    {"id": "bilibili", "name": "Bilibili", "short": "BL"},
]
PLATFORM_IDS = [p["id"] for p in PLATFORMS]

CLAUDE_BLOCKED = {"AF", "BY", "CN", "CU", "HK", "IR", "KP", "MO", "RU", "SY"}
CHATGPT_BLOCKED = {"CN", "HK", "MO", "RU", "BY", "IR", "KP", "SY", "CU", "VE"}
GEMINI_BLOCKED = {"CHN", "RUS", "BLR", "CUB", "IRN", "PRK", "SYR", "HKG", "MAC"}
GEMINI_BLOCKED2 = {"CN", "RU", "BY", "CU", "IR", "KP", "SY", "HK", "MO"}

SPEED_TEST_URLS = [
    "https://dl.google.com/chrome/mac/universal/stable/GGRO/googlechrome.dmg",
    "https://speed.cloudflare.com/__down?bytes=1500000",
]
SPEED_MAX_BYTES = 1_500_000
SPEED_MIN_BYTES = 64 * 1024
SPEED_UPLOAD_URL = "https://speed.cloudflare.com/__up"
SPEED_UPLOAD_BYTES = 512 * 1024

_TRACE_LOC_RE = re.compile(r"\bloc=([A-Za-z]{2})\b")
_YOUTUBE_REGION_RES = [
    re.compile(r'"INNERTUBE_CONTEXT_GL"\s*:\s*"([A-Za-z]{2})"'),
    re.compile(r'id=["\']country-code["\'][^>]*>\s*([A-Za-z]{2,3})\s*<'),
    re.compile(r'"GL"\s*:\s*"([A-Za-z]{2})"'),
    re.compile(r'"countryCode"\s*:\s*"([A-Za-z]{2})"'),
    re.compile(r'"country_code"\s*:\s*"([A-Za-z]{2})"'),
]
_GEMINI_RE = re.compile(r',2,1,200,"([A-Z]{3})"')
_SPOTIFY_COUNTRY_RE = re.compile(r'"countryCode"\s*:\s*"([A-Za-z]{2})"')
_TIKTOK_REGION_RE = re.compile(r'"(?:region|countryCode)"\s*:\s*"([A-Za-z-]+)"')


def make_session(port: int) -> requests.Session:
    sess = requests.Session()
    sess.trust_env = False
    proxy = f"http://127.0.0.1:{int(port)}"
    sess.proxies = {"http": proxy, "https": proxy}
    sess.headers.update({"User-Agent": DEFAULT_UA, "Accept-Language": "en-US,en;q=0.9"})
    return sess


def _read(resp, limit: int = 400_000) -> str:
    chunks: list[bytes] = []
    total = 0
    for chunk in resp.iter_content(16384):
        if not chunk:
            continue
        chunks.append(chunk)
        total += len(chunk)
        if total >= limit:
            break
    return b"".join(chunks).decode("utf-8", "ignore")


def _trace_text(session: requests.Session, url: str, timeout: float) -> str:
    try:
        with session.get(url, timeout=timeout, stream=True) as r:
            if r.status_code == 200:
                return _read(r, 8192)
    except Exception:
        pass
    return ""


def _is_country(code: str) -> bool:
    return bool(code and len(code) == 2 and pycountry.countries.get(alpha_2=code))


def parse_trace_region(text: str) -> str:
    m = _TRACE_LOC_RE.search(text or "")
    return m.group(1).upper() if m else ""


def parse_youtube_region(html: str) -> str:
    for rx in _YOUTUBE_REGION_RES:
        m = rx.search(html or "")
        if m and len(m.group(1)) == 2:
            return m.group(1).upper()
    return ""


def parse_gemini_region(html: str) -> str:
    text = html or ""
    # 2026 page config: "vXmutd":"%.@.\"US\",\"ZZ\",\"...\"]" (first field is region)
    idx = text.find('"vXmutd"')
    if idx >= 0:
        ctx = text[idx:idx + 140]
        m = re.search(r'\\?"([A-Z]{2})\\?"', ctx)
        if m:
            code = m.group(1).upper()
            if _is_country(code) and code not in GEMINI_BLOCKED2:
                return code
    m = _GEMINI_RE.search(text)
    if not m:
        return ""
    alpha3 = m.group(1).upper()
    if alpha3 in GEMINI_BLOCKED:
        return ""
    country = pycountry.countries.get(alpha_3=alpha3)
    if not country:
        return ""
    return country.alpha_2 if country.alpha_2 not in GEMINI_BLOCKED2 else ""


def parse_netflix_region(location: str) -> str:
    if not location:
        return ""
    try:
        parsed = urllib.parse.urlparse(location)
    except Exception:
        return ""
    host = (parsed.hostname or "").lower()
    if host and host != "netflix.com" and not host.endswith(".netflix.com"):
        return ""
    path = (parsed.path or "").lower()
    segment = path.lstrip("/").split("/", 1)[0]
    if not segment or segment == "title":
        return ""
    if "-" in segment:
        tail = segment.rsplit("-", 1)[-1].upper()
        return tail if _is_country(tail) else ""
    code = segment.upper()
    return code if _is_country(code) else ""


def parse_spotify_region(final_url: str, body: str) -> str:
    try:
        path = urllib.parse.urlparse(final_url or "").path.lower()
    except Exception:
        path = ""
    segment = path.lstrip("/").split("/", 1)[0]
    if len(segment) == 2 and segment.isalpha() and _is_country(segment.upper()):
        return segment.upper()
    if "not available in your country" in (body or "").lower():
        return ""
    m = _SPOTIFY_COUNTRY_RE.search(body or "")
    code = m.group(1).upper() if m else ""
    return code if _is_country(code) else ""


def parse_tiktok_region(body: str) -> str:
    text = body or ""
    trace = parse_trace_region(text)
    if trace:
        return trace
    m = _TIKTOK_REGION_RE.search(text)
    if not m:
        return ""
    raw = m.group(1).split("-", 1)[0].upper()
    return raw if _is_country(raw) else ""


def _openai_ok_body(body: str) -> bool:
    low = (body or "").lower()
    return not any(x in low for x in (
        "unsupported_country", "unable to load site", "disallowed isp",
        "sorry, you have been blocked",
    ))


def _netflix_title_location_ok(loc: str) -> bool:
    if not loc:
        return False
    try:
        parsed = urllib.parse.urlparse(loc)
    except Exception:
        return False
    host = (parsed.hostname or "").lower()
    if host and host != "netflix.com" and not host.endswith(".netflix.com"):
        return False
    return "/title/" in (parsed.path or "").lower()


def _netflix_region(session: requests.Session, timeout: float) -> str:
    try:
        with session.get("https://www.netflix.com/title/80018499", timeout=timeout, allow_redirects=False, stream=True) as r:
            region = parse_netflix_region(r.headers.get("Location", ""))
            if region:
                return region
            if r.status_code == 200:
                return "US"
    except Exception:
        pass
    return ""


def check_chatgpt(session: requests.Session, timeout: float) -> dict | None:
    cookies_ok = False
    home_ok = False
    try:
        with session.get("https://api.openai.com/compliance/cookie_requirements", timeout=timeout, stream=True) as r:
            body = _read(r, 64_000)
            cookies_ok = r.status_code == 200 and bool(body.strip()) and _openai_ok_body(body)
    except Exception:
        pass
    try:
        with session.get("https://chatgpt.com/", timeout=timeout, stream=True) as r:
            body = _read(r, 400_000)
            low = body.lower()
            home_ok = (
                r.status_code == 200
                and len(body) > 1000
                and "chatgpt" in low
                and _openai_ok_body(body)
            )
    except Exception:
        pass
    if not (cookies_ok or home_ok):
        return None
    region = ""
    for url in ("https://chatgpt.com/cdn-cgi/trace", "https://chat.openai.com/cdn-cgi/trace"):
        region = parse_trace_region(_trace_text(session, url, timeout))
        if region:
            break
    if region and region in CHATGPT_BLOCKED:
        return None
    if cookies_ok and home_ok:
        return {"level": "full", "region": region}
    return {"level": "web", "region": region}


def check_claude(session: requests.Session, timeout: float) -> dict | None:
    region = parse_trace_region(_trace_text(session, "https://claude.ai/cdn-cgi/trace", timeout))
    if region and region not in CLAUDE_BLOCKED:
        return {"region": region}
    return None


def check_gemini(session: requests.Session, timeout: float) -> dict | None:
    try:
        with session.get("https://gemini.google.com/", timeout=timeout, stream=True) as r:
            if r.status_code != 200:
                return None
            region = parse_gemini_region(_read(r, 400_000))
    except Exception:
        return None
    return {"region": region} if region else None


def check_youtube(session: requests.Session, timeout: float) -> dict | None:
    try:
        headers = {"Cookie": "CONSENT=YES+cb.20210328-17-p0.en+FX+417"}
        with session.get("https://www.youtube.com/premium?hl=en", headers=headers, timeout=timeout, stream=True) as r:
            status = r.status_code
            text = _read(r, 400_000)
    except Exception:
        return None
    if status >= 400 or "www.google.cn" in text:
        return None
    low = text.lower()
    if "premium is not available in your country" in low or "premium is not available in your region" in low:
        return None
    region = parse_youtube_region(text)
    if not region:
        return None
    # The 2026 YouTube Premium page no longer contains the old purchase-button markers;
    # a 200 page with a normal INNERTUBE region and no unavailable notice is the signal.
    return {"region": region}


def check_netflix(session: requests.Session, timeout: float) -> dict | None:
    try:
        with session.get("https://www.netflix.com/title/81280792", timeout=timeout, allow_redirects=False, stream=True) as r:
            status = r.status_code
            loc = r.headers.get("Location", "")
    except Exception:
        return None
    if status == 200:
        return {"level": "full", "region": _netflix_region(session, timeout)}
    if status in (301, 302, 303, 307, 308):
        if _netflix_title_location_ok(loc):
            return {"level": "full", "region": parse_netflix_region(loc) or _netflix_region(session, timeout)}
        return None
    if status == 404:
        try:
            with session.get("https://www.netflix.com/title/80018499", timeout=timeout, allow_redirects=False, stream=True) as r:
                ostatus = r.status_code
                oloc = r.headers.get("Location", "")
        except Exception:
            return None
        if ostatus == 200:
            return {"level": "originals", "region": "US"}
        if ostatus in (301, 302, 303, 307, 308) and _netflix_title_location_ok(oloc):
            return {"level": "originals", "region": parse_netflix_region(oloc)}
        return None
    return None


def check_disney(session: requests.Session, timeout: float) -> dict | None:
    try:
        with session.get("https://www.disneyplus.com/", timeout=timeout, allow_redirects=False, stream=True) as r:
            status = r.status_code
            loc = r.headers.get("Location", "")
            if loc:
                low_loc = loc.lower()
                if "unavailable" in low_loc or "forbidden" in low_loc:
                    return None
                if "disney.co.jp" in low_loc:
                    return {"level": "full", "region": "JP"}
                parsed = urllib.parse.urlparse(loc)
                host = (parsed.hostname or "").lower()
                if host and host != "disneyplus.com" and not host.endswith(".disneyplus.com"):
                    return None
                m = re.match(r"^/(?:[a-z]{2}-)?([a-z]{2})(?:/|$)", parsed.path.lower())
                if m:
                    return {"level": "full", "region": m.group(1).upper()}
                return None
            if status == 403 or status >= 400:
                return None
            text = _read(r, 400_000)
            cookie = r.cookies.get("x-dss-country") if r.cookies else ""
            header_region = r.headers.get("region", "")
    except Exception:
        return None
    low = text.lower()
    if "forbidden-location" in low or "not available in your region" in low:
        return None
    if cookie and len(cookie) == 2 and cookie.isalpha():
        return {"level": "full", "region": cookie.upper()}
    if header_region and len(header_region) == 2 and header_region.isalpha():
        return {"level": "full", "region": header_region.upper()}
    if "disney+" in low or "disneyplus" in low:
        return {"level": "full", "region": ""}
    return None


def check_spotify(session: requests.Session, timeout: float) -> dict | None:
    try:
        with session.get(
            "https://www.spotify.com/api/content/v1/country-selector?platform=web&format=json",
            timeout=timeout, stream=True,
        ) as r:
            if r.status_code in (403, 451) or not (200 <= r.status_code < 300):
                return None
            region = parse_spotify_region(r.url, _read(r, 200_000))
    except Exception:
        return None
    return {"region": region} if region else None


def check_tiktok(session: requests.Session, timeout: float) -> dict | None:
    trace = _trace_text(session, "https://www.tiktok.com/cdn-cgi/trace", timeout)
    region = parse_trace_region(trace)
    if region:
        return {"region": region}
    try:
        with session.get("https://www.tiktok.com/", timeout=timeout, stream=True) as r:
            if r.status_code in (403, 451) or not (200 <= r.status_code < 300):
                return None
            region = parse_tiktok_region(_read(r, 300_000))
    except Exception:
        return None
    return {"region": region} if region else None


def check_wikipedia(session: requests.Session, timeout: float) -> dict | None:
    try:
        with session.get(
            "https://en.wikipedia.org/w/index.php?title=Wikipedia:WikiProject_on_open_proxies&action=edit",
            timeout=timeout, stream=True,
        ) as r:
            if r.status_code != 200:
                return None
            text = _read(r, 300_000)
    except Exception:
        return None
    if "This IP address has been" in text:
        return {"level": "readonly"}
    return {"level": "edit"}


def check_bilibili(session: requests.Session, timeout: float) -> dict | None:
    urls = [
        "https://api.bilibili.com/pgc/player/web/playurl?avid=50762638&cid=100279344&qn=0&type=&otype=json&ep_id=268176&fourk=1&fnver=0&fnval=16&session=926c41d4f12e53291b284b94f555e7df&module=bangumi",
        "https://api.bilibili.com/pgc/player/web/playurl?avid=18281381&cid=29892777&qn=0&type=&otype=json&ep_id=183799&fourk=1&fnver=0&fnval=16&session=926c41d4f12e53291b284b94f555e7df&module=bangumi",
    ]
    headers = {"User-Agent": DEFAULT_UA, "Referer": "https://www.bilibili.com/"}
    for idx, url in enumerate(urls):
        try:
            with session.get(url, headers=headers, timeout=timeout, stream=True) as r:
                if r.status_code != 200:
                    return None
                data = json.loads(_read(r, 100_000) or "{}")
        except Exception:
            return None
        msg = str(data.get("message") or "")
        if msg == "success":
            return {"level": "taiwan" if idx == 0 else "hkmo"}
        if "不可观看" not in msg:
            return None
    return None


_CHECKERS = {
    "chatgpt": check_chatgpt,
    "claude": check_claude,
    "gemini": check_gemini,
    "youtube": check_youtube,
    "netflix": check_netflix,
    "disney": check_disney,
    "spotify": check_spotify,
    "tiktok": check_tiktok,
    "wikipedia": check_wikipedia,
    "bilibili": check_bilibili,
}


def check_all(session: requests.Session, timeout: float = 4.5) -> dict:
    """Probe all unlock platforms through a node listener; only positive results are returned."""
    out: dict = {}
    for pid in PLATFORM_IDS:
        try:
            res = _CHECKERS[pid](session, timeout)
        except Exception:
            res = None
        if res:
            if isinstance(res.get("region"), str):
                res["region"] = res["region"].upper()
            out[pid] = res
    return out


def measure_download(session: requests.Session, timeout: float = 6.0, max_bytes: int = SPEED_MAX_BYTES) -> int | None:
    """Measure single-connection download throughput; returns KB/s, or None if no URL produced enough data."""
    headers = {
        "User-Agent": DEFAULT_UA,
        "Range": f"bytes=0-{max_bytes - 1}",
        "Accept-Encoding": "identity",
    }
    for url in SPEED_TEST_URLS:
        try:
            started = time.monotonic()
            total = 0
            with session.get(url, headers=headers, timeout=(3.0, 4.0), stream=True, allow_redirects=True) as r:
                if r.status_code not in (200, 206):
                    continue
                for chunk in r.iter_content(65536):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total >= max_bytes or time.monotonic() - started >= timeout:
                        break
            elapsed = max(time.monotonic() - started, 0.05)
            if total >= SPEED_MIN_BYTES:
                return int(round(total / elapsed / 1024))
        except Exception:
            continue
    return None

def measure_upload(session: requests.Session, timeout: float = 6.0, payload_bytes: int = SPEED_UPLOAD_BYTES) -> int | None:
    """Measure single-connection upload throughput to Cloudflare's speed endpoint; returns KB/s."""
    payload = b"0" * max(16 * 1024, int(payload_bytes))
    try:
        started = time.monotonic()
        with session.post(
            SPEED_UPLOAD_URL,
            data=payload,
            headers={"Content-Type": "application/octet-stream", "Accept": "*/*"},
            timeout=(3.0, timeout),
        ) as r:
            if r.status_code not in (200, 201, 204):
                return None
            elapsed = max(time.monotonic() - started, 0.05)
        return int(round(len(payload) / elapsed / 1024))
    except Exception:
        return None


def measure_dns_geo(session: requests.Session, timeout: float = 5.0) -> dict | None:
    """Ask ip-api's EDNS echo endpoint which DNS resolver the node uses; returns {ip, geo}."""
    url = f"https://{secrets.token_hex(16)}.edns.ip-api.com/json"
    try:
        with session.get(url, timeout=timeout, stream=True) as r:
            if r.status_code != 200:
                return None
            data = json.loads(_read(r, 32_000) or "{}")
    except Exception:
        return None
    dns = data.get("dns") if isinstance(data, dict) else None
    if not isinstance(dns, dict):
        return None
    ip = str(dns.get("ip") or "").strip()
    if not ip:
        return None
    return {"ip": ip, "geo": str(dns.get("geo") or "").strip()}


def check_ssh22(port: int, host: str, timeout: float = 3.5) -> bool | None:
    """Check whether the node's exit host accepts SSH on port 22 through the local SOCKS5 listener."""
    if not host or socks is None:
        return None
    sock = None
    try:
        sock = socks.create_connection(
            (host, 22),
            proxy_type=socks.SOCKS5,
            proxy_addr="127.0.0.1",
            proxy_port=int(port),
            timeout=timeout,
        )
        sock.settimeout(timeout)
        banner = sock.recv(128)
        return b"SSH" in banner.upper()
    except Exception:
        return False
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass
