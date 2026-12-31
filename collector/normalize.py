#!/usr/bin/env python3
"""Normalize, sanitize and de-duplicate parsed proxy dictionaries before probing."""
from __future__ import annotations

import base64
import hashlib
import json

from regions import is_public_server

SUPPORTED_TYPES = {
    "vmess", "vless", "trojan", "ss", "hysteria2", "tuic",
    "wireguard", "http", "socks5", "snell", "anytls",
}
SS_CIPHER_ALIASES = {
    "chacha20-poly1305": "chacha20-ietf-poly1305",
    "chacha20": "chacha20-ietf",
    "xchacha20-poly1305": "xchacha20-ietf-poly1305",
}
SS_CIPHERS = {
    "aes-128-gcm", "aes-192-gcm", "aes-256-gcm",
    "aes-128-cfb", "aes-192-cfb", "aes-256-cfb",
    "aes-128-ctr", "aes-192-ctr", "aes-256-ctr",
    "rc4-md5", "chacha20-ietf", "xchacha20",
    "chacha20-ietf-poly1305", "xchacha20-ietf-poly1305",
    "2022-blake3-aes-128-gcm", "2022-blake3-aes-256-gcm", "2022-blake3-chacha20-poly1305",
    "none",
}
SS2022_KEY_LEN = {
    "2022-blake3-aes-128-gcm": 16,
    "2022-blake3-aes-256-gcm": 32,
    "2022-blake3-chacha20-poly1305": 32,
}
VALID_FINGERPRINTS = {
    "chrome", "firefox", "safari", "ios", "android", "edge", "360", "qq", "random", "randomized",
}

