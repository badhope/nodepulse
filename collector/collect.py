#!/usr/bin/env python3
"""NodePulse collector: pull public Clash subscriptions, probe nodes with Mihomo, publish site data."""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import hashlib
import html as html_lib
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import yaml
from babel import Locale
import pycountry
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

CST = timezone(timedelta(hours=8))

# PyYAML 会把 "09" 这类全数字字符串裸写成 09，Mihomo 的 YAML 解析器再把它当数字读，
# 于是 REALITY short-id 被报 "invalid REALITY short ID"。这里给「看起来像数字/布尔」的字符串加引号。
_YAML_AMBIGUOUS = re.compile(
    r"^(?:[-+]?(?:[0-9][0-9_]*)(?:\.[0-9_]*)?(?:[eE][-+]?[0-9]+)?"
    r"|[-+]?0[xXoObB][0-9a-fA-F_]+|[-+]?\.(?:inf|nan)"
    r"|true|false|yes|no|on|off|null|~)$",
    re.I,
)


# PyYAML 自带 libyaml 的 C 实现（CSafeDumper）比纯 Python SafeDumper 快一个数量级：19 万节点配置从一分多钟降到几秒。
_YAML_DUMPER_BASE = getattr(yaml, "CSafeDumper", yaml.SafeDumper)


class _SafeDumper(_YAML_DUMPER_BASE):
    pass


def _represent_str(dumper, data):
    style = '"' if data and _YAML_AMBIGUOUS.match(data) else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


_SafeDumper.add_representer(str, _represent_str)


def dump_yaml(data) -> str:
    return yaml.dump(data, Dumper=_SafeDumper, allow_unicode=True, sort_keys=False)

