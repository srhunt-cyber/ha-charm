"""Pure validators and per-room channel favorite parser."""

from __future__ import annotations

import ipaddress
import re

CHANNEL_RE = re.compile(r"^[0-9]{1,6}(?:\.[0-9]{1,3})?$")
NAME_RE = re.compile(r"^[^|\r\n]{1,64}$")


def normalize_channel(channel: str | int) -> str:
    """Accept only numeric Channels client channel numbers (and subchannels)."""
    value = str(channel).strip()
    if not CHANNEL_RE.fullmatch(value):
        raise ValueError("Channel must be a numeric channel, e.g. 2.1 or 6073")
    return value


def parse_favorites(content: str) -> list[dict[str, str]]:
    """Parse editable 'Name|number' lines; keep order and reject duplicates."""
    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for line_no, raw in enumerate(content.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("|")
        if len(parts) != 2:
            raise ValueError(f"Favorites line {line_no}: use Name|number")
        name, number = (part.strip() for part in parts)
        if not NAME_RE.fullmatch(name):
            raise ValueError(f"Favorites line {line_no}: invalid channel name")
        number = normalize_channel(number)
        if number in seen:
            raise ValueError(f"Favorites line {line_no}: duplicate channel {number}")
        seen.add(number)
        if len(result) >= 100:
            raise ValueError("Maximum 100 favorites per room")
        result.append({"name": name, "number": number})
    return result


def normalize_client_ip(value: str) -> str:
    """Use a private non-loopback IP to constrain the Android client API."""
    address = ipaddress.ip_address(value.strip())
    if (
        not address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_unspecified
    ):
        raise ValueError("Use a private LAN address of the Android streaming device")
    return str(address)


def channels_url(ip: str) -> str:
    """Make the Channels app API base URL; no user-supplied paths/ports."""
    normalized = normalize_client_ip(ip)
    return f"http://[{normalized}]:57000/api" if ":" in normalized else f"http://{normalized}:57000/api"
