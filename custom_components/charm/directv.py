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
        })
    return result