SOURCES = [
    {
        "name": "ermaozi/get_subscribe",
        "url": "https://raw.githubusercontent.com/ermaozi/get_subscribe/main/subscribe/clash.yml",
    },
    {
        "name": "anaer/Sub",
        "url": "https://raw.githubusercontent.com/anaer/Sub/main/clash.yaml",
    },
    {
        "name": "ripaojiedian/freenode",
        "url": "https://raw.githubusercontent.com/ripaojiedian/freenode/main/clash",
    },
    {
        "name": "chengaopan/AutoMergePublicNodes",
        "url": "https://raw.githubusercontent.com/chengaopan/AutoMergePublicNodes/master/list.yml",
    },
    {
        "name": "peasoft/NoMoreWalls",
        "url": "https://raw.githubusercontent.com/peasoft/NoMoreWalls/master/list.yml",
    },
    {
        "name": "zhangkaiitugithub/passcro",
        "url": "https://raw.githubusercontent.com/zhangkaiitugithub/passcro/main/speednodes.yaml",
    },
    {
        "name": "ermaozi01/free_clash_vpn",
        "url": "https://raw.githubusercontent.com/ermaozi01/free_clash_vpn/main/subscribe/clash.yml",
    },
    {
        "name": "mahdibland/V2RayAggregator",
        "url": "https://raw.githubusercontent.com/mahdibland/V2RayAggregator/master/Eternity.yml",
    },
    {
        "name": "ts-sf/fly",
        "url": "https://raw.githubusercontent.com/ts-sf/fly/main/clash",
    },
    {
        "name": "free18/v2ray",
        "url": "https://raw.githubusercontent.com/free18/v2ray/main/c.yaml",
    },
    # —— GitHub 上仍在每日/每小时更新的公开 Clash 订阅仓库（一） ——
    {
        "name": "Barabama/FreeNodes",
        "url": "https://raw.githubusercontent.com/Barabama/FreeNodes/main/nodes/merged.yaml",
    },
    {
        "name": "Au1rxx/free-vpn-subscriptions",
        "url": "https://raw.githubusercontent.com/Au1rxx/free-vpn-subscriptions/main/output/clash.yaml",
    },
    {
        "name": "VPN-Subcription-Links/ClashX-V2Ray-TopFreeProxy",
        "url": "https://raw.githubusercontent.com/VPN-Subcription-Links/ClashX-V2Ray-TopFreeProxy/main/combine/clash.config.yaml",
    },
    {
        "name": "Ruk1ng001/freeSub",
        "url": "https://raw.githubusercontent.com/Ruk1ng001/freeSub/main/clash.yaml",
    },
    {
        "name": "shaoyouvip/free",
        "url": "https://raw.githubusercontent.com/shaoyouvip/free/main/mihomo.yaml",
    },
    {
        "name": "kooker/FreeSubsCheck",
        "url": "https://raw.githubusercontent.com/kooker/FreeSubsCheck/main/mihomo.yaml",
    },
    {
        "name": "haiwanai/free-nodes",
        "url": "https://raw.githubusercontent.com/haiwanai/free-nodes/main/sub.yaml",
    },
    {
        "name": "xyfqzy/free-nodes",
        "url": "https://raw.githubusercontent.com/xyfqzy/free-nodes/main/docs/subscriptions/clash.yaml",
    },
    {
        "name": "lemonnova/free-clash-nodes",
        "url": "https://raw.githubusercontent.com/lemonnova/free-clash-nodes/main/clash.yaml",
    },
    {
        "name": "awesome-vpn/awesome-vpn",
        "url": "https://raw.githubusercontent.com/awesome-vpn/awesome-vpn/master/clash.yaml",
    },
    {
        "name": "zhuhaiuk/free-nodes",
        "url": "https://raw.githubusercontent.com/zhuhaiuk/free-nodes/main/clash_config.yaml",
    },
    {
        "name": "ghostLL/free-nodes",
        "url": "https://raw.githubusercontent.com/ghostLL/free-nodes/main/subs/free-nodes.yaml",
    },
    {
        "name": "sunmiao4458/free-proxy-airport",
        "url": "https://raw.githubusercontent.com/sunmiao4458/free-proxy-airport/main/output/clash.yaml",
    },
    # —— 每日更新的 Clash 仓库 + 分享链接订阅（二） ——
    {
        "name": "looomix/Node-Configs",
        "url": "https://raw.githubusercontent.com/looomix/Node-Configs/main/configs/clash/config.yaml",
    },
    {
        "name": "0xRadikal/Free-v2ray-Configs",
        "url": "https://raw.githubusercontent.com/0xRadikal/Free-v2ray-Configs/main/heavy/clash.yaml",
    },
    {
        "name": "igareck/vpn-configs-for-russia",
        "url": "https://raw.githubusercontent.com/igareck/vpn-configs-for-russia/main/Export/Clash/GLOBAL/BLACK_VLESS_RUS_clash_global.yaml",
    },
    {
        "name": "rekt0ro/ProxyRift",
        "url": "https://raw.githubusercontent.com/rekt0ro/ProxyRift/main/subscriptions/all-clash.yaml",
    },
    {
        "name": "4n0nymou3/multi-proxy-config-fetcher",
        "url": "https://raw.githubusercontent.com/4n0nymou3/multi-proxy-config-fetcher/main/configs/clash_configs_all.yaml",
    },
    {
        "name": "cbusifabcap/daily_free_vpn",
        "url": "https://raw.githubusercontent.com/cbusifabcap/daily_free_vpn/main/sub/ClashMeta.yml",
    },
    {
        "name": "SnapdragonLee/SystemProxy",
        "url": "https://raw.githubusercontent.com/SnapdragonLee/SystemProxy/master/dist/clash_config_extra.yaml",
    },
    {
        "name": "freenodess/freenodess",
        "url": "https://raw.githubusercontent.com/freenodess/freenodess/main/nodes/clash.yaml",
    },
    {
        "name": "MustafaBaqer/VestraNet-Nodes",
        "url": "https://raw.githubusercontent.com/MustafaBaqer/VestraNet-Nodes/main/protocols/hy2.txt",
    },
    {
        "name": "Alirewa/V2ray-Configs",
        "url": "https://raw.githubusercontent.com/Alirewa/V2ray-Configs/main/config.txt",
    },
    {
        "name": "mfuu/FreeProxies",
        "url": "https://raw.githubusercontent.com/mfuu/FreeProxies/master/sub",
    },
    {
        "name": "Firmfox/Proxify",
        "url": "https://raw.githubusercontent.com/Firmfox/Proxify/main/v2ray_configs/separated_by_protocol/vless.txt",
    },
    # —— 分享链接订阅为主的公开源（三） ——
    {
        "name": "jagger235711/V2rayCollector",
        "url": "https://raw.githubusercontent.com/jagger235711/V2rayCollector/main/results/mixed.txt",
    },
    {
        "name": "kort0881/vpn-vless-configs-russia",
        "url": "https://raw.githubusercontent.com/kort0881/vpn-vless-configs-russia/main/output/vless.txt",
    },
    {
        "name": "nikita29a/FreeProxyList",
        "url": "https://raw.githubusercontent.com/nikita29a/FreeProxyList/main/mirror/3.txt",
    },
    {
        "name": "ALIILAPRO/v2rayNG-Config",
        "url": "https://raw.githubusercontent.com/ALIILAPRO/v2rayNG-Config/main/sub.txt",
    },
    {
        "name": "AmazingCoderA/PypsCFG",
        "url": "https://raw.githubusercontent.com/AmazingCoderA/PypsCFG/main/output/merged_all.txt",
    },
    {
        "name": "pog7x/vpn-configs",
        "url": "https://raw.githubusercontent.com/pog7x/vpn-configs/master/githubmirror/1.txt",
    },
    {
        "name": "mirrorrepomagic/free-v2ray-public-list",
        "url": "https://raw.githubusercontent.com/mirrorrepomagic/free-v2ray-public-list/main/trojan_configs.txt",
    },
    {
        "name": "R3ZARAHIMI/tg-v2ray-configs-every2h",
        "url": "https://raw.githubusercontent.com/R3ZARAHIMI/tg-v2ray-configs-every2h/main/conf-week.txt",
    },
    {
        "name": "kasesm/Free-Config",
        "url": "https://raw.githubusercontent.com/kasesm/Free-Config/main/all_sub.txt",
    },
    {
        "name": "mehrdadmb2/V2ray_Sub",
        "url": "https://raw.githubusercontent.com/mehrdadmb2/V2ray_Sub/main/External.txt",
    },
    {
        "name": "Diversan313/apex-parser",
        "url": "https://raw.githubusercontent.com/Diversan313/apex-parser/main/subs/main/alive_bl.yaml",
    },
    {
        "name": "MahanKenway/Freedom-V2Ray",
        "url": "https://raw.githubusercontent.com/MahanKenway/Freedom-V2Ray/main/configs/mix.txt",
    },
    {
        "name": "svinakraft-maker/FlareFeed",
        "url": "https://raw.githubusercontent.com/svinakraft-maker/FlareFeed/main/public/ru.txt",
    },
    {
        "name": "lanzm/MetaFetch",
        "url": "https://raw.githubusercontent.com/lanzm/MetaFetch/master/list.meta.yml",
    },
    {
        "name": "share-daily/node",
        "url": "https://raw.githubusercontent.com/share-daily/node/main/clash.yaml",
    },
    {
        "name": "hamedcode/port-based-v2ray-configs",
        "url": "https://raw.githubusercontent.com/hamedcode/port-based-v2ray-configs/main/sub/vless.txt",
    },
    {
        "name": "myominn062-svg/mk-studio-vpn-service",
        "url": "https://raw.githubusercontent.com/myominn062-svg/mk-studio-vpn-service/main/ss_configs.txt",
    },
    {
        "name": "F0rc3Run/F0rc3Run",
        "url": "https://raw.githubusercontent.com/F0rc3Run/F0rc3Run/main/Special/Telegram.txt",
    },
    {
        "name": "MohammadBahemmat/V2ray-Collector",
        "url": "https://raw.githubusercontent.com/MohammadBahemmat/V2ray-Collector/main/all_servers.txt",
    },
    {
        "name": "LeilaoMi/AutoMergePublicNodes-Optimized",
        "url": "https://raw.githubusercontent.com/LeilaoMi/AutoMergePublicNodes-Optimized/main/output/global.yaml",
    },
    # —— GitHub 关键词 / 文件名代码搜索补漏接入的公开源（按去重后新增量从高到低） ——
    {"name": "happ-tmn/happ-tmn-subscriptions", "url": "https://raw.githubusercontent.com/happ-tmn/happ-tmn-subscriptions/main/sub/all.txt"},
    {"name": "ovmvo/FreeSub", "url": "https://raw.githubusercontent.com/ovmvo/FreeSub/main/sub/raw/02.yaml"},
    {"name": "ericyj23-pixel/clash-config", "url": "https://raw.githubusercontent.com/ericyj23-pixel/clash-config/main/clash_config_2.yaml"},
    {"name": "hamedmoradi70701-dotcom/Free-v2ray-Configs", "url": "https://raw.githubusercontent.com/hamedmoradi70701-dotcom/Free-v2ray-Configs/main/all/clash.yaml"},
    {"name": "596012613lzq-afk/node-sub", "url": "https://raw.githubusercontent.com/596012613lzq-afk/node-sub/main/dist/clash.yaml"},
    {"name": "HotDrify/drifyconfigs", "url": "https://raw.githubusercontent.com/HotDrify/drifyconfigs/master/subscribes/nonsort.txt"},
    {"name": "clashfreenodecom/clashfreenode.com", "url": "https://raw.githubusercontent.com/clashfreenodecom/clashfreenode.com/main/feed/clash-20260818.yaml"},
    {"name": "Egor09390/all-vpn-sub", "url": "https://raw.githubusercontent.com/Egor09390/all-vpn-sub/main/us_rf_all.txt"},
    {"name": "SoliSpirit/v2ray-configs", "url": "https://raw.githubusercontent.com/SoliSpirit/v2ray-configs/main/all_configs.txt"},
    {"name": "OlenniyPenis/ChaiVPN", "url": "https://raw.githubusercontent.com/OlenniyPenis/ChaiVPN/main/sub-extra-white.txt"},
    {"name": "zhiweide/clash-nodes", "url": "https://raw.githubusercontent.com/zhiweide/clash-nodes/main/clash.yaml"},
    {"name": "twj0/subseek", "url": "https://raw.githubusercontent.com/twj0/subseek/master/data/sub_github.txt"},
    {"name": "nexterade/hikari-clash", "url": "https://raw.githubusercontent.com/nexterade/hikari-clash/master/src/barry-far.txt"},
    {"name": "Andy181-github/Autoscrapefreenodes", "url": "https://raw.githubusercontent.com/Andy181-github/Autoscrapefreenodes/main/artifacts/subs/mihomo.yaml"},
    {"name": "cheshi888/freesub-v2", "url": "https://raw.githubusercontent.com/cheshi888/freesub-v2/main/output/clash.yaml"},
    {"name": "qjlxg/agg", "url": "https://raw.githubusercontent.com/qjlxg/agg/main/sub/250804/clash.yaml"},
    {"name": "idtheo/V2Ray-CleanIPs-Servers", "url": "https://raw.githubusercontent.com/idtheo/V2Ray-CleanIPs-Servers/main/archive/V2ray-Config-Full.txt"},
    {"name": "histeenn/VLESS-PO-GRIBI", "url": "https://raw.githubusercontent.com/histeenn/VLESS-PO-GRIBI/main/deploy/sub_base64.txt"},
    {"name": "guhaoxin123/dsh-vpn", "url": "https://raw.githubusercontent.com/guhaoxin123/dsh-vpn/main/ql.txt"},
    {"name": "Faer888/node-aggregator", "url": "https://raw.githubusercontent.com/Faer888/node-aggregator/main/clash.yaml"},
    {"name": "Billow001/free-nodes-sub", "url": "https://raw.githubusercontent.com/Billow001/free-nodes-sub/main/FreeNodes001.yaml"},
    {"name": "pmvmoscow777-cpu/jupiter-vpn", "url": "https://raw.githubusercontent.com/pmvmoscow777-cpu/jupiter-vpn/main/configs/all-servers.txt"},
    {"name": "zz-want2sleep/daily-gist", "url": "https://raw.githubusercontent.com/zz-want2sleep/daily-gist/main/2026/2/6/mihomo.yaml"},
    {"name": "such757/freeip", "url": "https://raw.githubusercontent.com/such757/freeip/main/output/clash.yaml"},
    {"name": "Authreponse/free-cv-nodes", "url": "https://raw.githubusercontent.com/Authreponse/free-cv-nodes/main/aggr.yaml"},
    {"name": "yijigu783/free-nodes", "url": "https://raw.githubusercontent.com/yijigu783/free-nodes/main/nodes-full.yaml"},
    {"name": "jostar1101/free-clash-sub", "url": "https://raw.githubusercontent.com/jostar1101/free-clash-sub/main/clash-merged-clean.yaml"},
    {"name": "billkit/vanic-mix-subs", "url": "https://raw.githubusercontent.com/billkit/vanic-mix-subs/main/vanic_merged.yaml"},
    {"name": "ali-moghadam/v2ray-sub", "url": "https://raw.githubusercontent.com/ali-moghadam/v2ray-sub/main/all_configs.txt"},
    {"name": "rzhy1/mihomo-warp", "url": "https://raw.githubusercontent.com/rzhy1/mihomo-warp/master/configs/opera-masque.yaml"},
    {"name": "muks999/Clash-Vless-convert", "url": "https://raw.githubusercontent.com/muks999/Clash-Vless-convert/main/vless_lite.txt"},
    {"name": "llcvds/gh-nodes", "url": "https://raw.githubusercontent.com/llcvds/gh-nodes/main/output/mihomo.yaml"},
    {"name": "SoulBoy-01/free-nodes-clash", "url": "https://raw.githubusercontent.com/SoulBoy-01/free-nodes-clash/main/clash.yaml"},
    {"name": "GuanmingLu/ScheduledTaskTest", "url": "https://raw.githubusercontent.com/GuanmingLu/ScheduledTaskTest/main/v2-node-all-clash.yaml"},
    {"name": "tvbs8366-glitch/all-sub", "url": "https://raw.githubusercontent.com/tvbs8366-glitch/all-sub/main/combined-sub.txt"},
    {"name": "vien97/Hi", "url": "https://raw.githubusercontent.com/vien97/Hi/main/configs/id/vless.txt"},
    {"name": "yanyuol/33ai-nodes", "url": "https://raw.githubusercontent.com/yanyuol/33ai-nodes/main/output/clash.yaml"},
    {"name": "2OTT/Free-Nodes", "url": "https://raw.githubusercontent.com/2OTT/Free-Nodes/main/Nodes/fxrj.yaml"},
    {"name": "EmotionalRonan/proxy-pipeline", "url": "https://raw.githubusercontent.com/EmotionalRonan/proxy-pipeline/main/dist/tcp_reachable.yaml"},
    {"name": "dalazhi/v2ray", "url": "https://raw.githubusercontent.com/dalazhi/v2ray/main/sub.yaml"},
    {"name": "deakintsang/vanic-clash-subscription", "url": "https://raw.githubusercontent.com/deakintsang/vanic-clash-subscription/main/vanic_merged.yaml"},
    {"name": "sun9426/sun9426.github.io", "url": "https://raw.githubusercontent.com/sun9426/sun9426.github.io/main/subscribe/v2ray.txt"},
    {"name": "Berlinye555/vpn-node-crawler", "url": "https://raw.githubusercontent.com/Berlinye555/vpn-node-crawler/main/output/clash.yaml"},
    {"name": "dongchengjie/airport", "url": "https://raw.githubusercontent.com/dongchengjie/airport/main/subs/clashfree.yaml"},
    {"name": "clashconfig/online", "url": "https://raw.githubusercontent.com/clashconfig/online/main/Dark_Clash.yml"},
    {"name": "jackrun123/v2ray_configs", "url": "https://raw.githubusercontent.com/jackrun123/v2ray_configs/main/all.txt"},
    {"name": "payne0502/aggregator-", "url": "https://raw.githubusercontent.com/payne0502/aggregator-/main/data/v2ray.txt"},
    {"name": "ILuer/clash_yaml", "url": "https://raw.githubusercontent.com/ILuer/clash_yaml/main/clash_fallback.yaml"},
    {"name": "iaabedi1984-creator/mihomo-config", "url": "https://raw.githubusercontent.com/iaabedi1984-creator/mihomo-config/main/resilient_mihomo_service_failover.yaml"},
    {"name": "imaex/free-sub", "url": "https://raw.githubusercontent.com/imaex/free-sub/sub/freesub.yaml"},
    {"name": "hezhanleiok/freesub", "url": "https://raw.githubusercontent.com/hezhanleiok/freesub/main/output/clash.yaml"},
    {"name": "liuweicool77-maker/free-node-hub", "url": "https://raw.githubusercontent.com/liuweicool77-maker/free-node-hub/main/dist/free-proxies.yaml"},
    {"name": "lang999/clash", "url": "https://raw.githubusercontent.com/lang999/clash/master/clash_renamed.yaml"},
    {"name": "ceylan23/clash-agg", "url": "https://raw.githubusercontent.com/ceylan23/clash-agg/main/out/all.yaml"},
    {"name": "shabane/kamaji", "url": "https://raw.githubusercontent.com/shabane/kamaji/master/hub/tested/vless.txt"},
    {"name": "xiaomaoJT/clash", "url": "https://raw.githubusercontent.com/xiaomaoJT/clash/main/yaml/Clash_XiaoMao.yaml"},
    {"name": "wangyingbo/YBSubCrawler", "url": "https://raw.githubusercontent.com/wangyingbo/YBSubCrawler/main/sub/sub.yml"},
    {"name": "samur005/free-subs", "url": "https://raw.githubusercontent.com/samur005/free-subs/master/free_subs.txt"},
    {"name": "worldmarketing02-design/proxy-master-list", "url": "https://raw.githubusercontent.com/worldmarketing02-design/proxy-master-list/main/sub.txt"},
    {"name": "breezee8/clash-sub", "url": "https://raw.githubusercontent.com/breezee8/clash-sub/main/mobile.yaml"},
    {"name": "vien97/jubilant-train", "url": "https://raw.githubusercontent.com/vien97/jubilant-train/main/configs/jp/vless.txt"},
    {"name": "fdzzxzxx/gist-sub", "url": "https://raw.githubusercontent.com/fdzzxzxx/gist-sub/main/gist/versions/8275109c/mihomo.yaml"},
    {"name": "xiaxiamu876-prog/FreeProxyHub", "url": "https://raw.githubusercontent.com/xiaxiamu876-prog/FreeProxyHub/main/data/clash.yaml"},
    {"name": "MahanKenway/Pusheen-V2Ray", "url": "https://raw.githubusercontent.com/MahanKenway/Pusheen-V2Ray/main/configs/mix.txt"},
    {"name": "itxve/fetch-clash-node", "url": "https://raw.githubusercontent.com/itxve/fetch-clash-node/main/node/NodeShare.yaml"},
    {"name": "mingzzzz-qq/clash-subscriptions", "url": "https://raw.githubusercontent.com/mingzzzz-qq/clash-subscriptions/main/clash-mi-all.yaml"},
    {"name": "Premium-404/warp-plus", "url": "https://raw.githubusercontent.com/Premium-404/warp-plus/main/sub/clash-meta.yml"},
    {"name": "vien97/CONFIG-v2ray", "url": "https://raw.githubusercontent.com/vien97/CONFIG-v2ray/main/configs/ch/vless.txt"},
    {"name": "wuge0/free-nodes", "url": "https://raw.githubusercontent.com/wuge0/free-nodes/main/output/clash.yaml"},
    {"name": "yangxiaohuij-beep/v2ray-subscription-harvest", "url": "https://raw.githubusercontent.com/yangxiaohuij-beep/v2ray-subscription-harvest/main/releases/2026-11-01/bundles/best.txt"},
    {"name": "Ashollii/SubHarvest", "url": "https://raw.githubusercontent.com/Ashollii/SubHarvest/main/output/sub.txt"},
    {"name": "ID-10086/freenode", "url": "https://raw.githubusercontent.com/ID-10086/freenode/main/adiclash.yml"},
    {"name": "TopChina/proxy-list", "url": "https://raw.githubusercontent.com/TopChina/proxy-list/main/clash_sub.yaml"},
    {"name": "Gektor66/fastK", "url": "https://raw.githubusercontent.com/Gektor66/fastK/main/src_EtoNeYa_Black_SU_clash.yaml"},
    {"name": "wlunlocker/vpn-configs", "url": "https://raw.githubusercontent.com/wlunlocker/vpn-configs/main/whitelist_all.txt"},
    {"name": "Kefat/Scripts", "url": "https://raw.githubusercontent.com/Kefat/Scripts/main/QuantumultX/sub.yaml"},
    {"name": "zyxusan/IPTV", "url": "https://raw.githubusercontent.com/zyxusan/IPTV/main/V2ray.txt"},
    {"name": "lx9009/veless", "url": "https://raw.githubusercontent.com/lx9009/veless/main/sub/clash-meta.yml"},
    {"name": "amirhosseinawaw/zargari-sub", "url": "https://raw.githubusercontent.com/amirhosseinawaw/zargari-sub/main/clash.yaml"},
    {"name": "tianshifeixiang/iptv", "url": "https://raw.githubusercontent.com/tianshifeixiang/iptv/main/v2ray.txt"},
    {"name": "SeyedZellollahi/V2ray-Collector", "url": "https://raw.githubusercontent.com/SeyedZellollahi/V2ray-Collector/main/all_configs.txt"},
    {"name": "Abolfazlrwm/ProxyHunter", "url": "https://raw.githubusercontent.com/Abolfazlrwm/ProxyHunter/main/results/vless.txt"},
    {"name": "WilliamQXZ/free-nodes-sr", "url": "https://raw.githubusercontent.com/WilliamQXZ/free-nodes-sr/main/sr-sub.yaml"},
    {"name": "NKvSKY/nkvsky-sub", "url": "https://raw.githubusercontent.com/NKvSKY/nkvsky-sub/main/nkvsky-clash-config.yaml"},
    {"name": "Phirisyyds/sysu-clash-sub", "url": "https://raw.githubusercontent.com/Phirisyyds/sysu-clash-sub/main/output/clash.yaml"},
    {"name": "chaoranzhi/crzproaction", "url": "https://raw.githubusercontent.com/chaoranzhi/crzproaction/main/subscribe/gen_clash.yml"},
    {"name": "q31r/Qode-free-v2ray-proxy", "url": "https://raw.githubusercontent.com/q31r/Qode-free-v2ray-proxy/main/nodes_curated.txt"},
    {"name": "imanbarati/free2config", "url": "https://raw.githubusercontent.com/imanbarati/free2config/main/Clash_Reality"},
    {"name": "rezamahandiz-byte/V2RAY-SUBSCRIPTION", "url": "https://raw.githubusercontent.com/rezamahandiz-byte/V2RAY-SUBSCRIPTION/main/output/subscription.txt"},
    {"name": "vpnclashfa-backup/subconverter", "url": "https://raw.githubusercontent.com/vpnclashfa-backup/subconverter/main/output_configs/clash/MatinGhanbari_v2ray-configs-super-sub.yaml"},
    {"name": "Jeffrey-done/CATVPN", "url": "https://raw.githubusercontent.com/Jeffrey-done/CATVPN/main/public/clash.yaml"},
    {"name": "GGBoom0123/clashforlinux", "url": "https://raw.githubusercontent.com/GGBoom0123/clashforlinux/main/temp/clash_config.yaml"},
    {"name": "WL12234L/free-nodes-sub", "url": "https://raw.githubusercontent.com/WL12234L/free-nodes-sub/main/clash.yaml"},
    {"name": "AlirezaGh1993/Clash", "url": "https://raw.githubusercontent.com/AlirezaGh1993/Clash/main/a729ghClash.yml"},
    {"name": "wuhanvpn/wuhanvpn.github.io", "url": "https://raw.githubusercontent.com/wuhanvpn/wuhanvpn.github.io/main/uploads/2026/11/0-20261106.txt"},
    {"name": "dong2308/tansuo-sub", "url": "https://raw.githubusercontent.com/dong2308/tansuo-sub/main/clash.yaml"},
    {"name": "asgharkapk/Sub-Config-Extractor", "url": "https://raw.githubusercontent.com/asgharkapk/Sub-Config-Extractor/main/output_configs/clash/MatinGhanbari/-super-sub.yaml"},
    {"name": "AzadNetCH/Clash", "url": "https://raw.githubusercontent.com/AzadNetCH/Clash/main/AzadNet_hy.txt"},
    {"name": "vastguo/clash-nodes", "url": "https://raw.githubusercontent.com/vastguo/clash-nodes/main/clash/latest.yaml"},
    {"name": "splatedk-web/splatevpn-xray-client", "url": "https://raw.githubusercontent.com/splatedk-web/splatevpn-xray-client/main/app/src/main/assets/preset_harvester.txt"},
    {"name": "oversizexl/FreeSubsCheck", "url": "https://raw.githubusercontent.com/oversizexl/FreeSubsCheck/main/kooker.jp.txt"},
    {"name": "huajiacike888/chatgpt-bot", "url": "https://raw.githubusercontent.com/huajiacike888/chatgpt-bot/main/tools/mihomo/providers/subscription.yaml"},
    {"name": "hkwgit2024/TVBOXZD2", "url": "https://raw.githubusercontent.com/hkwgit2024/TVBOXZD2/main/clash_config.yaml"},
    {"name": "233mawile/subtrans", "url": "https://raw.githubusercontent.com/233mawile/subtrans/main/fixtures/largeSubscription.yaml"},
    {"name": "lza6/YoloBase-VPN-Family-Reverse", "url": "https://raw.githubusercontent.com/lza6/YoloBase-VPN-Family-Reverse/main/data/pool/yolobase_family_pool.txt"},
    {"name": "DTQHYW/Automatic_cawling_mibei_Nodes", "url": "https://raw.githubusercontent.com/DTQHYW/Automatic_cawling_mibei_Nodes/main/subscriptions/clash.yaml"},
    {"name": "tglaoshiji/nodeshare", "url": "https://raw.githubusercontent.com/tglaoshiji/nodeshare/main/2025/8/clash.yaml"},
    {"name": "ShatakVPN/ConfigForge-V2Ray", "url": "https://raw.githubusercontent.com/ShatakVPN/ConfigForge-V2Ray/main/configs/lt/vless.txt"},
    {"name": "jiuzihe36/free-vpn-sub", "url": "https://raw.githubusercontent.com/jiuzihe36/free-vpn-sub/main/sub/all.raw.txt"},
    {"name": "wa3duck/freenodes", "url": "https://raw.githubusercontent.com/wa3duck/freenodes/main/output/clash.yaml"},
    {"name": "flaafix/AetrisVPN", "url": "https://raw.githubusercontent.com/flaafix/AetrisVPN/main/AetrisVPN.txt"},
    {"name": "V2MA-VPN-CONFIGS/V2MA-vpn-v2ray-configs", "url": "https://raw.githubusercontent.com/V2MA-VPN-CONFIGS/V2MA-vpn-v2ray-configs/main/free sub/17@v2ma_apk(28-11-404).txt"},
    {"name": "codelabhq/clash-warp-config", "url": "https://raw.githubusercontent.com/codelabhq/clash-warp-config/main/config/Computer.yaml"},
    {"name": "farshid78/Free-v2ray-Configs", "url": "https://raw.githubusercontent.com/farshid78/Free-v2ray-Configs/main/all/clash.yaml"},
    {"name": "ReaJason/Clash-Butler", "url": "https://raw.githubusercontent.com/ReaJason/Clash-Butler/master/clash.yaml"},
    {"name": "aviamastersgh/vpn-free-russia", "url": "https://raw.githubusercontent.com/aviamastersgh/vpn-free-russia/main/all_configs.txt"},
    {"name": "wjl110/sure_subscribe-main", "url": "https://raw.githubusercontent.com/wjl110/sure_subscribe-main/master/subscribe/clash.yml"},
    {"name": "MatinGhanbari/v2ray-configs", "url": "https://raw.githubusercontent.com/MatinGhanbari/v2ray-configs/main/subscriptions/v2ray/subs/sub1.txt"},
    {"name": "aivey565/free-nodes", "url": "https://raw.githubusercontent.com/aivey565/free-nodes/main/output/free-nodes-full.yaml"},
    {"name": "farzadradin7/v22fr", "url": "https://raw.githubusercontent.com/farzadradin7/v22fr/main/sub.yaml"},
    {"name": "mary20050218/aws-sub", "url": "https://raw.githubusercontent.com/mary20050218/aws-sub/main/aws-clash.yaml"},
    {"name": "wzt20081/yaml", "url": "https://raw.githubusercontent.com/wzt20081/yaml/main/Nexitally_Clash.yml"},
    {"name": "kitewright-dev/Panther-VPN", "url": "https://raw.githubusercontent.com/kitewright-dev/Panther-VPN/main/worker/fixtures/real-pool.txt"},
    {"name": "proco2024/channel", "url": "https://raw.githubusercontent.com/proco2024/channel/main/Telegram:@config_proxy-14040909-042-clash.yaml"},
    {"name": "FereydoonEisapour/Server-Tester", "url": "https://raw.githubusercontent.com/FereydoonEisapour/Server-Tester/main/recived_files/ServerByType/vless.txt"},
    {"name": "maomao94/auto-subscribe", "url": "https://raw.githubusercontent.com/maomao94/auto-subscribe/main/subscribe/clash.yml"},
    {"name": "2530ZZZ/free", "url": "https://raw.githubusercontent.com/2530ZZZ/free/main/mihomo.yaml"},
    {"name": "starkiller43/sublist", "url": "https://raw.githubusercontent.com/starkiller43/sublist/main/clash.yml"},
    {"name": "VOID-Anonymity/V.O.I.D-VPN_Bypass", "url": "https://raw.githubusercontent.com/VOID-Anonymity/V.O.I.D-VPN_Bypass/main/url_work.txt"},
    {"name": "lutfiatuln/node-pool", "url": "https://raw.githubusercontent.com/lutfiatuln/node-pool/main/output/clash.yaml"},
    {"name": "mehrasraziii/Mehrasrazi", "url": "https://raw.githubusercontent.com/mehrasraziii/Mehrasrazi/main/sub/clash-meta.yml"},
    {"name": "reasw/permalink", "url": "https://raw.githubusercontent.com/reasw/permalink/main/proxy/clash.yaml"},
    {"name": "hugohhuang/ql", "url": "https://raw.githubusercontent.com/hugohhuang/ql/main/clash_config.yaml"},
    {"name": "Abdulhossein/V2RayCFGDumper", "url": "https://raw.githubusercontent.com/Abdulhossein/V2RayCFGDumper/main/sub.txt"},
    {"name": "davudsedft/purvpn", "url": "https://raw.githubusercontent.com/davudsedft/purvpn/main/links/vless.txt"},
    {"name": "YCHDDZZ/free-proxy", "url": "https://raw.githubusercontent.com/YCHDDZZ/free-proxy/main/free/cg2.txt"},
    {"name": "user001-RGB/sub-pool", "url": "https://raw.githubusercontent.com/user001-RGB/sub-pool/main/sub.txt"},
    {"name": "shihun1597/shihun1597", "url": "https://raw.githubusercontent.com/shihun1597/shihun1597/main/sub/sub.txt"},
    {"name": "xifan001-lab/clash-sub", "url": "https://raw.githubusercontent.com/xifan001-lab/clash-sub/main/clash.yaml"},
    {"name": "DukeMehdi/FreeList-V2ray-Configs", "url": "https://raw.githubusercontent.com/DukeMehdi/FreeList-V2ray-Configs/main/Configs/All-DukeMehdi-Configs.txt"},
    {"name": "dostmehdi/v2ray-configs", "url": "https://raw.githubusercontent.com/dostmehdi/v2ray-configs/main/IRC_tested.txt"},
    {"name": "MohsenReyhani/vless-subscriptions", "url": "https://raw.githubusercontent.com/MohsenReyhani/vless-subscriptions/main/subs.txt"},
    {"name": "737656204-png/clash-meta-config", "url": "https://raw.githubusercontent.com/737656204-png/clash-meta-config/main/clash_meta_android.yaml"},
    {"name": "lorenzazy7kenyon/free-vpn-subscriptions", "url": "https://raw.githubusercontent.com/lorenzazy7kenyon/free-vpn-subscriptions/main/output/clash.yaml"},
    {"name": "Strongmiao168/Clash", "url": "https://raw.githubusercontent.com/Strongmiao168/Clash/main/0318clash.yml"},
    {"name": "zhangph7/clash-sub", "url": "https://raw.githubusercontent.com/zhangph7/clash-sub/main/clash.yaml"},
    {"name": "yjj798/free-hiddify-sub", "url": "https://raw.githubusercontent.com/yjj798/free-hiddify-sub/main/subscription.txt"},
    {"name": "sfyyes92/ziyuanfenxiangshi", "url": "https://raw.githubusercontent.com/sfyyes92/ziyuanfenxiangshi/main/output/clash.yaml"},
    {"name": "saadati-mohammad/proxy-subscription", "url": "https://raw.githubusercontent.com/saadati-mohammad/proxy-subscription/main/subscriptions/nl.yaml"},
    {"name": "liketolivefree/kobabi", "url": "https://raw.githubusercontent.com/liketolivefree/kobabi/main/prov_clash.yaml"},
    {"name": "arista-project/Arista-Panel", "url": "https://raw.githubusercontent.com/arista-project/Arista-Panel/main/Arista_clash.yaml"},
    {"name": "xiaoxishui123/clash", "url": "https://raw.githubusercontent.com/xiaoxishui123/clash/master/new_subscription.yaml"},
    {"name": "sunshinehome/zidong", "url": "https://raw.githubusercontent.com/sunshinehome/zidong/main/00627精选clash.yaml.txt"},
    {"name": "lq707904686/free-nodes", "url": "https://raw.githubusercontent.com/lq707904686/free-nodes/main/links.txt"},
    {"name": "meroseem/acaesub", "url": "https://raw.githubusercontent.com/meroseem/acaesub/main/output/clash.yaml"},
    {"name": "cfen24713-debug/clash-merged-subscription", "url": "https://raw.githubusercontent.com/cfen24713-debug/clash-merged-subscription/main/clash.yaml"},
    {"name": "vomw/sakha1370-OpenRay", "url": "https://raw.githubusercontent.com/vomw/sakha1370-OpenRay/main/output_iran/converted/others_top100_clash_config.yaml"},
    {"name": "BarqDev1/vless-aggregator", "url": "https://raw.githubusercontent.com/BarqDev1/vless-aggregator/main/all_universal.txt"},
    {"name": "Realmec21/Xer0x-vless-hub", "url": "https://raw.githubusercontent.com/Realmec21/Xer0x-vless-hub/main/subscriptions/clash.yaml"},
    {"name": "zhangguanxi/VPN", "url": "https://raw.githubusercontent.com/zhangguanxi/VPN/main/12138clash.yml"},
    {"name": "ResistalProxy/V2Ray", "url": "https://raw.githubusercontent.com/ResistalProxy/V2Ray/master/server.txt"},
    {"name": "moneyfly1/jichangnodes", "url": "https://raw.githubusercontent.com/moneyfly1/jichangnodes/main/sub/250518/clash_config.yaml"},
    {"name": "peacefish/nodefree", "url": "https://raw.githubusercontent.com/peacefish/nodefree/main/sub/newclash.yaml"},
    {"name": "alpinebuster/continual-flowcrawl", "url": "https://raw.githubusercontent.com/alpinebuster/continual-flowcrawl/main/config/clash_config.yaml"},
    {"name": "ches2010/free-sub", "url": "https://raw.githubusercontent.com/ches2010/free-sub/main/clash.yaml"},
    {"name": "lyy00702/clash-node-aggregator", "url": "https://raw.githubusercontent.com/lyy00702/clash-node-aggregator/main/dist/clash.yaml"},
    {"name": "sjq11111/clash-config", "url": "https://raw.githubusercontent.com/sjq11111/clash-config/main/clash_config.yaml"},
    {"name": "EZI-JAN/mashti-vpn", "url": "https://raw.githubusercontent.com/EZI-JAN/mashti-vpn/main/v2ray.txt"},
    {"name": "shunfengziyuan/DY-Clash", "url": "https://raw.githubusercontent.com/shunfengziyuan/DY-Clash/main/06081clash.yml"},
    {"name": "LoneKingCode/free-proxy-db", "url": "https://raw.githubusercontent.com/LoneKingCode/free-proxy-db/main/proxies/all.txt"},
    {"name": "xituimao/spider-clash", "url": "https://raw.githubusercontent.com/xituimao/spider-clash/main/output/subscribe_all.txt"},
    {"name": "hzfsls/cfl", "url": "https://raw.githubusercontent.com/hzfsls/cfl/main/temp/clash_config.yaml"},
    {"name": "flymyd/mydblog-next", "url": "https://raw.githubusercontent.com/flymyd/mydblog-next/main/public/sub.txt"},
    {"name": "auuuu4/clash-sub-auto", "url": "https://raw.githubusercontent.com/auuuu4/clash-sub-auto/main/s/y37ocm2gmz4m018gwkfbrraeaijr/sub.yaml"},
    {"name": "skxxxkx666/freeport-manifest", "url": "https://raw.githubusercontent.com/skxxxkx666/freeport-manifest/main/public/free/20260731/clash.yaml"},
    {"name": "ssnn20012001-bot/v2ray-sub", "url": "https://raw.githubusercontent.com/ssnn20012001-bot/v2ray-sub/main/nodes.txt"},
    {"name": "fanqiang123com/free-nodes", "url": "https://raw.githubusercontent.com/fanqiang123com/free-nodes/main/clash.yaml"},
    {"name": "haishen121/haishen121.github.io", "url": "https://raw.githubusercontent.com/haishen121/haishen121.github.io/main/nodes/oneclash.yaml"},
    {"name": "xiaobao1980/airport-hub", "url": "https://raw.githubusercontent.com/xiaobao1980/airport-hub/main/subs/merged/tested_within.yaml"},
    {"name": "chhjb/free-sub", "url": "https://raw.githubusercontent.com/chhjb/free-sub/main/output/clash.yaml"},
    {"name": "g-hunter-g/awesome-vpn", "url": "https://raw.githubusercontent.com/g-hunter-g/awesome-vpn/main/key.txt"},
    {"name": "Lnkxx/Lnkx-test", "url": "https://raw.githubusercontent.com/Lnkxx/Lnkx-test/main/sub.txt"},
    {"name": "kzeng/free-proxy-airport", "url": "https://raw.githubusercontent.com/kzeng/free-proxy-airport/main/output/clash.yaml"},
    {"name": "xzm1219311/node-pipeline", "url": "https://raw.githubusercontent.com/xzm1219311/node-pipeline/main/out/1c-dc.yaml"},
    {"name": "teknovpnhub/v2ray-subscription", "url": "https://raw.githubusercontent.com/teknovpnhub/v2ray-subscription/main/warp.yaml"},
    {"name": "mahdisandughdaran-sys/vless-reality-sub", "url": "https://raw.githubusercontent.com/mahdisandughdaran-sys/vless-reality-sub/main/sub/lite.txt"},
    {"name": "jctaoo/ClashConfig", "url": "https://raw.githubusercontent.com/jctaoo/ClashConfig/main/tests/__snapshots__/mihomo-with-landing.yaml"},
    {"name": "getpower668/kuaiji-vpn", "url": "https://raw.githubusercontent.com/getpower668/kuaiji-vpn/master/dist/subscription.txt"},
    {"name": "atomhb/Auto_Update_Sub", "url": "https://raw.githubusercontent.com/atomhb/Auto_Update_Sub/main/sub.yaml"},
    {"name": "Z-ikko/ZikkO-Vpn-configs", "url": "https://raw.githubusercontent.com/Z-ikko/ZikkO-Vpn-configs/main/sub/2.txt"},
    {"name": "Stream-L/rss_school", "url": "https://raw.githubusercontent.com/Stream-L/rss_school/main/clash_config.yaml"},
    {"name": "owenlee3/my-nodes", "url": "https://raw.githubusercontent.com/owenlee3/my-nodes/main/output/shadowrocket.txt"},
    {"name": "lumia-1270/proxy-subscription", "url": "https://raw.githubusercontent.com/lumia-1270/proxy-subscription/main/dist/clash.yaml"},
    {"name": "mary20050218/fengniao-sub", "url": "https://raw.githubusercontent.com/mary20050218/fengniao-sub/main/fengniao-clash.yaml"},
    {"name": "YangLang116/auto_gen", "url": "https://raw.githubusercontent.com/YangLang116/auto_gen/master/clash/gen_clash_config.yaml"},
    {"name": "iboxz/free-v2ray-collector", "url": "https://raw.githubusercontent.com/iboxz/free-v2ray-collector/main/main/mix.txt"},
    {"name": "flaafix/AetrisVPN-black-list", "url": "https://raw.githubusercontent.com/flaafix/AetrisVPN-black-list/main/configs.txt"},
    {"name": "hermanb001/ProxyTest", "url": "https://raw.githubusercontent.com/hermanb001/ProxyTest/main/subscribe/clash.yml"},
    {"name": "iii6/clash", "url": "https://raw.githubusercontent.com/iii6/clash/main/clash.yml"},
    {"name": "LalatinaHub/LatinaSub", "url": "https://raw.githubusercontent.com/LalatinaHub/LatinaSub/main/result/clash.yaml"},
    {"name": "AkitaFI/config", "url": "https://raw.githubusercontent.com/AkitaFI/config/main/sub/60d7ce57_vless.txt"},
    {"name": "baittt122/clash-cn-subscription", "url": "https://raw.githubusercontent.com/baittt122/clash-cn-subscription/main/clash.yaml"},
    {"name": "zengzhenhao8-hub/jp-fast-clean-sub", "url": "https://raw.githubusercontent.com/zengzhenhao8-hub/jp-fast-clean-sub/main/jp-fastest-green.yaml"},
    {"name": "mahdisandughdaran-sys/xhttp-sub", "url": "https://raw.githubusercontent.com/mahdisandughdaran-sys/xhttp-sub/main/sub.txt"},
    {"name": "kaneki649717/free-nodes-sub", "url": "https://raw.githubusercontent.com/kaneki649717/free-nodes-sub/main/sub.yaml"},
    {"name": "sicenl67-create/clash-nodes", "url": "https://raw.githubusercontent.com/sicenl67-create/clash-nodes/main/clash-nodes.yaml"},
    {"name": "mahdisandughdaran-sys/vless-ws-tls-sub", "url": "https://raw.githubusercontent.com/mahdisandughdaran-sys/vless-ws-tls-sub/main/sub/lite.txt"},
    {"name": "DrMinh-cpac/vless", "url": "https://raw.githubusercontent.com/DrMinh-cpac/vless/main/sub/clash-meta.yml"},
    {"name": "Daey886/warp-nodes", "url": "https://raw.githubusercontent.com/Daey886/warp-nodes/main/dist/clash.yaml"},
    {"name": "saTrx/config", "url": "https://raw.githubusercontent.com/saTrx/config/main/v2ray"},
    {"name": "loss-and-quick/Kasumi-Proxy", "url": "https://raw.githubusercontent.com/loss-and-quick/Kasumi-Proxy/main/crates/kasumi-core/src/sub_apply.rs"},
    {"name": "leolong365/clashmgr", "url": "https://raw.githubusercontent.com/leolong365/clashmgr/main/fixtures/mihomo-sample.yaml"},
    {"name": "lucas8864/freesub", "url": "https://raw.githubusercontent.com/lucas8864/freesub/main/output/clash.yaml"},
    {"name": "xiaomai299/DY-Clash", "url": "https://raw.githubusercontent.com/xiaomai299/DY-Clash/main/1004clash.yml"},
    {"name": "zxcursedzxc0721/vless-subscriptions", "url": "https://raw.githubusercontent.com/zxcursedzxc0721/vless-subscriptions/main/all/vless.txt"},
    {"name": "st0rer/proxy-sub", "url": "https://raw.githubusercontent.com/st0rer/proxy-sub/main/clash.yaml"},
    {"name": "splatedk-web/vless-splate-configs-country", "url": "https://raw.githubusercontent.com/splatedk-web/vless-splate-configs-country/main/subscriptions/clash.yaml"},
    {"name": "yuhaoliang25/wula_reg", "url": "https://raw.githubusercontent.com/yuhaoliang25/wula_reg/main/sub.yaml"},
    {"name": "imnocrew/vpn-configs", "url": "https://raw.githubusercontent.com/imnocrew/vpn-configs/master/ru.txt"},
    {"name": "alirezaghta-cpu/config-boost-bot", "url": "https://raw.githubusercontent.com/alirezaghta-cpu/config-boost-bot/main/data/subscription.txt"},
    {"name": "clashv2ray-hub/clashv2rayshare", "url": "https://raw.githubusercontent.com/clashv2ray-hub/clashv2rayshare/main/a/2024/1/20240101.txt"},
    {"name": "VieNchikkk/VieNLink", "url": "https://raw.githubusercontent.com/VieNchikkk/VieNLink/main/seed.txt"},
    {"name": "7Sageer/sublink-worker", "url": "https://raw.githubusercontent.com/7Sageer/sublink-worker/main/test/fixtures/client-compat/share-links.txt"},
    {"name": "ziaistan-official/v2ray-configs", "url": "https://raw.githubusercontent.com/ziaistan-official/v2ray-configs/main/all_configs.txt"},
    {"name": "oxi-proxy/clash-rs", "url": "https://raw.githubusercontent.com/oxi-proxy/clash-rs/master/bench/proxy-throughput.yaml"},
    {"name": "357071618/PicGo", "url": "https://raw.githubusercontent.com/357071618/PicGo/main/clash.yml"},
    {"name": "fgeeuu3u3u/CSST-TDA-CNN", "url": "https://raw.githubusercontent.com/fgeeuu3u3u/CSST-TDA-CNN/main/Clash.for.Linux/clash-for-linux/temp/clash_config.yaml"},
    {"name": "elvisl8/sub-collector", "url": "https://raw.githubusercontent.com/elvisl8/sub-collector/main/out/merged-clash.yaml"},
    {"name": "evangrubb/sub-speedtest", "url": "https://raw.githubusercontent.com/evangrubb/sub-speedtest/main/front.yaml"},
    {"name": "lwq6504/DY-Clash", "url": "https://raw.githubusercontent.com/lwq6504/DY-Clash/main/1201Fi-fast-clash.yml"},
    {"name": "sakha1370/OpenRay", "url": "https://raw.githubusercontent.com/sakha1370/OpenRay/main/output_iran/converted/mci_top100_clash_config.yaml"},
    {"name": "AzurePath749/tvbox-subscription", "url": "https://raw.githubusercontent.com/AzurePath749/tvbox-subscription/main/dist/tvbox.yaml"},
    {"name": "hulibuld/free-nodes-daily", "url": "https://raw.githubusercontent.com/hulibuld/free-nodes-daily/main/output/full_clash.yaml"},
    {"name": "karingnode/karingnode.github.io", "url": "https://raw.githubusercontent.com/karingnode/karingnode.github.io/main/uploads/2025/12/0-20251201.txt"},
    {"name": "awwy1222/node-checker-sub", "url": "https://raw.githubusercontent.com/awwy1222/node-checker-sub/main/sub.yaml"},
    {"name": "telegeam/freenode", "url": "https://raw.githubusercontent.com/telegeam/freenode/master/clash.yaml"},
]

