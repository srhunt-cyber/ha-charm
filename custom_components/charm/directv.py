"""Native DIRECTV tuning links and catalog normalization (no authentication)."""
from __future__ import annotations

import re
from typing import Any

CALL_SIGN = re.compile(r"^[A-Z0-9][A-Z0-9-]{0,31}$")


def normalize_callsign(value: str) -> str:
    call = str(value).strip().upper()
    if not CALL_SIGN.fullmatch(call):
        raise ValueError("Invalid DIRECTV call sign")
    return call


def directv_url(callsign: str, *, apple: bool) -> str:
    scheme = "dfw" if apple else "dtvnow"
    return f"{scheme}://deeplink.directvnow.com/play/channel/{normalize_callsign(callsign)}"


def directv_adb_command(callsign: str) -> str:
    return (
        "am start -a android.intent.action.VIEW "
        f"-d {directv_url(callsign, apple=False)} "
        "-n com.att.tv/com.clientapp.MainActivity"
    )


def import_catalog(payload: dict[str, Any]) -> list[dict[str, str]]:
    """Convert AllChannels response to live-enabled entries, not entitlements."""
    rows = payload.get("channelInfoList")
    if not isinstance(rows, list):
        raise ValueError("Expected DIRECTV AllChannels channelInfoList")
    result = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        flags = row.get("augmentation", {}).get("constraints", {})
        if flags.get("isLiveStreamEnabled") is not True or flags.get("isAdult") or row.get("isCommercialOnly"):
            continue
        try:
            call = normalize_callsign(row.get("callSign", ""))
        except ValueError:
            continue
        if call in seen:
            continue
        seen.add(call)
        result.append({
            "provider": "directv",
            "callsign": call,
            "name": str(row.get("networkName") or row.get("channelName") or call),
            "number": str(row.get("channelNumber", "")),
            "market": str(row.get("marketId", "")),
            "resource_id": str(row.get("resourceId", "")),
            "logo": next((str(i.get("imageUrl", "")) for i in row.get("imageList", []) if i.get("imageType") == "chlogo-clb-guide" and str(i.get("imageUrl", "")).startswith("https://dfwfis.prod.dtvcdn.com/")), ""),
        })
    return result

# Verified/common national call signs. Availability depends on subscription.
NATIONAL = (
    ("ESPN", "ESPNHD", "206"), ("ESPN2", "ESPN2HD", "209"),
    ("CNN", "CNNHD", "202"), ("HLN", "HLNHD", "204"),
    ("TBS", "TBSHD", "247"), ("ESPNews", "ESNHD", "207"),
    ("ESPNU", "ESPNUHD", "208"), ("NFL Network", "NFLHD", "212"),
    ("MLB Network", "MLBNHD", "213"), ("NBA TV", "NBAHD", "216"),
    ("NHL Network", "NHLHD", "215"), ("MeTV", "METV", ""),
    ("COZI TV", "COZI", ""), ("Start TV", "START", ""),
)


def catalog_for_settings(settings, channels=()):
    if not settings.get("directv_enabled"):
        return []
    rows = {call: {"name": name, "callsign": call, "number": number}
            for name, call, number in NATIONAL}
    for item in settings.get("directv_catalog", []):
        rows[item["callsign"]] = item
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
            for call, item in rows.items()]