def normalize_proxies(rows_by_source: list[list[dict]], limit: int = 230000) -> list[dict]:
    merged: list[dict] = []
    seen: set[str] = set()
    used_names: dict[str, int] = {}
    taken_names: set[str] = set()
    for rows in rows_by_source:
        for p in rows:
            typ = str(p.get("type") or "").lower()
            server = str(p.get("server") or "").strip()
            port = p.get("port")
            if typ not in SUPPORTED_TYPES or not server or not is_public_server(server):
                continue
            if any(ch in server for ch in " []'\"{}\\/?#") or any(ch.isspace() for ch in server):
                continue
            if port is None:
                continue
            try:
                port = int(port)
            except (TypeError, ValueError):
                continue
            if not (0 < port < 65536):
                continue
            clean = dict(p)
            clean["type"] = typ
            clean["server"] = server
            clean["port"] = port
            # 个别模板/脏源会把字符串字段写成 list 或占位符（如 password: ['YOUR_PASSWORD']），Mihomo 会报类型错误直接拒绝启动。
            bad_field = False
            for _k in ("uuid", "password", "cipher", "servername", "sni", "flow", "network", "obfs", "obfs-password", "auth-str", "username", "private-key", "public-key"):
                _v = clean.get(_k)
                if _v is not None and not isinstance(_v, str):
                    if isinstance(_v, (int, float)):
                        clean[_k] = str(_v)
                    else:
                        bad_field = True
                        break
            if bad_field:
                continue
            # 分享链接解析会原样保留 query 里的空白，枚举字段统一去掉首尾空白，避免 "none " / "WS " 这类值让 Mihomo 拒绝整份配置。
            for _ek in ("servername", "sni", "obfs", "obfs-password"):
                if isinstance(clean.get(_ek), str):
                    clean[_ek] = clean[_ek].strip()
            if isinstance(clean.get("network"), str):
                net = clean["network"].strip().lower()
                if net:
                    clean["network"] = net
                else:
                    clean.pop("network", None)
            # 少数源写的是别名/旧参数，Mihomo 会直接拒绝启动：能的就地改正，不能的提前剔除，省得探测阶段反复重启。
            if typ == "ss":
                cipher = str(clean.get("cipher") or "").strip().lower()
                cipher = SS_CIPHER_ALIASES.get(cipher, cipher)
                if cipher not in SS_CIPHERS:
                    continue
                need = SS2022_KEY_LEN.get(cipher)
                if need:
                    pw = str(clean.get("password") or "").strip()
                    try:
                        key = base64.b64decode(pw + "=" * (-len(pw) % 4), validate=True)
                    except Exception:
                        key = b""
                    if len(key) != need:
                        continue
                    clean["password"] = base64.b64encode(key).decode("ascii")
                clean["cipher"] = cipher
                plugin = str(clean.get("plugin") or "").strip()
                if plugin:
                    clean["plugin"] = plugin
                    raw_po = clean.get("plugin-opts")
                    po: dict = raw_po if isinstance(raw_po, dict) else {}
                    if plugin == "obfs":
                        mode = str(po.get("mode") or "http").strip().lower()
                        if mode not in ("http", "tls"):
                            continue  # Mihomo 的 simple-obfs 只认 http / tls，websocket 等脏值会让整个配置起不来
                        po = dict(po)
                        po["mode"] = mode
                        clean["plugin-opts"] = po
                    elif plugin == "v2ray-plugin":
                        mode = str(po.get("mode") or "websocket").strip().lower()
                        if mode != "websocket":
                            continue
                        po = dict(po)
                        po["mode"] = mode
                        clean["plugin-opts"] = po
            elif typ == "vmess":
                # 分享链接解析偶尔给出 cipher: null / tls 这类非法值，Mihomo 会直接拒绝启动；统一改回 auto。
                cipher = str(clean.get("cipher") or "").strip().lower()
                if cipher not in ("auto", "aes-128-gcm", "chacha20-poly1305", "none", "zero"):
                    clean["cipher"] = "auto"
                # 部分源里的 vmess 节点没写 alterId，Mihomo 会报 `has unset fields: alterId` 拒绝启动。
                raw_alter = clean.get("alterId")
                try:
                    clean["alterId"] = max(0, int(raw_alter) if raw_alter is not None else 0)
                except (TypeError, ValueError):
                    clean["alterId"] = 0
            elif typ == "vless":
                if not str(clean.get("uuid") or "").strip():
                    continue
                # 新协议的后量子加密（mlkem768x25519plus…）Mihomo v1.19.35 不认识，遇到会拒绝整份配置；只保留普通 none。
                enc = str(clean.get("encryption") or "").strip().lower()
                if enc not in ("", "none"):
                    continue
                clean.pop("encryption", None)  # Mihomo 默认 none；保留 "none " 这类带空白的原值会被拒绝
                flow = str(clean.get("flow") or "").strip()
                if flow and flow != "xtls-rprx-vision":
                    continue
                if flow:
                    clean["flow"] = flow
                else:
                    clean.pop("flow", None)
            elif typ == "hysteria2":
                # Mihomo 的 hysteria2 只认 obfs=salamander 且必须带 obfs-password；其他写法/大小写会让配置直接起不来。
                obfs = str(clean.get("obfs") or "").strip().lower()
                obfs_pw = str(clean.get("obfs-password") or "").strip()
                if obfs == "salamander" and obfs_pw:
                    clean["obfs"] = "salamander"
                    clean["obfs-password"] = obfs_pw
                else:
                    clean.pop("obfs", None)
                    clean.pop("obfs-password", None)
            elif typ == "wireguard":
                # Mihomo 的 WireGuard 用 base64.StdEncoding 严格解码 key；分享链接里的 key 偶尔少一个 '=' 填充或带非标准字符，
                # 先在本地解码验证 32 字节并补成标准 base64，坏的节点提前剔除，避免一条坏 key 拖垮整份探测配置。
                def _wg_key32(value) -> str | None:
                    raw = str(value or "").strip()
                    if not raw:
                        return None
                    try:
                        key = base64.b64decode(raw + "=" * (-len(raw) % 4), altchars=b"-_", validate=True)
                    except Exception:
                        return None
                    return base64.b64encode(key).decode("ascii") if len(key) == 32 else None

                priv = _wg_key32(clean.get("private-key"))
                if not priv:
                    continue
                clean["private-key"] = priv
                if clean.get("public-key") is not None:
                    pub = _wg_key32(clean.get("public-key"))
                    if not pub:
                        continue
                    clean["public-key"] = pub
                if clean.get("pre-shared-key") is not None:
                    psk = _wg_key32(clean.get("pre-shared-key"))
                    if not psk:
                        continue
                    clean["pre-shared-key"] = psk
            fp = clean.get("client-fingerprint")
            if fp is not None:
                fp_norm = str(fp).strip().lower()
                clean["client-fingerprint"] = fp_norm if fp_norm in VALID_FINGERPRINTS else "chrome"
            # ws-opts / http-opts / h2-opts 里的 headers 必须是 map；新源里偶尔是 list，Mihomo 会报 expected a map, got slice。
            for opt_key in ("ws-opts", "http-opts", "h2-opts"):
                opts = clean.get(opt_key)
                if opts is None:
                    continue
                if not isinstance(opts, dict):
                    clean.pop(opt_key, None)
                    continue
                hdr = opts.get("headers")
                if hdr is not None and not isinstance(hdr, dict):
                    opts = dict(opts)
                    opts.pop("headers", None)
                    clean[opt_key] = opts
            # 新版分享链接解析会保留 ech-opts，但 Mihomo 只接受标准 base64 编码的 ECH config；
            # 像 "cloudflare-ech.com+udp://1.1.1.1" 这类 URI 写法会让整个配置拒绝启动，非法时去掉该字段（节点仍可普通 TLS 使用）。
            if "ech-opts" in clean:
                ech = clean.get("ech-opts")
                ech_dict: dict = ech if isinstance(ech, dict) else {}
                valid_ech = bool(ech_dict)
                if valid_ech and ech_dict.get("enable"):
                    raw_cfg = str(ech_dict.get("config") or "").strip()
                    try:
                        valid_ech = bool(raw_cfg) and len(base64.b64decode(raw_cfg + "=" * (-len(raw_cfg) % 4), validate=True)) > 0
                    except Exception:
                        valid_ech = False
                if not valid_ech:
                    clean.pop("ech-opts", None)
            # 新源里有些 http/vless 节点把浏览器指纹写在 `fingerprint`（Mihomo 里那是证书固定字段，类型不对会拒绝启动）：
            # 值像浏览器指纹就挪到 client-fingerprint，否则丢掉这个字段。
            upstream_fp = clean.pop("fingerprint", None)
            if upstream_fp is not None and not clean.get("client-fingerprint"):
                val = str(upstream_fp).strip().lower()
                clean["client-fingerprint"] = val if val in VALID_FINGERPRINTS else "chrome"
            # REALITY 的 short-id 必须是 ≤16 位偶数长度十六进制；带了非法值的节点会让 Mihomo 拒绝启动，这里统一清洗。
            ro = clean.get("reality-opts")
            if isinstance(ro, dict):
                sid = str(ro.get("short-id") or "")
                if len(sid) > 16 or len(sid) % 2 or any(c not in "0123456789abcdefABCDEF" for c in sid):
                    ro = dict(ro)
                    ro["short-id"] = ""
                    clean["reality-opts"] = ro
                if not clean.get("client-fingerprint"):
                    clean["client-fingerprint"] = "chrome"
                # REALITY 的 public-key 必须是 32 字节 base64url；分享链接里偶尔解析出乱码，留着会让 Mihomo 整体拒绝启动。
                pbk = str(ro.get("public-key") or "").strip()
                try:
                    ok_pbk = bool(pbk) and len(
                        base64.b64decode(pbk + "=" * (-len(pbk) % 4), altchars=b"-_", validate=True)
                    ) == 32
                except Exception:
                    ok_pbk = False
                if not ok_pbk:
                    continue
                # REALITY 必须走 TLS 且要有 servername，个别老源没写 tls/ sni，补齐后 Mihomo 才肯加载（不通由探测去淘汰）。
                clean["tls"] = True
                if not str(clean.get("servername") or clean.get("sni") or "").strip():
                    clean["servername"] = server
                elif not clean.get("servername"):
                    clean["servername"] = str(clean.get("sni"))
            name = str(clean.get("name") or "").replace("\n", " ").strip()[:80]
            base_name = name or f"{typ}-{server}:{port}"
            final_name = base_name
            if final_name in taken_names:
                # 用 while 递增后缀直到全局唯一：原节点名本身可能就叫「xxx · 2」，简单按计数加后缀会撞名，
                # 而 Mihomo 遇到重名会直接拒绝启动。
                idx = used_names.get(base_name, 1) + 1
                while True:
                    suffix = f" · {idx}"
                    final_name = base_name[:80 - len(suffix)] + suffix
                    if final_name not in taken_names:
                        break
                    idx += 1
                used_names[base_name] = idx
            taken_names.add(final_name)
            clean["name"] = final_name
            fingerprint = json.dumps(
                {k: v for k, v in clean.items() if k != "name"},
                ensure_ascii=False, sort_keys=True, default=str,
            )
            digest = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            merged.append(clean)
            if len(merged) >= limit:
                return merged
    return merged