# 自动发现脚本（collector/discover.py）验证通过的新源会追加到 collector/sources_auto.json，
# 采集时与内置 SOURCES 合并；不在本文件里手改自动源。
AUTO_SOURCES_FILE = Path(__file__).resolve().parent / "sources_auto.json"


def load_auto_sources() -> list[dict]:
    if not AUTO_SOURCES_FILE.exists():
        return []
    try:
        raw = json.loads(AUTO_SOURCES_FILE.read_text("utf-8"))
    except Exception as exc:
        print(f"warning: cannot read {AUTO_SOURCES_FILE.name}: {exc}", file=sys.stderr)
        return []
    if not isinstance(raw, list):
        return []
    seen = {str(x.get("url") or "") for x in SOURCES}
    out: list[dict] = []
    for it in raw:
        if not isinstance(it, dict):
            continue
        name, url = str(it.get("name") or "").strip(), str(it.get("url") or "").strip()
        if not name or not url or url in seen:
            continue
        seen.add(url)
        out.append({"name": name, "url": url})
    return out


SOURCES += load_auto_sources()

# 非 GitHub 的网页源（手工筛选的站点 / 每日文章）：collector/sources_web.json
# - kind=direct: 固定订阅地址（站点每日更新同一个 URL）
# - kind=article: 先抓列表页，找最新一篇带日期的文章，再从文章里提取当日订阅文件
WEB_SOURCES_FILE = Path(__file__).resolve().parent / "sources_web.json"
WEB_SOURCES_AUTO_FILE = Path(__file__).resolve().parent / "sources_web_auto.json"


def load_web_sources() -> list[dict]:
    seen = {str(x.get("url") or "") for x in SOURCES}
    out: list[dict] = []
    for path in (WEB_SOURCES_FILE, WEB_SOURCES_AUTO_FILE):
        if not path.exists():
            continue
        try:
            raw = json.loads(path.read_text("utf-8"))
        except Exception as exc:
            print(f"warning: cannot read {path.name}: {exc}", file=sys.stderr)
            continue
        if not isinstance(raw, list):
            continue
        for it in raw:
            if not isinstance(it, dict):
                continue
            name = str(it.get("name") or "").strip()
            url = str(it.get("url") or "").strip()
            kind = str(it.get("kind") or "direct").strip().lower()
            if not name or not url or kind not in ("direct", "article") or url in seen:
                continue
            seen.add(url)
            src = dict(it)
            src.update({"name": name, "url": url, "kind": kind, "_web": True})
            out.append(src)
    return out


SOURCES += load_web_sources()

# 订阅策略组里地区的展示顺序：常用的放前面，其余按节点数排序。
REGION_ORDER = [
    "HK", "TW", "JP", "SG", "US", "GB", "DE", "FR", "NL", "CA", "AU", "KR",
    "RU", "IN", "TR", "BR", "UA", "ES", "IT", "PL", "MX", "SE", "CH", "FI",
    "AR", "VN", "TH", "MY", "PH", "ID", "AE", "CN", "XX",
]
VERSION = "v0.11.0"
LITE_COUNT = 30
NODE_HISTORY_LEN = 48  # 每 30 分钟一轮，48 轮 = 24 小时
GEO_LOOKUP_LIMIT = 300
EXIT_CHECK_PER_REGION = 25
EXIT_CHECK_BATCH = 100
# 严格延迟复测：存活节点体检时对同一节点连续测 3 次（取中位数，记录最小/最大/波动与成功次数），
# 少于 2 次成功的节点直接淘汰，避免单次偶然低值（例如临时代理缓存/本地回环）污染排行。
STRICT_LATENCY_SAMPLES = 3
STRICT_LATENCY_MIN_OK = 2
STRICT_LATENCY_URL = "https://www.gstatic.com/generate_204"

# 体检：每批交给同一个 Mihomo 实例的存活节点数（每个节点开一个本地 mixed 监听口用于取出口 IP）
QUALITY_BATCH = 50
# 体检里的服务连通测试：返回 200/204 即记为可通（只能说明「能打开」，不代表会员或全区解锁）
SERVICES = [
    {"id": "google", "name": "Google", "url": "https://www.google.com/generate_204"},
    {"id": "youtube", "name": "YouTube", "url": "https://www.youtube.com/"},
    {"id": "github", "name": "GitHub", "url": "https://github.com/"},
    {"id": "chatgpt", "name": "ChatGPT", "url": "https://chatgpt.com/"},
    {"id": "claude", "name": "Claude", "url": "https://claude.ai/"},
    {"id": "gemini", "name": "Gemini", "url": "https://gemini.google.com/"},
    {"id": "netflix", "name": "Netflix", "url": "https://www.netflix.com/title/81215567"},
    {"id": "disney", "name": "Disney+", "url": "https://www.disneyplus.com/"},
    {"id": "tiktok", "name": "TikTok", "url": "https://www.tiktok.com/"},
    {"id": "spotify", "name": "Spotify", "url": "https://open.spotify.com/"},
    {"id": "telegram", "name": "Telegram", "url": "https://telegram.org/"},
    {"id": "x", "name": "X", "url": "https://x.com/"},
]
SERVICE_IDS = [s["id"] for s in SERVICES]
FRAUD_RE = re.compile(r"Fraud Score:\s*(\d+)")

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

