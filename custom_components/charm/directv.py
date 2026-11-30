"""Native DIRECTV tuning links and catalog normalization (no authentication)."""
from __future__ import annotations

import re
from urllib.parse import quote
from typing import Any

CALL_SIGN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 !-]{0,31}$")


def normalize_callsign(value: str) -> str:
    call = str(value or "").strip()
    if not CALL_SIGN.fullmatch(call):
        raise ValueError("Invalid DIRECTV call sign")
    return call


def directv_url(callsign: str, *, apple: bool) -> str:
    scheme = "dfw" if apple else "dtvnow"
    return f"{scheme}://deeplink.directvnow.com/play/channel/{quote(normalize_callsign(callsign), safe="")}"


def directv_adb_command(callsign: str) -> str:
    return (
        "am start -a android.intent.action.VIEW "
        f"-d {directv_url(callsign, apple=False)} "
        "-n com.att.tv/com.clientapp.MainActivity"
    )


def import_catalog(payload: dict[str, Any]) -> list[dict[str, str]]:
    """Convert AllChannels response to live-enabled entries, not entitlements."""
    if not isinstance(payload, dict):
        raise ValueError("Expected DIRECTV AllChannels object")
    rows = payload.get("channelInfoList")
    if not isinstance(rows, list):
        raise ValueError("Expected DIRECTV AllChannels channelInfoList")
    result = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        flags = (row.get("augmentation") or {}).get("constraints") or {}
        if flags.get("isLiveStreamEnabled") is not True or flags.get("isAdult") or row.get("isCommercialOnly"):
            continue
        try:
            call = normalize_callsign(row.get("callSign", ""))
        except ValueError:
            continue
        if call.casefold() in seen:
            continue
        seen.add(call.casefold())
        channel_name = str(row.get("channelName") or call)
        network_name = str(row.get("networkName") or channel_name)
        name = channel_name if any(word in channel_name.casefold() for word in ("alternate", "overflow", " west")) else network_name
        result.append({
            "provider": "directv",
            "callsign": call,
            "name": re.sub(r"[|\r\n]", " ", name).strip()[:64] or call,
            "number": str(row.get("channelNumber", "")),
            "market": str(row.get("marketId", "")),
            "resource_id": str(row.get("resourceId", "")),
            "logo": next((str(i.get("imageUrl", "")) for i in (row.get("imageList") or []) if isinstance(i, dict) if i.get("imageType") == "chlogo-clb-guide" and str(i.get("imageUrl", "")).startswith("https://dfwfis.prod.dtvcdn.com/")), ""),
        })
    return result

# Verified/common national call signs. Availability depends on subscription.
NATIONAL = (
    ("ESPN", "ESPNHD", "206"), ("ESPN2", "ESPN2HD", "209"),
    ("CNN", "CNNHD", "202"), ("HLN", "HLNHD", "204"),
    ("TBS", "TBSHD", "247"), ("ESPNews", "ESNHD", "207"),
    ("ESPNU", "ESPNUHD", "208"), ("NFL Network", "NFLHD", "212"),
    ("MLB Network", "MLBNHD", "213"), ("NBA TV", "NBAHD", "216"),
    ("NHL Network", "NHLHD", "215"), ("MeTV", "METV", "77"),
    ("COZI TV", "COZI", "80"), ("Start TV", "START", "84"),
    ("Fox News", "FNCHD", "360"), ("Fox Business", "FBNHD", "359"),
    ("CNBC", "CNBCHD", "355"), ("Bloomberg", "BTVHD", "353"),
    ("Newsmax", "NEWSMXH", "349"), ("BBC News", "BBCN", "346"),
    ("FS1", "FS1HD", "219"), ("FS2", "FS2HD", "618"),
    ("CBS Sports Network", "CBSSNHD", "221"), ("BTN", "BTNHD", "610"),
    ("SEC Network", "SECHD", "611"), ("ACC Network", "ACCNHD", "612"),
    ("HGTV", "HGTVHD", "229"), ("Bravo", "BRVOHD", "237"),
    ("Paramount Network", "PARHD", "241"), ("USA Network", "USAHD", "242"),
    ("TNT", "TNTHD", "245"), ("FX", "FXHD", "248"),
    ("Comedy Central", "COMHD", "249"), ("AMC", "AMCHD", "254"),
    ("TCM", "TCMHD", "256"), ("FXX", "FXXHD", "259"),
    ("National Geographic", "NGCHD", "276"), ("Discovery", "DSCHD", "278"),
    ("TLC", "TLCHD", "280"), ("Animal Planet", "APLHD", "282"),
    ("Investigation Discovery", "IDHD", "285"), ("Disney Jr.", "DSJRHD", "289"),
    ("Disney XD", "DXDHD", "292"), ("Freeform", "FRFMHD", "311"),
    ("Hallmark Channel", "HALLHD", "312"), ("Hallmark Mystery", "HMYSHD", "565"),
    ("MTV", "MTVHD", "331"), ("VH1", "VH1HD", "335"),
    ("PBS Kids", "PBSK", "288"), ("ABC News Live", "ABCNL", "4007"),
    ("NBC News Now", "NBCNNW", "4004"), ("Fox Weather", "FOXWX", "363"),
)


def catalog_for_settings(settings, channels=()):
    if not settings.get("directv_enabled"):
        return []
    rows = {call.casefold(): {"name": name, "callsign": call, "number": number}
            for name, call, number in NATIONAL}
    for item in settings.get("directv_catalog", []):
        rows[item["callsign"].casefold()] = item
    def key(value):
        return re.sub(r"[^a-z0-9]", "", str(value).casefold()).removesuffix("hd")
    logos = {}
    for c in channels:
        if c.get("logo"):
            for value in (c.get("name"), c.get("call_sign")):
                if value:
                    logos.setdefault(key(value), c["logo"])
    return [{**item, "number": "directv:" + call, "call_sign": call,
             "source": "DIRECTV", "channel_number": item.get("number", ""),
             "logo": logos.get(key(call)) or logos.get(key(item["name"])) or item.get("logo", "")}
            for item in rows.values() for call in (item["callsign"],)]