# —— 国家/地区：中文名、旗帜与 ISO 码来自 CLDR（babel）与 ISO 3166（pycountry），不再手写国家名称表 ——
_ZH = Locale.parse("zh_Hans")
_ZH_HANT = Locale.parse("zh_Hant")
_EN = Locale.parse("en")
COUNTRY_CODES = frozenset(k for k in _ZH.territories if len(k) == 2 and k.isalpha())
# CLDR 的官方全称偏长（如「中国香港特别行政区」「阿拉伯联合酋长国」），界面沿用更短的常用叫法。
_COUNTRY_ZH_OVERRIDES = {
    "HK": "香港", "MO": "澳门", "AE": "阿联酋", "BA": "波黑", "DO": "多米尼加", "ID": "印尼",
}


def country_name_zh(code: str, fallback: str = "") -> str:
    code = (code or "").strip().upper()
    if code in ("", "ZZ"):
        return fallback or code
    return _COUNTRY_ZH_OVERRIDES.get(code) or _ZH.territories.get(code) or fallback or code


def _iso3(code: str) -> str:
    c = pycountry.countries.get(alpha_2=code)
    return c.alpha_3 if c else ""


# 参与「按节点名猜地区」的常用地区（顺序即优先级）；其余国家交给 geo / 出口实测，避免把英文常用词误判成国家。
# 城市与俗称属于业务补充词，其余别名由 CLDR 中英文名 + ISO alpha-3 自动生成。
_EXTRA_REGION_WORDS = {
    "HK": ("香港", "Hong Kong"),
    "JP": ("东京", "大阪", "Tokyo", "Osaka"),
    "SG": ("狮城",),
    "US": ("洛杉矶", "纽约", "西雅图", "硅谷", "Los Angeles", "New York", "Seattle"),
    "DE": ("法兰克福", "Frankfurt"),
    "GB": ("Britain",),
    "KR": ("Korea", "首尔", "Seoul"),
    "AU": ("澳洲",),
    "ID": ("印尼",),
    "AE": ("UAE",),
    "TR": ("Turkiye", "Türkiye"),
}


def _region_words(code: str) -> tuple[str, ...]:
    words: set[str] = set()
    for loc in (_ZH, _ZH_HANT, _EN):
        name = loc.territories.get(code)
        if name:
            words.add(name)
    words.add(country_name_zh(code))
    iso3 = _iso3(code)
    if iso3:
        words.add(iso3)
    for w in _EXTRA_REGION_WORDS.get(code, ()):
        words.add(w)
    # 两个字母的拉丁词容易误伤，只保留 3 位以上（ISO alpha-3 如 USA/HKG/SGP）或含中文的词做子串匹配。
    usable = [w.lower() for w in words if len(w) >= 3 or any(ord(ch) > 127 for ch in w)]
    return tuple(sorted(usable, key=len, reverse=True))


REGION_ALIASES: list[tuple[str, tuple[str, ...]]] = [(code, _region_words(code)) for code in REGION_ORDER]


def now_cst() -> datetime:
    return datetime.now(CST)


def flag_from_name(name: str) -> str | None:
    """Extract a country code from a regional-indicator flag emoji, if present."""
    chars = [c for c in name if 0x1F1E6 <= ord(c) <= 0x1F1FF]
    if len(chars) >= 2:
        a = chr(ord(chars[0]) - 0x1F1E6 + ord("A"))
        b = chr(ord(chars[1]) - 0x1F1E6 + ord("A"))
        code = a + b
        if code in COUNTRY_CODES:
            return code
    return None


def detect_region(name: str) -> tuple[str, str, str]:
    code = flag_from_name(name)
    low = name.lower()
    if not code:
        for c, words in REGION_ALIASES:
            if any(w in low for w in words):
                code = c
                break
    if not code:
        # Avoid matching short codes inside unrelated words.
        for c in REGION_ORDER:
            if re.search(rf"(?<![A-Za-z]){re.escape(c)}(?![A-Za-z])", name, re.I):
                code = c
                break
    if not code:
        return "其他", "XX", "🌐"
    zh = country_name_zh(code)
    flag = chr(0x1F1E6 + ord(code[0]) - 65) + chr(0x1F1E6 + ord(code[1]) - 65)
    return zh, code, flag


def flag_for_code(code: str) -> str:
    code = (code or "").upper()
    if len(code) == 2 and all("A" <= c <= "Z" for c in code):
        return chr(0x1F1E6 + ord(code[0]) - 65) + chr(0x1F1E6 + ord(code[1]) - 65)
    return "🌐"


def region_from_code(code: str) -> tuple[str, str, str] | None:
    """ISO 国家码 → (中文名, 码, 国旗)；不认识的代码返回 None。"""
    code = (code or "").strip().upper()
    if not re.fullmatch(r"[A-Z]{2}", code) or code == "XX":
        return None
    zh = country_name_zh(code)
    return zh, code, flag_for_code(code)


def ip_api_batch(ips: list[str], fields: str, timeout: int = 10) -> list[dict]:
    """Query ip-api.com's free batch endpoint; returns one dict per input IP ({} on failure).

    Each chunk is tried twice. After two consecutive chunk failures the service is treated as down,
    and the remaining IPs come back as {} immediately so the caller can fall back to another provider
    instead of stalling on timeouts for minutes.
    """
    out: list[dict] = []
    consec_fail = 0
    down = False
    for i in range(0, len(ips), 100):
        chunk = ips[i:i + 100]
        if down:
            out.extend({} for _ in chunk)
            continue
        ok = False
        last_err: Exception | None = None
        for attempt in range(2):
            try:
                req = urllib.request.Request(
                    f"http://ip-api.com/batch?fields={fields}&lang=zh-CN",
                    data=json.dumps(chunk).encode("utf-8"),
                    headers={"Content-Type": "application/json", "User-Agent": f"NodePulse/{VERSION}"},
                )
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    rows = json.loads(r.read().decode("utf-8"))
                if isinstance(rows, list) and len(rows) == len(chunk):
                    out.extend(row if isinstance(row, dict) else {} for row in rows)
                    ok = True
                    break
                last_err = ValueError(f"unexpected batch response ({type(rows).__name__})")
            except Exception as exc:
                last_err = exc
            time.sleep(0.6 if attempt == 0 else 0)
        if ok:
            consec_fail = 0
        else:
            print(f"ip-api batch failed: {type(last_err).__name__}: {last_err}"[:200], file=sys.stderr)
            out.extend({} for _ in chunk)
            consec_fail += 1
            if consec_fail >= 2:
                down = True
    return out


def ipwho_lookup(ips: list[str], workers: int = 12, timeout: float = 8.0) -> dict[str, dict]:
    """Fallback geolocation via ipwho.is (HTTPS, no key); returns ip-api-shaped rows. Best effort."""
    if not ips:
        return {}
    def one(ip: str) -> tuple[str, dict]:
        try:
            r = _HTTP.get(f"https://ipwho.is/{ip}", timeout=timeout)
            if r.status_code != 200:
                return ip, {}
            d = r.json()
            if not isinstance(d, dict) or not d.get("success") or not d.get("country_code"):
                return ip, {}
            conn = d.get("connection") or {}
            asn = conn.get("asn")
            org = str(conn.get("org") or conn.get("isp") or "")
            return ip, {
                "status": "success",
                "country": d.get("country") or "",
                "countryCode": str(d.get("country_code") or "").upper(),
                "isp": str(conn.get("isp") or org),
                "org": org,
                "as": (f"AS{asn} {org}".strip() if asn else ""),
                "asname": org,
                "proxy": False,
                "hosting": str(conn.get("type") or "").lower() == "hosting",
                "mobile": False,
                "query": ip,
                "_via": "ipwho.is",
            }
        except Exception:
            return ip, {}

    out: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(ips))) as ex:
        for ip, row in ex.map(one, ips):
            if row:
                out[ip] = row
    return out


def locate_ips(ips: list[str], fields: str) -> list[dict]:
    """ip-api batch first; whatever it fails to answer is retried through ipwho.is."""
    rows = ip_api_batch(ips, fields)
    missing = [ip for ip, row in zip(ips, rows) if row.get("status") != "success"]
    if missing:
        fb = ipwho_lookup(missing)
        print(f"ip-api missed {len(missing)}/{len(ips)} IPs, ipwho.is answered {len(fb)}")
        rows = [
            (fb.get(ip) or row) if row.get("status") != "success" else row
            for ip, row in zip(ips, rows)
        ]
    return rows


def geolocate_servers(servers: list[str]) -> dict[str, tuple[str, str, str]]:
    """Fill in regions for nodes whose names don't say where they are (ip-api batch, ipwho.is fallback)."""
    if not servers:
        return {}
    host_to_ip: dict[str, str] = {}
    for server in servers:
        s = str(server or "").strip().strip("[]")
        try:
            ip = str(ipaddress.ip_address(s))
        except ValueError:
            try:
                ip = socket.gethostbyname(s)
            except Exception:
                continue
        try:
            if not ipaddress.ip_address(ip).is_global:
                continue
        except ValueError:
            continue
        host_to_ip[s] = ip
    unique_ips = sorted(set(host_to_ip.values()))
    geo_by_ip: dict[str, tuple[str, str, str]] = {}
    rows = locate_ips(unique_ips, "status,country,countryCode")
    for ip, row in zip(unique_ips, rows):
        if row.get("status") == "success" and row.get("countryCode"):
            code = str(row["countryCode"]).upper()
            zh = country_name_zh(code, str(row.get("country") or ""))
            geo_by_ip[ip] = (zh, code, flag_for_code(code))
    return {host: geo_by_ip[ip] for host, ip in host_to_ip.items() if ip in geo_by_ip}


def is_public_server(server: str) -> bool:
    s = (server or "").strip().strip("[]")
    if not s or s.lower() in {"localhost", "0.0.0.0", "::", "::1"}:
        return False
    if s.endswith(".local") or s.endswith(".lan"):
        return False
    try:
        ip = ipaddress.ip_address(s)
        return ip.is_global
    except ValueError:
        return True


# —— 分享链接（vless:// vmess:// trojan:// ss:// hysteria2:// tuic://）解析为 Clash 节点 ——
LINK_RE = re.compile(r"(?:vless|vmess|trojan|ss|hysteria2|hy2|tuic)://[^\s\"'<>]+")


def _b64d(s: str) -> bytes:
    s = s.strip().replace("-", "+").replace("_", "/")
    return base64.b64decode(s + "=" * (-len(s) % 4), validate=False)


def _to_int(v, default: int = 0) -> int:
    try:
        return int(str(v).strip())
    except Exception:
        return default


def _link_name(raw: str, fallback: str) -> str:
    return (urllib.parse.unquote(raw or "").replace("\n", " ").strip() or fallback)[:80]


def _stream_opts(p: dict, net: str, path: str, host: str, service: str = "") -> None:
    if net == "ws":
        p["network"] = "ws"
        opts: dict = {"path": path or "/"}
        if host:
            opts["headers"] = {"Host": host}
        p["ws-opts"] = opts
    elif net == "grpc":
        p["network"] = "grpc"
        p["grpc-opts"] = {"grpc-service-name": service or path or host or ""}
    elif net in ("h2", "http") and p["type"] in ("vmess", "vless"):
        p["network"] = "h2"
        p["h2-opts"] = {"host": [host] if host else [], "path": path or "/"}


def parse_vmess(link: str) -> dict | None:
    body = link[len("vmess://"):].split("#")[0].strip()
    try:
        j = json.loads(_b64d(body).decode("utf-8", errors="ignore"))
    except Exception:
        return None
    if not isinstance(j, dict):
        return None
    add, port = str(j.get("add") or "").strip(), _to_int(j.get("port"))
    if not add or not port or not j.get("id"):
        return None
    p = {
        "name": _link_name(str(j.get("ps") or ""), f"vmess-{add}:{port}"), "type": "vmess", "server": add,
        "port": port, "uuid": str(j.get("id")), "alterId": _to_int(j.get("aid")),
        "cipher": str(j.get("scy") or "auto") or "auto", "udp": True,
    }
    host, path = str(j.get("host") or ""), str(j.get("path") or "")
    _stream_opts(p, str(j.get("net") or "tcp").lower(), path, host)
    tls = str(j.get("tls") or "").lower()
    if tls in ("tls", "1", "true", "reality"):
        p["tls"] = True
        sni = str(j.get("sni") or host or "")
        if sni:
            p["servername"] = sni
        p["skip-cert-verify"] = True
    fp = str(j.get("fp") or "").strip()
    if fp:
        p["client-fingerprint"] = fp
    return p


def _url_query(u) -> dict:
    return urllib.parse.parse_qs(u.query)


def _qget(q: dict, key: str) -> str:
    return (q.get(key) or [""])[0].strip()


def parse_vless(link: str) -> dict | None:
    u = urllib.parse.urlsplit(link)
    if not u.hostname or not u.port or not u.username:
        return None
    q = _url_query(u)
    sec = _qget(q, "security").lower()
    p = {
        "name": _link_name(u.fragment, f"vless-{u.hostname}:{u.port}"), "type": "vless", "server": u.hostname,
        "port": _to_int(u.port), "uuid": urllib.parse.unquote(u.username), "udp": True,
    }
    flow = _qget(q, "flow")
    if flow:
        p["flow"] = flow
    if sec in ("tls", "reality", "xtls"):
        p["tls"] = True
        sni = _qget(q, "sni") or _qget(q, "peer") or _qget(q, "host")
        if sni:
            p["servername"] = sni
        p["skip-cert-verify"] = True
        p["client-fingerprint"] = _qget(q, "fp") or "chrome"
    if sec == "reality":
        pbk = _qget(q, "pbk")
        if not pbk:
            return None
        p["reality-opts"] = {"public-key": pbk, "short-id": _qget(q, "sid")}
    _stream_opts(p, (_qget(q, "type") or "tcp").lower(), urllib.parse.unquote(_qget(q, "path")),
                 _qget(q, "host"), _qget(q, "serviceName"))
    alpn = _qget(q, "alpn")
    if alpn:
        p["alpn"] = [x for x in alpn.split(",") if x]
    return p


def parse_trojan(link: str) -> dict | None:
    u = urllib.parse.urlsplit(link)
    if not u.hostname or not u.port or not u.username:
        return None
    q = _url_query(u)
    p = {
        "name": _link_name(u.fragment, f"trojan-{u.hostname}:{u.port}"), "type": "trojan", "server": u.hostname,
        "port": _to_int(u.port), "password": urllib.parse.unquote(u.username), "udp": True,
        "sni": _qget(q, "sni") or _qget(q, "peer") or u.hostname, "skip-cert-verify": True,
    }
    _stream_opts(p, (_qget(q, "type") or "tcp").lower(), urllib.parse.unquote(_qget(q, "path")),
                 _qget(q, "host"), _qget(q, "serviceName"))
    fp = _qget(q, "fp")
    if fp:
        p["client-fingerprint"] = fp
    alpn = _qget(q, "alpn")
    if alpn:
        p["alpn"] = [x for x in alpn.split(",") if x]
    return p


def ss_plugin_to_clash(plugin_spec: str) -> tuple[str, dict] | None:
    """Convert a SIP003 `plugin=...` value from an ss:// link into Mihomo's plugin/plugin-opts fields."""
    spec = urllib.parse.unquote(plugin_spec or "").strip()
    if not spec:
        return None
    parts = [x.strip() for x in spec.split(";") if x.strip()]
    if not parts:
        return None
    name = parts[0].lower()
    kv: dict[str, str] = {}
    flags: set[str] = set()
    for item in parts[1:]:
        if "=" in item:
            k, v = item.split("=", 1)
            kv[k.strip()] = v.strip()
        else:
            flags.add(item.strip())
    if name in ("obfs-local", "obfs", "simple-obfs"):
        opts: dict = {"mode": kv.get("obfs") or kv.get("mode") or "http"}
        host = kv.get("obfs-host") or kv.get("host")
        if host:
            opts["host"] = host
        return "obfs", opts
    if name == "v2ray-plugin":
        opts = {"mode": kv.get("mode") or "websocket"}
        if "tls" in flags or kv.get("tls", "").lower() in ("1", "true", "yes"):
            opts["tls"] = True
        for key in ("host", "path"):
            if kv.get(key):
                opts[key] = kv[key]
        if kv.get("mux"):
            opts["mux"] = kv["mux"].lower() in ("1", "true", "yes")
        return "v2ray-plugin", opts
    opts = dict(kv)
    for f in flags:
        opts[f] = True
    return parts[0], opts


def parse_ss(link: str) -> dict | None:
    body, _, frag = link[len("ss://"):].partition("#")
    body, _, query = body.partition("?")
    if "@" in body:
        userinfo, hostport = body.rsplit("@", 1)
        try:
            method_pw = userinfo if ":" in userinfo else _b64d(userinfo).decode("utf-8", errors="ignore")
        except Exception:
            return None
    else:
        try:
            dec = _b64d(body).decode("utf-8", errors="ignore")
        except Exception:
            return None
        if "@" not in dec:
            return None
        method_pw, hostport = dec.rsplit("@", 1)
        hostport = hostport.split("?")[0]
    if ":" not in method_pw or ":" not in hostport:
        return None
    method, pw = method_pw.split(":", 1)
    host, port_s = hostport.rsplit(":", 1)
    host = host.strip("[]").strip()
    m = re.match(r"\d+", port_s.strip().rstrip("/"))
    port = _to_int(m.group(0)) if m else 0
    if not host or not port or not method.strip():
        return None
    row = {
        "name": _link_name(frag, f"ss-{host}:{port}"), "type": "ss", "server": host, "port": port,
        "cipher": method.strip(), "password": pw, "udp": True,
    }
    qs = urllib.parse.parse_qs(query)
    plugin_spec = (qs.get("plugin") or [""])[0]
    if plugin_spec:
        plugin = ss_plugin_to_clash(plugin_spec)
        if plugin:
            row["plugin"], opts = plugin
            if opts:
                row["plugin-opts"] = opts
    return row


def parse_hysteria2(link: str) -> dict | None:
    u = urllib.parse.urlsplit(link)
    if not u.hostname or not u.port:
        return None
    q = _url_query(u)
    pwd = urllib.parse.unquote(u.username or "") or _qget(q, "password") or _qget(q, "auth")
    if not pwd:
        return None
    row = {
        "name": _link_name(u.fragment, f"hy2-{u.hostname}:{u.port}"), "type": "hysteria2", "server": u.hostname,
        "port": _to_int(u.port), "password": pwd, "sni": _qget(q, "sni") or _qget(q, "peer") or u.hostname,
        "skip-cert-verify": True,
    }
    obfs = _qget(q, "obfs")
    if obfs:
        row["obfs"] = obfs
        row["obfs-password"] = _qget(q, "obfs-password") or _qget(q, "obfs_password")
    alpn = _qget(q, "alpn")
    if alpn:
        row["alpn"] = [x for x in alpn.split(",") if x]
    return row


def parse_tuic(link: str) -> dict | None:
    u = urllib.parse.urlsplit(link)
    if not u.hostname or not u.port or not u.username:
        return None
    q = _url_query(u)
    cc = _qget(q, "congestion_control") or _qget(q, "congestion-controller") or "bbr"
    urm = _qget(q, "udp_relay_mode") or _qget(q, "udp-relay-mode") or "native"
    row = {
        "name": _link_name(u.fragment, f"tuic-{u.hostname}:{u.port}"), "type": "tuic", "server": u.hostname,
        "port": _to_int(u.port), "uuid": urllib.parse.unquote(u.username),
        "password": urllib.parse.unquote(u.password or ""), "sni": _qget(q, "sni") or u.hostname,
        "skip-cert-verify": True,
        "udp-relay-mode": urm if urm in ("native", "quic") else "native",
        "congestion-controller": cc if cc in ("bbr", "cubic", "new_reno") else "bbr",
    }
    alpn = _qget(q, "alpn")
    if alpn:
        row["alpn"] = [x for x in alpn.split(",") if x]
    return row


LINK_PARSERS = {
    "vmess": parse_vmess, "vless": parse_vless, "trojan": parse_trojan, "ss": parse_ss,
    "hysteria2": parse_hysteria2, "hy2": parse_hysteria2, "tuic": parse_tuic,
}


def parse_share_links(text: str) -> list[dict]:
    """把一行行 vless:// / vmess:// / trojan:// / ss:// / hysteria2:// 分享链接转成 Clash 代理字典。"""
    rows: list[dict] = []
    for m in LINK_RE.finditer(text or ""):
        fn = LINK_PARSERS.get(m.group(0).split("://", 1)[0])
        if not fn:
            continue
        try:
            p = fn(m.group(0))
        except Exception:
            p = None
        if isinstance(p, dict) and p.get("server") and p.get("port"):
            rows.append(p)
    return rows


def decode_possible_base64(text: str) -> str | None:
    compact = "".join(text.split())
    if len(compact) < 24:
        return None
    try:
        raw = base64.b64decode(compact + "=" * (-len(compact) % 4), validate=False)
        out = raw.decode("utf-8", errors="ignore")
        return out if ("proxies:" in out or "://" in out) else None
    except Exception:
        return None


# 连接复用 + 自动重试交给 requests / urllib3.Retry：raw.githubusercontent.com 并发拉取时偶发 503
# "Backend.max_conn reached"，原先手写的 3 次循环退避现在由 Retry(status_forcelist + backoff_factor) 处理。
_HTTP_RETRY = Retry(
    total=3, connect=2, read=2, status=3, backoff_factor=1.2,
    status_forcelist=(500, 502, 503, 504), allowed_methods=frozenset(["GET"]), raise_on_status=False,
)
_HTTP = requests.Session()
_HTTP.headers.update({"User-Agent": f"NodePulse/{VERSION} (+https://github.com/badhope/nodepulse)"})
_HTTP.mount("https://", HTTPAdapter(max_retries=_HTTP_RETRY, pool_connections=16, pool_maxsize=16))
_HTTP.mount("http://", HTTPAdapter(max_retries=_HTTP_RETRY, pool_connections=16, pool_maxsize=16))


def fetch_source(src: dict, timeout: int = 30) -> tuple[list[dict], dict]:
    info = {"name": src["name"], "url": src["url"], "ok": False, "count": 0, "error": ""}
    try:
        r = _HTTP.get(src["url"], timeout=timeout)
        r.raise_for_status()
        text = r.text
    except Exception as exc:
        info["error"] = f"{type(exc).__name__}: {exc}"[:240]
        return [], info
    try:
        rows: list[dict] = []
        fmt = ""
        try:
            data = yaml.safe_load(text)
        except Exception:
            data = None
        if not isinstance(data, dict) or not isinstance(data.get("proxies"), list):
            # Some public feeds wrap the list under a different key.
            if isinstance(data, dict):
                candidates = [v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict)]
                proxies = candidates[0] if len(candidates) == 1 else []
                fmt = "yaml"
            else:
                proxies = []
        else:
            proxies = data["proxies"]
            fmt = "yaml"
        for item in proxies:
            if isinstance(item, dict) and item.get("server"):
                rows.append({k: v for k, v in item.items() if k not in ("dialer-proxy", "interface-name")})
        if not rows:
            # 不是 Clash YAML 时，按分享链接订阅再试一次（原文或 base64 解码后的 vless:// / vmess:// 等）。
            rows = parse_share_links(text)
            fmt = "links" if rows else fmt
            decoded = decode_possible_base64(text)
            if decoded:
                if not rows and "proxies:" in decoded:
                    try:
                        d2 = yaml.safe_load(decoded)
                    except Exception:
                        d2 = None
                    if isinstance(d2, dict) and isinstance(d2.get("proxies"), list):
                        rows = [
                            {k: v for k, v in item.items() if k not in ("dialer-proxy", "interface-name")}
                            for item in d2["proxies"] if isinstance(item, dict) and item.get("server")
                        ]
                        fmt = "b64-yaml"
                if not rows:
                    rows = parse_share_links(decoded)
                    fmt = "links" if rows else fmt
        info["ok"] = True
        info["count"] = len(rows)
        if fmt:
            info["fmt"] = fmt
        return rows, info
    except Exception as exc:
        info["error"] = f"{type(exc).__name__}: {exc}"[:240]
        return [], info


def _html_source_urls(html_text: str) -> tuple[list[str], str]:
    """Return (hrefs, searchable text) from an HTML page."""
    soup = BeautifulSoup(html_text, "html.parser")
    hrefs = [html_lib.unescape(str(a.get("href") or "")).strip() for a in soup.find_all("a", href=True)]
    text = html_lib.unescape(soup.get_text(" "))
    return [h for h in hrefs if h], f"{text} {html_text}"


def _match_urls(pattern: str, haystack: str, base: str) -> list[str]:
    out: list[str] = []
    for m in re.finditer(pattern, haystack, flags=re.I):
        u = html_lib.unescape(m.group(0)).rstrip(".,);")
        if u.startswith("/"):
            u = urllib.parse.urljoin(base, u)
        if u.startswith(("http://", "https://")) and u not in out:
            out.append(u)
    return out


def _date_key(url: str) -> str:
    m = re.search(r"(20\d{2})[-/]?(\d{2})[-/]?(\d{2})", url)
    return "".join(m.groups()) if m else ""


def _article_date(url: str) -> str:
    """Normalize an article URL's YYYYMMDD date to YYYY-MM-DD (empty if absent)."""
    digits = _date_key(url)
    if len(digits) != 8:
        return ""
    try:
        return datetime.strptime(digits, "%Y%m%d").date().isoformat()
    except ValueError:
        return ""


def resolve_web_source(src: dict, timeout: int = 30) -> tuple[list[str], str, list[str]]:
    """Resolve a web/article source into direct subscription URLs.
    Returns (sub_urls, latest_article_urls, error).
    """
    kind = str(src.get("kind") or "direct").lower()
    url = str(src.get("url") or "")
    if kind == "direct":
        return [url], [], ""
    try:
        r = _HTTP.get(url, timeout=timeout)
        r.raise_for_status()
        hrefs, hay = _html_source_urls(r.text)
    except Exception as exc:
        return [], [], f"{type(exc).__name__}: {exc}"[:220]

    article_urls: list[str] = []
    sub_urls: list[str] = []
    if kind == "article":
        pat = str(src.get("article_pattern") or "")
        if not pat:
            return [], [], "missing article_pattern"
        for href in hrefs:
            if re.search(pat, href, flags=re.I):
                u = urllib.parse.urljoin(url, href)
                if u not in article_urls:
                    article_urls.append(u)
        # 优先日期最新的文章（同时保留最先出现的顺序作为次级排序）
        article_urls.sort(key=lambda u: (_date_key(u), u), reverse=True)
        article_urls = article_urls[: int(src.get("article_limit") or 1)]
        if not article_urls:
            return [], [], "no article link matched"
        art_date = _article_date(article_urls[0])
        max_age = int(src.get("max_age_days") or 3)
        if art_date:
            age_days = (now_cst().date() - datetime.strptime(art_date, "%Y-%m-%d").date()).days
            if age_days > max_age:
                return [], article_urls, f"stale article {art_date} ({age_days}d > {max_age}d)"
        sub_pat = str(src.get("sub_pattern") or "")
        if not sub_pat:
            return [], article_urls, "missing sub_pattern"
        for art in article_urls:
            try:
                ar = _HTTP.get(art, timeout=timeout)
                ar.raise_for_status()
                _h, art_hay = _html_source_urls(ar.text)
                for u in _match_urls(sub_pat, art_hay, art):
                    if u not in sub_urls:
                        sub_urls.append(u)
            except Exception as exc:
                err = f"{type(exc).__name__}: {exc}"[:120]
                if not sub_urls:
                    return [], article_urls, f"article fetch failed: {err}"
    rank_index = {u: i for i, u in enumerate(sub_urls)}

    def _sub_rank(u: str):
        ext = urllib.parse.urlparse(u).path.lower().rsplit(".", 1)[-1]
        return (0 if ext in ("yaml", "yml") else 1, rank_index.get(u, 9999))

    sub_urls.sort(key=_sub_rank)
    sub_urls = sub_urls[: int(src.get("sub_limit") or 5)]
    if not sub_urls:
        return [], article_urls, "no subscription url matched"
    return sub_urls, article_urls, ""


def collect_source(src: dict, timeout: int = 30) -> tuple[list[dict], dict]:
    """Fetch one source; web/article sources resolve to direct subscriptions first."""
    if not src.get("_web"):
        return fetch_source(src, timeout=timeout)
    name = src.get("name") or "web"
    url = str(src.get("url") or "")
    info = {"name": name, "url": url, "ok": False, "count": 0, "error": "", "via": "web"}
    if src.get("kind") == "article":
        subs, arts, err = resolve_web_source(src, timeout=timeout)
        if err or not subs:
            info["error"] = err or "no subscription url resolved"
            return [], info
        info["resolved"] = subs[:8]
        if arts:
            info["article"] = arts[0]
            info["article_date"] = _article_date(arts[0])
        all_rows: list[dict] = []
        ok_any = False
        errs: list[str] = []
        for i, sub in enumerate(subs):
            rows, sub_info = fetch_source({"name": f"{name}#{i + 1}", "url": sub}, timeout=timeout)
            if sub_info.get("ok"):
                ok_any = True
                all_rows.extend(rows)
            else:
                errs.append(sub_info.get("error") or "failed")
        info["ok"] = ok_any
        info["count"] = len(all_rows)
        if errs and not ok_any:
            info["error"] = errs[0][:220]
        return all_rows, info
    rows, info = fetch_source(src, timeout=timeout)
    info["via"] = "web"
    return rows, info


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
            if any(ch in server for ch in " []'\"{}"):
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
            # 少数源写的是别名/旧参数，Mihomo 会直接拒绝启动：能的就地改正，不能的提前剔除，省得探测阶段反复重启。
            if typ == "ss":
                cipher = str(clean.get("cipher") or "").strip().lower()
                cipher = SS_CIPHER_ALIASES.get(cipher, cipher)
                if cipher not in SS_CIPHERS:
                    continue
                need = SS2022_KEY_LEN.get(cipher)
                if need:
                    try:
                        key = base64.b64decode(str(clean.get("password") or "") + "===", validate=False)
                    except Exception:
                        key = b""
                    if len(key) != need:
                        continue
                clean["cipher"] = cipher
            elif typ == "vmess":
                # 分享链接解析偶尔给出 cipher: null / tls 这类非法值，Mihomo 会直接拒绝启动；统一改回 auto。
                cipher = str(clean.get("cipher") or "").strip().lower()
                if cipher not in ("auto", "aes-128-gcm", "chacha20-poly1305", "none", "zero"):
                    clean["cipher"] = "auto"
                # 部分源里的 vmess 节点没写 alterId，Mihomo 会报 `has unset fields: alterId` 拒绝启动。
                try:
                    clean["alterId"] = int(clean.get("alterId") if clean.get("alterId") is not None else 0)
                except (TypeError, ValueError):
                    clean["alterId"] = 0
            elif typ == "vless":
                if not str(clean.get("uuid") or "").strip():
                    continue
                # 新协议的后量子加密（mlkem768x25519plus…）Mihomo v1.19.35 不认识，遇到会拒绝整份配置；只保留普通 none。
                enc = str(clean.get("encryption") or "").strip().lower()
                if enc not in ("", "none"):
                    continue
                flow = str(clean.get("flow") or "").strip()
                if flow and flow != "xtls-rprx-vision":
                    continue
            elif typ == "wireguard":
                if not str(clean.get("private-key") or "").strip():
                    continue
            fp = clean.get("client-fingerprint")
            if fp is not None and str(fp).strip().lower() not in VALID_FINGERPRINTS:
                clean["client-fingerprint"] = "chrome"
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
                    ok_pbk = bool(pbk) and len(base64.urlsafe_b64decode(pbk + "=" * (-len(pbk) % 4))) == 32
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
            digest = hashlib.sha1(fingerprint.encode("utf-8")).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            merged.append(clean)
            if len(merged) >= limit:
                return merged
    return merged


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def probe_config(proxies: list[dict], ctrl_port: int, mixed_port: int) -> dict:
    names = [p["name"] for p in proxies]
    return {
        "mixed-port": mixed_port,
        "allow-lan": False,
        "bind-address": "127.0.0.1",
        "mode": "rule",
        "log-level": "warning",
        "ipv6": False,
        "unified-delay": True,
        "tcp-concurrent": True,
        "find-process-mode": "off",
        "external-controller": f"127.0.0.1:{ctrl_port}",
        "secret": "",
        "dns": {
            "enable": True,
            "ipv6": False,
            "enhanced-mode": "fake-ip",
            "fake-ip-range": "198.18.0.1/16",
            "default-nameserver": ["223.5.5.5", "119.29.29.29"],
            "nameserver": ["223.5.5.5", "119.29.29.29"],
            "proxy-server-nameserver": ["223.5.5.5", "119.29.29.29"],
            "fake-ip-filter": ["*.lan", "*.local"],
        },
        "proxies": proxies,
        "proxy-groups": [{"name": "PROBE", "type": "select", "proxies": names}],
        "rules": ["MATCH,DIRECT"],
    }


def wait_controller(ctrl_port: int, proc: subprocess.Popen, timeout: float = 25.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            r = requests.get(f"http://127.0.0.1:{ctrl_port}/version", timeout=1)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.35)
    return False


def probe_nodes(proxies: list[dict], mihomo_bin: str, timeout_ms: int = 4000, workers: int = 192) -> tuple[list[dict], str]:
    """Start a throwaway Mihomo, probe every proxy, and tolerate a few malformed entries.

    A single unparsable proxy would normally make Mihomo refuse to start. When that
    happens we drop the proxy named in the error log and retry, instead of losing
    the whole refresh.
    """
    active = list(proxies)
    tmpdir = Path(tempfile.mkdtemp(prefix="nodepulse-"))
    cfg_path = tmpdir / "probe.yaml"
    log_path = tmpdir / "mihomo.log"
    ctrl_port = free_port()
    mixed_port = free_port()
    proc: subprocess.Popen | None = None
    dropped = 0
    try:
        for _attempt in range(15):
            cfg_path.write_text(
                dump_yaml(probe_config(active, ctrl_port, mixed_port)),
                encoding="utf-8",
            )
            with open(log_path, "wb") as log:
                proc = subprocess.Popen(
                    [mihomo_bin, "-f", str(cfg_path), "-d", str(tmpdir)],
                    stdout=log, stderr=subprocess.STDOUT,
                )
            if wait_controller(ctrl_port, proc, timeout=35.0):
                break
            tail = log_path.read_text("utf-8", errors="ignore")[-2000:]
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except Exception:
                    proc.kill()
            proc = None
            # Mihomo 的报错形如 `proxy 29413: vmess: unsupported security type: null`，数字是 0 基下标；
            # 个别版本会写节点名，所以两种都认。
            bad = None
            m_idx = re.search(r"proxy (\d+):", tail)
            if m_idx:
                idx = int(m_idx.group(1))
                if 0 <= idx < len(active):
                    bad = active[idx]
            if bad is None:
                hit = [p for p in active if p.get("name") and p["name"] in tail]
                if hit:
                    # Drop the longest matching name first; names are usually descriptive.
                    bad = max(hit, key=lambda x: len(x["name"]))
            if bad is None or len(active) <= 1:
                return [], f"mihomo failed to start: {tail[-600:]}"
            active = [p for p in active if p is not bad]
            dropped += 1
        else:
            return [], "mihomo failed to start after dropping too many invalid proxies"

        if dropped:
            print(f"dropped {dropped} invalid proxies before probing")

        try:
            test_url = STRICT_LATENCY_URL

            def test_one(name: str) -> dict | None:
                q = urllib.parse.quote(name, safe="")
                u = (f"http://127.0.0.1:{ctrl_port}/proxies/{q}/delay"
                     f"?timeout={timeout_ms}&url={urllib.parse.quote(test_url, safe='')}")
                try:
                    r = requests.get(u, timeout=timeout_ms / 1000 + 2.5)
                    if r.status_code != 200:
                        return None
                    delay = r.json().get("delay")
                    if isinstance(delay, (int, float)) and delay > 0:
                        return {"name": name, "delay_ms": int(delay)}
                except Exception:
                    return None
                return None

            results: list[dict] = []
            total = len(active)
            done = 0
            last_report = time.time()
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(test_one, p["name"]) for p in active]
                for fut in concurrent.futures.as_completed(futs):
                    r = fut.result()
                    done += 1
                    if r:
                        results.append(r)
                    # 3 万级候选探测要跑好几分钟，定期报进度，方便在 Actions 日志里判断卡没卡。
                    if time.time() - last_report >= 20:
                        last_report = time.time()
                        print(f"probing {done}/{total} alive={len(results)}", flush=True)
            return results, ""
        finally:
            if proc is not None:
                try:
                    proc.terminate()
                    proc.wait(timeout=4)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def trace_exit(port: int, timeout: float = 10.0) -> dict | None:
    """Ask Cloudflare's trace endpoint through a node's local listener for its real exit IP."""
    sess = requests.Session()
    sess.trust_env = False
    proxy = {"http": f"http://127.0.0.1:{port}", "https": f"http://127.0.0.1:{port}"}
    for url in ("https://www.cloudflare.com/cdn-cgi/trace", "https://cloudflare.com/cdn-cgi/trace"):
        try:
            r = sess.get(url, proxies=proxy, timeout=timeout)
            if r.status_code != 200:
                continue
            data: dict[str, str] = {}
            for line in r.text.splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    data[k.strip()] = v.strip()
            ip = data.get("ip") or ""
            if ip:
                return {"ip": ip, "loc": (data.get("loc") or "").upper(), "colo": data.get("colo") or ""}
        except Exception:
            continue
    return None


def check_exit_countries(
    proxies: list[dict], mihomo_bin: str, batch_size: int = 60, timeout: float = 8.0
) -> dict[str, tuple[str, str, str]]:
    """Lightweight pass: only ask Cloudflare trace through each candidate's listener for its real exit country.

    Runs before the final pick so that region quota / floor work on the real exit country rather than the
    (often wrong) label a subscription gave a node. Returns {name: (zh, code, flag)} for nodes that answered.
    """
    out: dict[str, tuple[str, str, str]] = {}
    for start in range(0, len(proxies), batch_size):
        batch = proxies[start:start + batch_size]
        ctrl_port = free_port()
        ports = [free_port() for _ in batch]
        tmpdir = Path(tempfile.mkdtemp(prefix="nodepulse-x-"))
        cfg_path = tmpdir / "exit.yaml"
        cfg = probe_config(batch, ctrl_port, free_port())
        cfg["listeners"] = [
            {"name": f"npx{i}", "type": "mixed", "port": port, "listen": "127.0.0.1", "proxy": p["name"]}
            for i, (p, port) in enumerate(zip(batch, ports))
        ]
        cfg["rules"] = ["MATCH,DIRECT"]
        cfg_path.write_text(dump_yaml(cfg), encoding="utf-8")
        proc = subprocess.Popen(
            [mihomo_bin, "-f", str(cfg_path), "-d", str(tmpdir)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            if not wait_controller(ctrl_port, proc, timeout=30.0):
                print(f"exit check: mihomo failed to start for batch {start}", file=sys.stderr)
                continue

            def one(pair: tuple[dict, int]):
                p, port = pair
                tr = trace_exit(port, timeout=timeout)
                return p["name"], (tr or {}).get("loc", "")

            with concurrent.futures.ThreadPoolExecutor(max_workers=min(batch_size, len(batch))) as ex:
                for name, loc in ex.map(one, zip(batch, ports)):
                    hit = region_from_code(loc)
                    if hit:
                        out[name] = hit
        finally:
            try:
                proc.terminate()
                proc.wait(timeout=4)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
            shutil.rmtree(tmpdir, ignore_errors=True)
    return out


def lookup_exit_info(ips: list[str]) -> dict[str, dict]:
    """ip-api batch lookup for the nodes' real exit IPs (ISP / ASN / hosting / proxy / mobile flags)."""
    if not ips:
        return {}
    fields = "status,country,countryCode,isp,org,as,asname,proxy,hosting,mobile,query"
    out: dict[str, dict] = {}
    for ip, row in zip(ips, locate_ips(ips, fields)):
        if row.get("status") == "success":
            out[ip] = row
    return out


def fetch_fraud_scores(ips: list[str], workers: int = 5) -> dict[str, int]:
    """Scrape Scamalytics' public IP page for the fraud score (0-100, lower is cleaner). Best effort."""
    out: dict[str, int] = {}
    if not ips:
        return out
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
    }

    def one(ip: str) -> tuple[str, int | None]:
        try:
            r = requests.get(f"https://scamalytics.com/ip/{ip}", headers=headers, timeout=15)
            if r.status_code == 200:
                m = FRAUD_RE.search(r.text)
                if m:
                    return ip, int(m.group(1))
        except Exception:
            pass
        return ip, None

    failed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for ip, score in ex.map(one, ips):
            if score is None:
                failed += 1
            else:
                out[ip] = score
    if failed:
        print(f"scamalytics: {failed}/{len(ips)} lookups failed (fallback to heuristic)", file=sys.stderr)
    return out


# 国内估算延迟：入口在海外采集机，无法直接测中国大陆到节点的真实 RTT；
# 这里按「出口地区 → 国内常见 RTT 经验区间」+ 复测波动/成功率修正，页面明确标注为估算值。
CN_EST_GROUPS = [
    ({"CN"}, 35, 15, 80),
    ({"HK", "MO"}, 55, 35, 85),
    ({"TW"}, 75, 50, 110),
    ({"JP"}, 95, 65, 135),
    ({"KR"}, 105, 70, 150),
    ({"SG"}, 90, 60, 125),
    ({"VN", "TH", "MY", "PH", "ID", "KH", "LA", "MM"}, 115, 75, 170),
    ({"US"}, 190, 140, 260),
    ({"CA"}, 220, 165, 290),
    ({"AU", "NZ"}, 180, 135, 240),
    ({"AE", "TR", "IL", "SA", "QA", "KW", "BH", "OM", "JO", "LB", "GE", "AM", "AZ"}, 190, 140, 260),
    ({"IN", "PK", "BD", "LK", "NP"}, 155, 110, 210),
    ({"RU", "KZ", "UZ", "KG", "TJ", "TM", "MN"}, 170, 120, 230),
    ({"GB", "IE", "FR", "DE", "NL", "BE", "LU", "CH", "AT", "IT", "ES", "PT", "PL", "CZ", "SK",
      "HU", "RO", "BG", "GR", "HR", "SI", "RS", "BA", "MK", "AL", "ME", "EE", "LV", "LT", "FI",
      "SE", "NO", "DK", "IS", "MD", "BY", "UA", "CY", "MT"}, 250, 190, 330),
    ({"MX", "GT", "CR", "PA", "DO", "CU", "PR", "JM", "TT"}, 255, 200, 330),
    ({"BR", "AR", "CL", "CO", "PE", "EC", "VE", "UY", "PY", "BO"}, 340, 270, 430),
    ({"ZA", "EG", "NG", "KE", "MA", "TN", "DZ", "GH", "ET", "TZ", "UG", "CM", "CI", "SN", "AO",
      "MZ", "ZW", "ZM", "BW", "NA"}, 360, 290, 460),
]
# 让估算可复现：同样的出口地区 + 同样的复测统计，永远得到同一个估算值。
def estimate_cn_latency(
    region_code: str,
    delay_ms: int | None = None,
    jitter: int | None = None,
    delay_ok: int | None = None,
    delay_tries: int | None = None,
) -> tuple[int, list[int]]:
    code = (region_code or "").upper()
    base, lo, hi = 200, 150, 300
    for codes, b, low, high in CN_EST_GROUPS:
        if code in codes:
            base, lo, hi = b, low, high
            break
    penalty = 0
    if jitter is not None:
        penalty += min(70, max(0, int(round(int(jitter) * 1.2))))
    if delay_ok and delay_tries and int(delay_ok) < int(delay_tries):
        penalty += 35  # 复测中有失败：稳定性差，国内晚高峰波动通常更大
    if delay_ms is not None and int(delay_ms) > 300:
        penalty += min(100, int(round((int(delay_ms) - 300) * 0.35)))
    return int(base + penalty), [int(lo + penalty), int(hi + penalty)]


def purity_grade(score: int | None) -> str:
    if score is None:
        return ""
    if score >= 80:
        return "A"
    if score >= 60:
        return "B"
    if score >= 40:
        return "C"
    return "D"


def ip_kind(info: dict) -> str:
    if not info:
        return "未知"
    if info.get("hosting"):
        return "机房"
    if info.get("mobile"):
        return "移动"
    if info.get("proxy"):
        return "代理"
    return "住宅"


def summarize_quality(alive_meta: list[dict]) -> dict:
    graded = [int(n["purity"]) for n in alive_meta if isinstance(n.get("purity"), (int, float))]
    grades = {"A": 0, "B": 0, "C": 0, "D": 0}
    for n in alive_meta:
        g = n.get("grade") or ""
        if g in grades:
            grades[g] += 1
    services = [
        {"id": s["id"], "name": s["name"], "ok": sum(1 for n in alive_meta if s["id"] in (n.get("svc") or []))}
        for s in SERVICES
    ]
    return {
        "checked": sum(1 for n in alive_meta if n.get("exit_ip")),
        "graded": len(graded),
        "avg_purity": int(round(sum(graded) / len(graded))) if graded else None,
        "grades": grades,
        "mismatch": sum(1 for n in alive_meta if n.get("mismatch")),
        "services": services,
    }


def finalize_quality(alive_meta: list[dict]) -> dict:
    """Build the snapshot quality summary from the final alive set."""
    q = summarize_quality(alive_meta)
    q["latency_samples"] = STRICT_LATENCY_SAMPLES
    q["latency_retested"] = sum(1 for m in alive_meta if m.get("strict_latency"))
    ests = [m["delay_est_cn_ms"] for m in alive_meta if isinstance(m.get("delay_est_cn_ms"), int)]
    q["avg_est_cn_ms"] = int(round(sum(ests) / len(ests))) if ests else None
    return q


def collect_quality(
    alive_proxies: list[dict],
    alive_meta: list[dict],
    mihomo_bin: str,
    timeout_ms: int = 4000,
    workers: int = 64,
) -> dict:
    """节点体检：真实出口 IP、归属与纯净度（Scamalytics 欺诈分）、服务连通，写进 alive_meta。

    没拿到 trace 的节点会换一批新的本地监听口补测一次（trace 超时放宽到 15 秒）。
    """
    traces: dict[str, dict] = {}
    svc_ok: dict[str, set[str]] = {}
    latency_samples: dict[str, list[int]] = {}

    def run_pass(pool: list[dict], trace_timeout: float = 10.0) -> None:
        for start in range(0, len(pool), QUALITY_BATCH):
            batch = pool[start:start + QUALITY_BATCH]
            ctrl_port = free_port()
            ports = [free_port() for _ in batch]
            tmpdir = Path(tempfile.mkdtemp(prefix="nodepulse-q-"))
            cfg_path = tmpdir / "quality.yaml"
            cfg = probe_config(batch, ctrl_port, free_port())
            # 每个节点一个本地 mixed 监听口，固定走该节点，用来取真实出口信息
            cfg["listeners"] = [
                {"name": f"npq{i}", "type": "mixed", "port": port, "listen": "127.0.0.1", "proxy": p["name"]}
                for i, (p, port) in enumerate(zip(batch, ports))
            ]
            cfg["rules"] = ["MATCH,DIRECT"]
            cfg_path.write_text(dump_yaml(cfg), encoding="utf-8")
            proc = subprocess.Popen(
                [mihomo_bin, "-f", str(cfg_path), "-d", str(tmpdir)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            try:
                if not wait_controller(ctrl_port, proc, timeout=30.0):
                    print(f"quality: mihomo failed to start for batch {start}", file=sys.stderr)
                    continue

                def check_one(p: dict, port: int) -> tuple[str, dict | None, set[str], list[int]]:
                    name = p["name"]
                    tr = trace_exit(port, timeout=trace_timeout)
                    ok: set[str] = set()
                    q = urllib.parse.quote(name, safe="")
                    delay_url = f"http://127.0.0.1:{ctrl_port}/proxies/{q}/delay"
                    # 严格延迟：同一个节点连续测 3 次，不依赖首次探测的单次结果。
                    samples: list[int] = []
                    for _ in range(STRICT_LATENCY_SAMPLES):
                        try:
                            r = requests.get(
                                delay_url,
                                params={"timeout": timeout_ms, "url": STRICT_LATENCY_URL},
                                timeout=timeout_ms / 1000 + 3.0,
                            )
                            if r.status_code == 200:
                                d = r.json().get("delay")
                                if isinstance(d, (int, float)) and d > 0:
                                    samples.append(int(round(d)))
                        except Exception:
                            pass
                    for svc in SERVICES:
                        try:
                            r = requests.get(
                                delay_url,
                                params={"timeout": timeout_ms, "url": svc["url"]},
                                timeout=timeout_ms / 1000 + 3.0,
                            )
                            if r.status_code == 200 and (r.json().get("delay") or 0) > 0:
                                ok.add(svc["id"])
                        except Exception:
                            pass
                    return name, tr, ok, samples

                with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(batch))) as ex:
                    futs = [ex.submit(check_one, p, port) for p, port in zip(batch, ports)]
                    for fut in concurrent.futures.as_completed(futs):
                        try:
                            name, tr, ok, samples = fut.result()
                        except Exception:
                            continue
                        svc_ok[name] = ok
                        latency_samples[name] = samples
                        if tr:
                            traces[name] = tr
            finally:
                try:
                    proc.terminate()
                    proc.wait(timeout=4)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                shutil.rmtree(tmpdir, ignore_errors=True)

    run_pass(alive_proxies)
    missed = [p for p in alive_proxies if p["name"] not in traces]
    if missed:
        print(f"quality retry: {len(missed)} nodes did not answer trace, retrying once")
        run_pass(missed, trace_timeout=15.0)

    exit_ips = sorted({tr["ip"] for tr in traces.values() if tr.get("ip")})
    infos = lookup_exit_info(exit_ips)
    frauds = fetch_fraud_scores(exit_ips)

    for m in alive_meta:
        name = m["name"]
        tr = traces.get(name) or {}
        ip = tr.get("ip") or ""
        info = infos.get(ip) or {}
        hosting = bool(info.get("hosting"))
        proxy_flag = bool(info.get("proxy"))
        mobile = bool(info.get("mobile"))
        fraud = frauds.get(ip)
        purity: int | None = None
        if fraud is not None:
            purity = max(0, min(100, 100 - int(fraud)))
        elif info:
            # 拿不到欺诈分时，退回到机房/代理标记的粗估
            purity = max(0, 100 - (35 if hosting else 0) - (25 if proxy_flag else 0))
        exit_code = (tr.get("loc") or info.get("countryCode") or "").upper()
        m["exit_ip"] = ip
        m["exit_country"] = exit_code
        m["exit_country_zh"] = country_name_zh(exit_code, str(info.get("country") or "")) if exit_code else ""
        m["exit_isp"] = info.get("isp") or ""
        m["exit_asn"] = info.get("as") or ""
        m["exit_asname"] = info.get("asname") or ""
        m["ip_kind"] = ip_kind(info)
        m["ip_hosting"] = hosting
        m["ip_proxy"] = proxy_flag
        m["ip_mobile"] = mobile
        m["fraud"] = fraud
        m["purity"] = purity
        m["grade"] = purity_grade(purity)
        m["svc"] = [sid for sid in SERVICE_IDS if sid in svc_ok.get(name, set())]
        # 地区以实测出口为准：若这轮出口和当前地区不一致，把地区改成出口国家；节点名里的地区留在 claimed_* 里做「地区不一致」判断。
        if exit_code and exit_code != m.get("region_code"):
            real = region_from_code(exit_code)
            if real:
                m["region"], m["region_code"], m["flag"] = real
        claimed_code = m.get("claimed_region_code") or ""
        m["mismatch"] = bool(exit_code and claimed_code not in ("", "XX") and exit_code != claimed_code)
        samples = latency_samples.get(name) or []
        m["delay_samples"] = list(samples)
        m["delay_ok"] = len(samples)
        m["delay_tries"] = STRICT_LATENCY_SAMPLES
        if samples:
            srt = sorted(samples)
            m["delay_min"] = srt[0]
            m["delay_max"] = srt[-1]
            m["delay_jitter"] = srt[-1] - srt[0]
            if len(srt) >= STRICT_LATENCY_MIN_OK:
                mid = len(srt) // 2
                median = srt[mid] if len(srt) % 2 else int(round((srt[mid - 1] + srt[mid]) / 2))
                m["delay_ms"] = median
                m["strict_latency"] = True
            else:
                m["delay_ms"] = srt[0]
                m["strict_latency"] = False
        else:
            m["delay_min"] = None
            m["delay_max"] = None
            m["delay_jitter"] = None
            m["strict_latency"] = False
        est, est_range = estimate_cn_latency(
            m.get("region_code") or "", m.get("delay_ms"), m.get("delay_jitter"),
            m.get("delay_ok"), m.get("delay_tries"),
        )
        m["delay_est_cn_ms"] = est
        m["delay_est_cn_range"] = est_range
        m["delay_est_method"] = "region_heuristic_v1"
    return finalize_quality(alive_meta)


def build_named_nodes(
    proxies: list[dict],
    probes: list[dict],
    max_alive: int = 200,
    geo: dict[str, tuple[str, str, str]] | None = None,
    prev_streak: dict[str, int] | None = None,
    exit_map: dict[str, tuple[str, str, str]] | None = None,
) -> tuple[list[dict], list[dict]]:
    """Pick the alive nodes, keeping a soft per-region quota and a small floor so one country can't hog the list
    and small regions aren't squeezed out when the candidate pool grows.

    exit_map 是「出口实测地区」：传了就只在这批实测过出口的节点里挑、地区按真实出口算（节点名里的地区只记作
    claimed_region，供「地区不一致」判断）；不传则按节点名推断地区。"""
    probe_map = {x["name"]: x["delay_ms"] for x in probes}
    alive = sorted(
        [(p, probe_map[p["name"]]) for p in proxies if p["name"] in probe_map],
        key=lambda x: x[1],
    )
    if exit_map:
        alive = [(p, d) for p, d in alive if p["name"] in exit_map]
    quota = max(8, max_alive // 10)
    floor = max(2, max_alive // 100)
    rows: list[tuple[dict, int, str, str, str, str, str]] = []
    for p, delay in alive:
        name = str(p.get("name") or "")
        c_zh, c_code, c_flag = detect_region(name)
        if exit_map and name in exit_map:
            zh, code, flag = exit_map[name]
        else:
            zh, code, flag = c_zh, c_code, c_flag
            if code == "XX" and geo:
                hit = geo.get(str(p.get("server") or ""))
                if hit:
                    zh, code, flag = hit
        rows.append((p, delay, zh, code, flag, c_zh, c_code))
    picked_idx: set[int] = set()
    region_counts: dict[str, int] = {}
    seen_endpoints: set[tuple[str, int]] = set()

    def endpoint_of(p: dict) -> tuple[str, int]:
        return str(p.get("server") or "").lower(), int(p.get("port") or 0)

    # 1) 保底：每个地区先留 floor 个名额（取该地区延迟最低的；「其他/未知」不占保底；同一 server:port 只留最快的）
    for i, (p, _delay, zh, code, _flag, _czh, _ccode) in enumerate(rows):
        if len(picked_idx) >= max_alive:
            break
        if code == "XX":
            continue
        ep = endpoint_of(p)
        if ep in seen_endpoints:
            continue
        if region_counts.get(zh, 0) < floor:
            picked_idx.add(i)
            seen_endpoints.add(ep)
            region_counts[zh] = region_counts.get(zh, 0) + 1
    # 2) 剩余名额按延迟全局排序，受每地区 quota 上限约束（「其他/未知」同样跳过，除非名额有富余到第 3 步）
    for i, (p, _delay, zh, code, _flag, _czh, _ccode) in enumerate(rows):
        if len(picked_idx) >= max_alive:
            break
        if i in picked_idx or code == "XX":
            continue
        ep = endpoint_of(p)
        if ep in seen_endpoints:
            continue
        if region_counts.get(zh, 0) < quota:
            picked_idx.add(i)
            seen_endpoints.add(ep)
            region_counts[zh] = region_counts.get(zh, 0) + 1
    # 3) 仍然不足时按延迟补齐（忽略地区上限与「其他」限制，但仍不让同一 server:port 重复占位）
    if len(picked_idx) < max_alive:
        for i, (p, _delay, zh, _code, _flag, _czh, _ccode) in enumerate(rows):
            if len(picked_idx) >= max_alive:
                break
            if i in picked_idx:
                continue
            ep = endpoint_of(p)
            if ep in seen_endpoints:
                continue
            picked_idx.add(i)
            seen_endpoints.add(ep)
            region_counts[zh] = region_counts.get(zh, 0) + 1
    picked = [rows[i] for i in sorted(picked_idx)]
    picked.sort(key=lambda x: x[1])

    prev_streak = prev_streak or {}
    code_counts: dict[str, int] = {}
    out_meta: list[dict] = []
    out_proxies: list[dict] = []
    for p, delay, zh, code, flag, c_zh, c_code in picked:
        idx = code_counts.get(code, 0) + 1
        code_counts[code] = idx
        clean_name = f"{code}-{idx:02d}"
        q = dict(p)
        q["name"] = clean_name
        out_proxies.append(q)
        key = f"{p.get('type', '')}|{p.get('server', '')}|{p.get('port', 0)}"
        out_meta.append({
            "name": clean_name,
            "region": zh,
            "region_code": code,
            "flag": flag,
            "claimed_region": c_zh,
            "claimed_region_code": c_code,
            "type": p.get("type", ""),
            "server": p.get("server", ""),
            "port": p.get("port", 0),
            "delay_ms": int(delay),
            "streak": int(prev_streak.get(key, 0)) + 1,
        })
    return out_proxies, out_meta


def streak_key(node: dict) -> str:
    return f"{node.get('type', '')}|{node.get('server', '')}|{node.get('port', 0)}"


def attach_node_history(alive_meta: list[dict], old_snapshot: dict) -> None:
    """Attach 48-round per-node uptime + latency history (last 24h, newest last).

    `hist` is a 48-char "0/1" string; `lat` is a 48-int list aligned with it
    (0 = 无有效延迟采样 / 当轮未存活). Existing node: append current round;
    when previous snapshot predates `hist`, reconstruct uptime tail from `streak`
    (latency history cannot be reconstructed, so those earlier slots stay 0).
    New node: zeros + current round.
    """
    prev_by_key = {
        streak_key(n): n
        for n in (old_snapshot.get("nodes") or [])
        if isinstance(n, dict) and n.get("server")
    }
    for m in alive_meta:
        prev = prev_by_key.get(streak_key(m))
        prev_hist = ""
        prev_lat: list[int] = []
        if prev:
            raw = prev.get("hist")
            if isinstance(raw, str) and raw and set(raw) <= {"0", "1"}:
                prev_hist = raw[-NODE_HISTORY_LEN:]
            else:
                prev_streak = max(0, min(NODE_HISTORY_LEN, int(prev.get("streak") or 1)))
                prev_hist = "0" * (NODE_HISTORY_LEN - prev_streak) + "1" * prev_streak
            raw_lat = prev.get("lat")
            if isinstance(raw_lat, list):
                prev_lat = [
                    max(0, int(v)) if isinstance(v, (int, float)) and v > 0 else 0
                    for v in raw_lat[-NODE_HISTORY_LEN:]
                ]
        prev_hist = prev_hist.rjust(NODE_HISTORY_LEN, "0")
        prev_lat = ([0] * (NODE_HISTORY_LEN - len(prev_lat)) + prev_lat)[-NODE_HISTORY_LEN:]
        # Keep latency only where the aligned uptime bit is 1; missing old data stays 0.
        prev_lat = [prev_lat[i] if prev_hist[i] == "1" else 0 for i in range(NODE_HISTORY_LEN)]
        hist = (prev_hist + "1")[-NODE_HISTORY_LEN:]
        cur_delay = int(m.get("delay_ms") or 0)
        lat = (prev_lat + [cur_delay if cur_delay > 0 else 0])[-NODE_HISTORY_LEN:]
        m["hist"] = hist
        m["lat"] = lat


def write_subscription(alive_proxies: list[dict], alive_meta: list[dict], dest: Path, generated_at: str, title: str = "NodePulse 自动收集订阅") -> None:
    names = [p["name"] for p in alive_proxies]
    meta_by_name = {m["name"]: m for m in alive_meta}
    by_region: dict[str, dict] = {}
    for p in alive_proxies:
        m = meta_by_name[p["name"]]
        slot = by_region.setdefault(m["region_code"], {"zh": m["region"], "flag": m["flag"], "names": []})
        slot["names"].append(p["name"])

    def region_sort_key(code: str):
        if code in REGION_ORDER:
            return (0, REGION_ORDER.index(code), 0, code)
        return (1, 0, -len(by_region[code]["names"]), code)

    region_codes = sorted(by_region, key=region_sort_key)
    region_groups = [f"{by_region[c]['flag']} {by_region[c]['zh']}" for c in region_codes]
    probe_url = STRICT_LATENCY_URL

    groups: list[dict] = [
        {"name": "PROXY", "type": "select", "proxies": ["AUTO", *region_groups, "DIRECT"]},
        {
            "name": "AUTO",
            "type": "url-test",
            "url": probe_url,
            "interval": 300,
            "timeout": 5000,
            "tolerance": 80,
            "proxies": names,
        },
    ]
    for code in region_codes:
        info = by_region[code]
        groups.append({
            "name": f"{info['flag']} {info['zh']}",
            "type": "url-test",
            "url": probe_url,
            "interval": 300,
            "timeout": 5000,
            "tolerance": 80,
            "proxies": info["names"],
        })
    cfg = {
        "mixed-port": 7890,
        "allow-lan": False,
        "bind-address": "127.0.0.1",
        "mode": "rule",
        "log-level": "warning",
        "ipv6": False,
        "unified-delay": True,
        "tcp-concurrent": True,
        "proxies": alive_proxies,
        "proxy-groups": groups,
        "rules": [
            "DOMAIN-SUFFIX,cn,DIRECT",
            "GEOIP,CN,DIRECT",
            "MATCH,PROXY",
        ],
    }
    header = (
        f"# {title}\n"
        f"# 生成时间: {generated_at}\n"
        f"# 节点: {len(names)} 个，覆盖 {len(region_codes)} 个地区\n"
        "# 策略组: PROXY(手动) / AUTO(自动测速) / 各地区分组\n"
        "# 来源: 公开订阅源（GitHub + 非 GitHub 网站/每日文章）；公共节点不要登录敏感账号、不要输入密码/验证码/绑卡。\n"
    )
    dest.write_text(header + dump_yaml(cfg), encoding="utf-8")


SINGBOX_TYPES = {"vless", "vmess", "trojan", "ss", "hysteria2", "tuic", "http", "socks5", "anytls"}


def _sb_tls(p: dict, force_tls: bool = False) -> dict | None:
    reality = p.get("reality-opts") if isinstance(p.get("reality-opts"), dict) else None
    if not (force_tls or reality or p.get("tls")):
        return None
    tls: dict = {
        "enabled": True,
        "server_name": _sni(p),
        "insecure": bool(p.get("skip-cert-verify")),
    }
    alpn = p.get("alpn")
    if isinstance(alpn, list) and alpn:
        tls["alpn"] = [str(x) for x in alpn]
    fp = _fp(p)
    if fp:
        tls["utls"] = {"enabled": True, "fingerprint": fp}
    if reality:
        tls["reality"] = {
            "enabled": True,
            "public_key": str(reality.get("public-key") or ""),
            "short_id": str(reality.get("short-id") or ""),
        }
    return tls


def _sb_transport(p: dict) -> dict | None:
    net = str(p.get("network") or "tcp").lower()
    if net == "ws":
        opts = p.get("ws-opts") if isinstance(p.get("ws-opts"), dict) else {}
        tr: dict = {"type": "ws", "path": str(opts.get("path") or "/")}
        headers = opts.get("headers") if isinstance(opts.get("headers"), dict) else {}
        host = str(headers.get("Host") or headers.get("host") or "")
        if host:
            tr["headers"] = {"Host": host}
        return tr
    if net == "grpc":
        opts = p.get("grpc-opts") if isinstance(p.get("grpc-opts"), dict) else {}
        return {"type": "grpc", "service_name": str(opts.get("grpc-service-name") or "")}
    if net in ("http", "h2"):
        opts = {}
        if net == "h2" and isinstance(p.get("h2-opts"), dict):
            opts = p["h2-opts"]
        elif isinstance(p.get("http-opts"), dict):
            opts = p["http-opts"]
        path = opts.get("path")
        if isinstance(path, list):
            path = path[0] if path else "/"
        tr = {"type": "http", "path": str(path or "/")}
        host = opts.get("host")
        if isinstance(host, list):
            host = host[0] if host else ""
        if host:
            tr["host"] = [str(host)]
        return tr
    return None


def singbox_outbound(p: dict) -> dict | None:
    """Convert a sanitized Mihomo proxy dict into a sing-box outbound (None if unsupported)."""
    typ = str(p.get("type") or "").lower()
    if typ not in SINGBOX_TYPES:
        return None
    tag = str(p.get("name") or "")
    server = str(p.get("server") or "")
    try:
        port = int(p.get("port") or 0)
    except (TypeError, ValueError):
        return None
    if not tag or not server or not port:
        return None
    sb_type = "socks" if typ == "socks5" else ("shadowsocks" if typ == "ss" else typ)
    out: dict = {"type": sb_type, "tag": tag, "server": server, "server_port": port}
    tls = _sb_tls(p, typ in ("trojan", "hysteria2", "tuic", "anytls"))
    transport = _sb_transport(p)
    if typ == "vless":
        out["uuid"] = str(p.get("uuid") or "")
        if not out["uuid"]:
            return None
        if p.get("flow"):
            out["flow"] = str(p["flow"])
        if tls:
            out["tls"] = tls
        if transport:
            out["transport"] = transport
    elif typ == "vmess":
        out["uuid"] = str(p.get("uuid") or "")
        if not out["uuid"]:
            return None
        out["security"] = str(p.get("cipher") or "auto")
        try:
            out["alter_id"] = int(p.get("alterId") or 0)
        except (TypeError, ValueError):
            out["alter_id"] = 0
        if tls:
            out["tls"] = tls
        if transport:
            out["transport"] = transport
    elif typ == "trojan":
        out["password"] = str(p.get("password") or "")
        if not out["password"]:
            return None
        if tls:
            out["tls"] = tls
        if transport:
            out["transport"] = transport
    elif typ == "ss":
        out["method"] = str(p.get("cipher") or "")
        out["password"] = str(p.get("password") or "")
        if not out["method"] or not out["password"]:
            return None
        plugin = str(p.get("plugin") or "")
        if plugin:
            po = p.get("plugin-opts") if isinstance(p.get("plugin-opts"), dict) else {}
            if plugin == "obfs":
                out["plugin"] = "obfs-local"
                out["plugin_opts"] = "obfs=" + str(po.get("mode") or "http") + (
                    ";obfs-host=" + str(po["host"]) if po.get("host") else ""
                )
            elif plugin == "v2ray-plugin":
                out["plugin"] = "v2ray-plugin"
                parts = []
                if po.get("mode"):
                    parts.append("mode=" + str(po["mode"]))
                if po.get("tls"):
                    parts.append("tls")
                if po.get("host"):
                    parts.append("host=" + str(po["host"]))
                if po.get("path"):
                    parts.append("path=" + str(po["path"]))
                out["plugin_opts"] = ";".join(parts)
            else:
                parts = [
                    f"{k}={v}" for k, v in po.items()
                    if v is not None and v != ""
                ]
                out["plugin"] = plugin
                if parts:
                    out["plugin_opts"] = ";".join(parts)
    elif typ == "hysteria2":
        out["password"] = str(p.get("password") or p.get("auth-str") or "")
        if not out["password"]:
            return None
        if p.get("obfs"):
            out["obfs"] = {"type": str(p["obfs"]), "password": str(p.get("obfs-password") or "")}
        if tls:
            out["tls"] = tls
    elif typ == "tuic":
        out["uuid"] = str(p.get("uuid") or "")
        out["password"] = str(p.get("password") or "")
        if not out["uuid"] or not out["password"]:
            return None
        if p.get("congestion-controller"):
            out["congestion_control"] = str(p["congestion-controller"])
        if p.get("udp-relay-mode"):
            out["udp_relay_mode"] = str(p["udp-relay-mode"])
        if tls:
            out["tls"] = tls
    elif typ == "http":
        if p.get("username"):
            out["username"] = str(p["username"])
        if p.get("password"):
            out["password"] = str(p["password"])
        if tls:
            out["tls"] = tls
    elif typ == "socks5":
        out["version"] = "5"
        if p.get("username"):
            out["username"] = str(p["username"])
        if p.get("password"):
            out["password"] = str(p["password"])
        if tls:
            out["tls"] = tls
    elif typ == "anytls":
        out["password"] = str(p.get("password") or "")
        if not out["password"]:
            return None
        if tls:
            out["tls"] = tls
    return out


def write_singbox_config(alive_proxies: list[dict], alive_meta: list[dict], dest: Path) -> tuple[int, int, int]:
    """Write a fixed sing-box JSON config for the current alive list; returns (nodes, skipped, regions)."""
    meta_by_name = {m["name"]: m for m in alive_meta}
    chosen: list[tuple[dict, dict]] = []
    for p in alive_proxies:
        out = singbox_outbound(p)
        if out:
            m = meta_by_name.get(p.get("name"), {})
            chosen.append((out, m))
    if not chosen:
        cfg = {
            "log": {"level": "warn"},
            "inbounds": [{"type": "mixed", "tag": "mixed-in", "listen": "127.0.0.1", "listen_port": 2080}],
            "outbounds": [
                {"type": "selector", "tag": "PROXY", "outbounds": ["DIRECT"], "default": "DIRECT"},
                {"type": "direct", "tag": "DIRECT"},
            ],
            "route": {"final": "PROXY", "auto_detect_interface": True},
        }
        dest.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0, len(alive_proxies), 0
    by_region: dict[str, dict] = {}
    for out, m in chosen:
        code = str(m.get("region_code") or "XX")
        slot = by_region.setdefault(code, {
            "zh": str(m.get("region") or "其他"),
            "flag": str(m.get("flag") or "🌐"),
            "names": [],
        })
        slot["names"].append(out["tag"])
    codes = sorted(
        by_region,
        key=lambda c: (0, REGION_ORDER.index(c), 0, c) if c in REGION_ORDER
        else (1, 0, -len(by_region[c]["names"]), c),
    )
    region_groups = [f"{by_region[c]['flag']} {by_region[c]['zh']}" for c in codes]
    names = [out["tag"] for out, _m in chosen]
    outbounds: list[dict] = [
        {"type": "selector", "tag": "PROXY", "outbounds": ["AUTO", *region_groups, "DIRECT"], "default": "AUTO"},
        {
            "type": "urltest", "tag": "AUTO", "outbounds": names,
            "url": STRICT_LATENCY_URL, "interval": "3m", "tolerance": 80,
        },
    ]
    for c in codes:
        outbounds.append({
            "type": "urltest", "tag": f"{by_region[c]['flag']} {by_region[c]['zh']}",
            "outbounds": by_region[c]["names"], "url": STRICT_LATENCY_URL, "interval": "3m", "tolerance": 80,
        })
    outbounds.extend(out for out, _m in chosen)
    outbounds.append({"type": "direct", "tag": "DIRECT"})
    cfg = {
        "log": {"level": "warn"},
        "inbounds": [{"type": "mixed", "tag": "mixed-in", "listen": "127.0.0.1", "listen_port": 2080}],
        "outbounds": outbounds,
        "route": {
            "rules": [{"domain_suffix": ["cn"], "outbound": "DIRECT"}],
            "final": "PROXY",
            "auto_detect_interface": True,
        },
    }
    dest.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(chosen), len(alive_proxies) - len(chosen), len(codes)


def _q(**kw) -> str:
    """Query string helper that drops empty values and URL-encodes."""
    return urllib.parse.urlencode({k: v for k, v in kw.items() if v not in (None, "")})


def _host_header(p: dict) -> str:
    net = str(p.get("network") or "tcp").lower()
    if net == "ws":
        opts = p.get("ws-opts") if isinstance(p.get("ws-opts"), dict) else {}
        headers = opts.get("headers") if isinstance(opts.get("headers"), dict) else {}
        return str(headers.get("Host") or headers.get("host") or "")
    if net in ("http", "h2"):
        opts = p.get("h2-opts") if net == "h2" and isinstance(p.get("h2-opts"), dict) else {}
        if not opts and isinstance(p.get("http-opts"), dict):
            opts = p["http-opts"]
        host = opts.get("host")
        if isinstance(host, list):
            return str(host[0] if host else "")
        return str(host or "")
    return ""


def _path_of(p: dict) -> tuple[str, str]:
    """Return (network, path/serviceName) for ws/grpc/h2 proxies."""
    net = str(p.get("network") or "tcp").lower()
    if net == "ws":
        opts = p.get("ws-opts") if isinstance(p.get("ws-opts"), dict) else {}
        return "ws", str(opts.get("path") or "/")
    if net == "grpc":
        opts = p.get("grpc-opts") if isinstance(p.get("grpc-opts"), dict) else {}
        return "grpc", str(opts.get("grpc-service-name") or "")
    if net in ("http", "h2"):
        opts = p.get("h2-opts") if net == "h2" and isinstance(p.get("h2-opts"), dict) else {}
        if not opts and isinstance(p.get("http-opts"), dict):
            opts = p["http-opts"]
        path = opts.get("path")
        if isinstance(path, list):
            path = path[0] if path else "/"
        return "h2", str(path or "/")
    return "tcp", ""


def _sni(p: dict) -> str:
    return str(p.get("servername") or p.get("sni") or p.get("server") or "")


def _fp(p: dict) -> str:
    return str(p.get("client-fingerprint") or "")


def _security(p: dict) -> str:
    if isinstance(p.get("reality-opts"), dict):
        return "reality"
    return "tls" if p.get("tls") else "none"


def ss_plugin_uri(p: dict) -> str:
    """Encode Mihomo ss plugin/plugin-opts as a SIP003 `plugin` query value (obfs-local / v2ray-plugin)."""
    plugin = str(p.get("plugin") or "").strip()
    if not plugin:
        return ""
    opts = p.get("plugin-opts") if isinstance(p.get("plugin-opts"), dict) else {}
    parts: list[str] = []
    if plugin == "obfs":
        parts.append("obfs-local")
        mode = opts.get("mode") or "http"
        parts.append(f"obfs={mode}")
        if opts.get("host"):
            parts.append(f"obfs-host={opts['host']}")
    elif plugin == "v2ray-plugin":
        parts.append("v2ray-plugin")
        if opts.get("mode"):
            parts.append(f"mode={opts['mode']}")
        if opts.get("tls"):
            parts.append("tls")
        for key in ("host", "path"):
            if opts.get(key):
                parts.append(f"{key}={opts[key]}")
        if opts.get("mux"):
            parts.append("mux=1")
    else:
        parts.append(plugin)
        for k, v in opts.items():
            if v in (None, ""):
                continue
            if isinstance(v, bool):
                if v:
                    parts.append(str(k))
            else:
                parts.append(f"{k}={v}")
    return ";".join(parts)


def proxy_to_share_link(p: dict) -> str | None:
    """Convert a sanitized Mihomo proxy dict into a standard share link (for v2ray.txt).

    Supports the protocols that common clients (v2rayN, Shadowrocket, NekoBox, v2rayNG) can import:
    vless / vmess / trojan / ss / hysteria2 / tuic. Unknown types are skipped by the caller.
    """
    typ = str(p.get("type") or "").lower()
    name = str(p.get("name") or "")
    server = str(p.get("server") or "")
    try:
        port = int(p.get("port") or 0)
    except (TypeError, ValueError):
        return None
    if not server or not port:
        return None
    sec = _security(p)
    net, path = _path_of(p)
    host = _host_header(p)
    sni = _sni(p)
    fp = _fp(p)
    frag = urllib.parse.quote(name, safe="")

    if typ == "vless":
        uuid = str(p.get("uuid") or "")
        if not uuid:
            return None
        q = {
            "encryption": str(p.get("encryption") or "none"),
            "security": sec,
            "type": net,
            "sni": sni if sec != "none" else "",
            "flow": str(p.get("flow") or ""),
            "fp": fp if sec != "none" else "",
            "host": host,
            "path": path if net != "tcp" else "",
            "serviceName": path if net == "grpc" else "",
        }
        alpn = p.get("alpn")
        if isinstance(alpn, list) and alpn:
            q["alpn"] = ",".join(str(x) for x in alpn)
        if p.get("skip-cert-verify"):
            q["allowInsecure"] = "1"
        ro = p.get("reality-opts") if isinstance(p.get("reality-opts"), dict) else {}
        if sec == "reality":
            q["pbk"] = str(ro.get("public-key") or "")
            q["sid"] = str(ro.get("short-id") or "")
        return f"vless://{urllib.parse.quote(uuid, safe='')}@{server}:{port}?{_q(**q)}#{frag}"

    if typ == "vmess":
        uuid = str(p.get("uuid") or "")
        if not uuid:
            return None
        obj = {
            "v": "2", "ps": name, "add": server, "port": str(port), "id": uuid,
            "aid": str(p.get("alterId") or 0), "scy": str(p.get("cipher") or "auto"),
            "net": net, "type": "none", "host": host, "path": path,
            "tls": "tls" if sec != "none" else "", "sni": sni if sec != "none" else "",
            "alpn": ",".join(str(x) for x in p.get("alpn") or []) if isinstance(p.get("alpn"), list) else "",
            "fp": fp if sec != "none" else "",
        }
        if sec == "reality":
            ro = p.get("reality-opts") if isinstance(p.get("reality-opts"), dict) else {}
            obj["tls"] = "reality"
            obj["pbk"] = str(ro.get("public-key") or "")
            obj["sid"] = str(ro.get("short-id") or "")
        raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return "vmess://" + base64.b64encode(raw).decode("ascii")

    if typ == "trojan":
        password = str(p.get("password") or "")
        if not password:
            return None
        q = {
            "security": "tls", "type": net, "sni": sni or server,
            "host": host, "path": path if net != "tcp" else "",
            "serviceName": path if net == "grpc" else "",
        }
        if p.get("skip-cert-verify"):
            q["allowInsecure"] = "1"
        if fp:
            q["fp"] = fp
        if isinstance(p.get("alpn"), list) and p.get("alpn"):
            q["alpn"] = ",".join(str(x) for x in p["alpn"])
        return f"trojan://{urllib.parse.quote(password, safe='')}@{server}:{port}?{_q(**q)}#{frag}"

    if typ == "ss":
        cipher = str(p.get("cipher") or "")
        password = str(p.get("password") or "")
        if not cipher or not password:
            return None
        userinfo = base64.urlsafe_b64encode(f"{cipher}:{password}".encode("utf-8")).decode("ascii").rstrip("=")
        link = f"ss://{userinfo}@{server}:{port}"
        plugin_uri = ss_plugin_uri(p)
        if plugin_uri:
            link += "/?plugin=" + urllib.parse.quote(plugin_uri, safe="")
        return f"{link}#{frag}"

    if typ == "hysteria2":
        password = str(p.get("password") or p.get("auth-str") or "")
        if not password:
            return None
        q = {"sni": sni or server}
        if p.get("skip-cert-verify"):
            q["insecure"] = "1"
        obfs = str(p.get("obfs") or "")
        if obfs:
            q["obfs"] = obfs
            q["obfs-password"] = str(p.get("obfs-password") or "")
        if p.get("up"):
            q["up"] = str(p["up"])
        if p.get("down"):
            q["down"] = str(p["down"])
        if isinstance(p.get("alpn"), list) and p["alpn"]:
            q["alpn"] = ",".join(str(x) for x in p["alpn"])
        return f"hysteria2://{urllib.parse.quote(password, safe='')}@{server}:{port}?{_q(**q)}#{frag}"

    if typ == "tuic":
        uuid = str(p.get("uuid") or "")
        password = str(p.get("password") or "")
        if not uuid or not password:
            return None
        q = {
            "congestion_control": str(p.get("congestion-controller") or ""),
            "udp_relay_mode": str(p.get("udp-relay-mode") or ""),
            "sni": sni or server,
            "alpn": ",".join(str(x) for x in p.get("alpn") or []) if isinstance(p.get("alpn"), list) else "",
        }
        if p.get("skip-cert-verify"):
            q["allow_insecure"] = "1"
        return f"tuic://{urllib.parse.quote(uuid, safe='')}:{urllib.parse.quote(password, safe='')}@{server}:{port}?{_q(**q)}#{frag}"

    return None


def write_v2ray_subscription(alive_proxies: list[dict], dest: Path, generated_at: str) -> int:
    """Write a base64 subscription of share links (for v2rayN / Shadowrocket / NekoBox and friends)."""
    links = [x for x in (proxy_to_share_link(p) for p in alive_proxies) if x]
    body = base64.b64encode(("\n".join(links) + ("\n" if links else "")).encode("utf-8")).decode("ascii")
    dest.write_text(body, encoding="utf-8")
    return len(links)


def write_subset_subscription(
    alive_proxies: list[dict], alive_meta: list[dict], dest: Path, generated_at: str,
    title: str, keep,
) -> int:
    """Write a filtered Clash subscription sharing the same proxy names / groups as the main one."""
    proxy_by_name = {p["name"]: p for p in alive_proxies}
    sub_meta = [m for m in alive_meta if keep(m) and m["name"] in proxy_by_name]
    sub_proxies = [proxy_by_name[m["name"]] for m in sub_meta]
    if not sub_proxies:
        cfg = {
            "mixed-port": 7890,
            "allow-lan": False,
            "bind-address": "127.0.0.1",
            "mode": "rule",
            "log-level": "warning",
            "ipv6": False,
            "proxies": [],
            "proxy-groups": [{"name": "PROXY", "type": "select", "proxies": ["DIRECT"]}],
            "rules": ["MATCH,DIRECT"],
        }
        header = (
            f"# {title}\n"
            f"# 生成时间: {generated_at}\n"
            "# 当前没有符合条件的节点（0 个）；这是合法的空配置，客户端更新后会拿到最新名单。\n"
        )
        dest.write_text(header + dump_yaml(cfg), encoding="utf-8")
        return 0
    write_subscription(sub_proxies, sub_meta, dest, generated_at, title=title)
    return len(sub_proxies)


def write_proxies_json(alive_proxies: list[dict], dest: Path, generated_at: str) -> None:
    """Raw Clash proxy dicts keyed by the display names; the page's custom-subscription builder fetches this on demand."""
    payload = {"version": VERSION, "generated_at": generated_at, "proxies": alive_proxies}
    dest.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def build_snapshot(
    source_infos: list[dict],
    total_collected: int,
    alive_meta: list[dict],
    generated_at: str,
    history: list[dict],
    quality: dict,
) -> dict:
    try:
        gen_dt = datetime.fromisoformat(generated_at)
        if gen_dt.tzinfo is None:
            gen_dt = gen_dt.replace(tzinfo=CST)
        generated_unix = int(gen_dt.timestamp())
    except (TypeError, ValueError):
        generated_unix = int(now_cst().timestamp())
    return {
        "name": "NodePulse",
        "version": VERSION,
        "generated_at": generated_at,
        "generated_unix": generated_unix,
        "sources": source_infos,
        "total_collected": total_collected,
        "alive": len(alive_meta),
        "stable": sum(1 for n in alive_meta if int(n.get("streak") or 1) >= 2),
        "quality": quality,
        "history": history,
        "nodes": alive_meta,
    }


def inject_snapshot(html_path: Path, snapshot: dict) -> bool:
    text = html_path.read_text("utf-8")
    marker = re.compile(
        r'(<script\b[^>]*\bid=["\']snapshot-data["\'][^>]*>)(.*?)(</script>)',
        re.S,
    )
    payload = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    m = marker.search(text)
    if not m:
        return False
    html_path.write_text(marker.sub(lambda x: x.group(1) + payload + x.group(3), text, count=1), encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Refresh NodePulse subscription and site snapshot")
    ap.add_argument("--project-root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--mihomo", default=os.environ.get("MIHOMO_BIN", ""))
    ap.add_argument("--timeout-ms", type=int, default=4000)
    ap.add_argument("--workers", type=int, default=256)
    ap.add_argument("--max-alive", type=int, default=200)
    args = ap.parse_args()

    root = Path(args.project_root)
    site = root / "site"
    site.mkdir(parents=True, exist_ok=True)
    mihomo_bin = args.mihomo or shutil.which("mihomo") or str(
        root.parent / "muse-proxy" / "bin" / "mihomo"
    )
    if not Path(mihomo_bin).exists():
        print(f"mihomo not found: {mihomo_bin}", file=sys.stderr)
        return 2

    started = time.time()
    source_infos: list[dict] = []
    rows_by_source: list[list[dict]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(collect_source, s) for s in SOURCES]
        for fut in futs:
            rows, info = fut.result()
            rows_by_source.append(rows)
            source_infos.append(info)
            print(f"source {info['name']}: ok={info['ok']} count={info['count']} {('err=' + info['error']) if info['error'] else ''}")

    # raw.githubusercontent.com 在大量并发/共享出口时偶发 `503 Backend.max_conn reached`；
    # 首轮失败的源按顺序带短暂间隔重试一次，避免把瞬时 503 当成死源（刷新耗时足够覆盖这几十秒）。
    failed = [(i, s) for i, (s, info) in enumerate(zip(SOURCES, source_infos)) if not info["ok"]]
    if failed:
        print(f"retrying {len(failed)} failed sources once sequentially…", flush=True)
        recovered = 0
        for i, s in failed:
            time.sleep(0.6)
            rows, info = collect_source(s, timeout=25)
            if info["ok"]:
                rows_by_source[i] = rows
                source_infos[i] = info
                recovered += 1
        print(f"retry pass: recovered {recovered}/{len(failed)} sources", flush=True)

    if not any(info["ok"] for info in source_infos):
        print("all sources failed — keeping previous site files", file=sys.stderr)
        return 1

    proxies = normalize_proxies(rows_by_source)
    print(f"collected {len(proxies)} unique proxies")
    if not proxies:
        print("no valid proxies parsed", file=sys.stderr)
        return 1

    data_path = site / "data.json"
    old_snapshot: dict = {}
    if data_path.exists():
        try:
            old_snapshot = json.loads(data_path.read_text("utf-8"))
            if not isinstance(old_snapshot, dict):
                old_snapshot = {}
        except Exception:
            old_snapshot = {}

    probes, probe_err = probe_nodes(
        proxies, mihomo_bin, timeout_ms=args.timeout_ms, workers=args.workers
    )
    # 名字里看不出地区的存活节点，按服务器 IP 归属补全。
    # 存活节点可能有几千个，但最终只留 200 个，没必要全查（全查还会撞 ipwho.is 的限流，把出口体检也拖挂）；
    # 只查延迟最低的前 GEO_LOOKUP_LIMIT 个未知地区服务器，够覆盖最终入选名额。
    probe_map = {x["name"]: x["delay_ms"] for x in probes}
    unknown_delay: dict[str, int] = {}
    unknown_total = 0
    for p in proxies:
        delay = probe_map.get(p.get("name"))
        if delay is None or detect_region(str(p.get("name") or ""))[1] != "XX":
            continue
        server = str(p.get("server") or "")
        unknown_total += 1
        if server and (server not in unknown_delay or delay < unknown_delay[server]):
            unknown_delay[server] = delay
    unknown_servers = [s for s, _ in sorted(unknown_delay.items(), key=lambda kv: kv[1])[:GEO_LOOKUP_LIMIT]]
    geo = geolocate_servers(unknown_servers) if unknown_servers else {}
    print(
        f"geo lookup: {len(geo)}/{len(unknown_servers)} of {unknown_total} unknown-region alive servers located"
    )

    # 节点名里的地区经常是订阅源随手标的（扩源后实测七成对不上）。挑选前先给「每个自称地区里最快的 25 个存活节点」
    # 测一次真实出口国家，再用真实地区参与挑选：地区保底、配额、地区分组和订阅分组都按出口算。
    bucket: dict[str, list[dict]] = {}
    for p in sorted(proxies, key=lambda x: probe_map.get(x.get("name"), 10 ** 9)):
        if p.get("name") not in probe_map:
            continue
        claimed_code = detect_region(str(p.get("name") or ""))[1]
        arr = bucket.setdefault(claimed_code, [])
        if len(arr) < EXIT_CHECK_PER_REGION:
            arr.append(p)
    exit_candidates = [p for arr in bucket.values() for p in arr]
    exit_map = check_exit_countries(
        exit_candidates, mihomo_bin, batch_size=EXIT_CHECK_BATCH, timeout=5.0
    ) if exit_candidates else {}
    print(f"exit region check: {len(exit_map)}/{len(exit_candidates)} nodes answered")

    prev_streak: dict[str, int] = {}
    for n in (old_snapshot.get("nodes") or []):
        if isinstance(n, dict) and n.get("server"):
            prev_streak[streak_key(n)] = int(n.get("streak") or 1)

    alive_proxies, alive_meta = build_named_nodes(
        proxies, probes, max_alive=args.max_alive, geo=geo, prev_streak=prev_streak, exit_map=exit_map
    )
    print(f"alive {len(alive_meta)} in {time.time() - started:.0f}s {('err=' + probe_err) if probe_err else ''}")

    # Write files only after a full successful-ish pass; if all probes fail, keep the old subscription intact.
    if not alive_meta:
        print("no alive nodes — keeping previous subscription and site files", file=sys.stderr)
        return 1

    quality = collect_quality(
        alive_proxies, alive_meta, mihomo_bin, timeout_ms=args.timeout_ms, workers=args.workers
    )
    print(
        f"quality: checked={quality.get('checked')} graded={quality.get('graded')} "
        f"avg_purity={quality.get('avg_purity')} mismatch={quality.get('mismatch')} "
        f"in {time.time() - started:.0f}s"
    )
    # 严格延迟：3 次里成功少于 2 次直接淘汰；全部节点都不达标时才保留上一批数据，避免发布空订阅。
    kept = [m for m in alive_meta if int(m.get("delay_ok") or 0) >= STRICT_LATENCY_MIN_OK]
    if kept and len(kept) < len(alive_meta):
        keep_names = {m["name"] for m in kept}
        print(f"strict latency: dropped {len(alive_meta) - len(kept)} nodes with <{STRICT_LATENCY_MIN_OK}/{STRICT_LATENCY_SAMPLES} valid samples")
        alive_meta = kept
        alive_proxies = [p for p in alive_proxies if p["name"] in keep_names]
    elif not kept:
        print("strict latency: no node passed 3-sample retest — keeping previous site files", file=sys.stderr)
        return 1
    quality = finalize_quality(alive_meta)
    # 用 3 次中位延迟重新排序，clash-lite、地区分组与网页排行都以严格复测后的值为准。
    rank = {m["name"]: i for i, m in enumerate(sorted(
        alive_meta, key=lambda x: (int(x.get("delay_ms") or 999999), -int(x.get("streak") or 1), x["name"])
    ))}
    alive_meta.sort(key=lambda m: rank[m["name"]])
    alive_proxies.sort(key=lambda p: rank.get(p.get("name"), 10**9))
    attach_node_history(alive_meta, old_snapshot)

    generated_at = now_cst().isoformat(timespec="seconds")
    history: list[dict] = [h for h in (old_snapshot.get("history") or []) if isinstance(h, dict) and h.get("t")]
    history = [h for h in history if h.get("t") != generated_at][-47:]
    stable = sum(1 for n in alive_meta if int(n.get("streak") or 1) >= 2)
    prev_keys = {streak_key(n) for n in (old_snapshot.get("nodes") or []) if isinstance(n, dict) and n.get("server")}
    curr_keys = {streak_key(p) for p in alive_proxies}
    new_count, dropped_count = len(curr_keys - prev_keys), len(prev_keys - curr_keys)
    history.append({
        "t": generated_at, "alive": len(alive_meta), "total": len(proxies), "stable": stable,
        "new": new_count, "dropped": dropped_count,
    })

    lite_n = min(LITE_COUNT, len(alive_proxies))
    write_subscription(alive_proxies, alive_meta, site / "clash.yaml", generated_at)
    write_subscription(
        alive_proxies[:lite_n], alive_meta[:lite_n], site / "clash-lite.yaml", generated_at,
        title=f"NodePulse 轻量订阅（延迟最低的前 {lite_n} 个）",
    )
    stable_n = write_subset_subscription(
        alive_proxies, alive_meta, site / "clash-stable.yaml", generated_at,
        title="NodePulse 稳定优先订阅（连续存活 ≥ 2 轮）",
        keep=lambda m: int(m.get("streak") or 1) >= 2,
    )
    pure_n = write_subset_subscription(
        alive_proxies, alive_meta, site / "clash-pure.yaml", generated_at,
        title="NodePulse 纯净优先订阅（纯净度 B 级及以上，≥ 60 分）",
        keep=lambda m: m.get("purity") is not None and int(m.get("purity") or 0) >= 60,
    )
    v2ray_n = write_v2ray_subscription(alive_proxies, site / "v2ray.txt", generated_at)
    write_proxies_json(alive_proxies, site / "proxies.json", generated_at)
    sb_n, sb_skip, sb_regions = write_singbox_config(alive_proxies, alive_meta, site / "singbox.json")
    snapshot = build_snapshot(
        source_infos, len(proxies), alive_meta, generated_at,
        history=history, quality=quality,
    )
    data_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    index = site / "index.html"
    if index.exists() and not inject_snapshot(index, snapshot):
        print("error: snapshot marker not found in site/index.html; refusing to publish stale HTML", file=sys.stderr)
        return 1
    print(
        f"wrote {site / 'data.json'}, {site / 'clash.yaml'}, {site / 'clash-lite.yaml'}, "
        f"clash-stable.yaml ({stable_n}), clash-pure.yaml ({pure_n}), v2ray.txt ({v2ray_n}), "
        f"singbox.json ({sb_n} nodes / {sb_regions} regions / skipped {sb_skip}) and proxies.json (stable={stable})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())