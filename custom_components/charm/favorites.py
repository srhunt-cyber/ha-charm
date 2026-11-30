"""Pure validators and per-room channel favorite parser."""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import parse_qs, urlsplit
from collections.abc import Iterable

CHANNEL_RE = re.compile(r"^[0-9]{1,6}(?:\.[0-9]{1,3})?$")
NAME_RE = re.compile(r"^[^|\r\n]{1,64}$")


def normalize_channel(channel: str | int) -> str:
    """Accept only numeric Channels client channel numbers (and subchannels)."""
    value = str(channel).strip()
    if not CHANNEL_RE.fullmatch(value):
        raise ValueError("Channel must be a numeric channel, e.g. 2.1 or 6073")
    return value


def apple_video_url(url: str) -> str:
    """Resolve a pasted video link for the Apple TV media player."""
    if len(url) > 4096 or re.search(r"[\s\x00-\x1f\x7f|\\]", url):
        raise ValueError("Enter a valid web video URL")
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username is not None:
        raise ValueError("Enter an http or https web video URL")
    # Validate explicit ports before passing this URL to the device.
    _ = parts.port
    host = parts.hostname
    path = parts.path.strip("/").split("/")
    if host in {"youtu.be", "www.youtu.be"}:
        video_id = path[0] if len(path) == 1 else ""
    elif host in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        if path == ["watch"]:
            video_id = parse_qs(parts.query).get("v", [""])[0]
        elif len(path) == 2 and path[0] in {"shorts", "live", "embed"}:
            video_id = path[1]
        else:
            video_id = ""
    else:
        return url
    if not re.fullmatch(r"[a-zA-Z0-9_-]{11}", video_id):
        raise ValueError("Paste a link to a specific YouTube video")
    return f"youtube://watch/{video_id}"


def normalize_tuning_id(value: str | int) -> str:
    """Preserve numeric Channels IDs; namespace native DIRECTV call signs."""
    value = str(value).strip()
    if value.startswith("video:"):
        apple_video_url(value[6:])
        return value
    if value.startswith("directv:"):
        from .directv import normalize_callsign
        return "directv:" + normalize_callsign(value[8:])
    if value.startswith("xfinity:"):
        from .xfinity import normalize_tuning_id as normalize_xfinity
        return normalize_xfinity(value)
    return normalize_channel(value)


def voice_label(item: dict[str, str]) -> str:
    name = item["name"]
    for prefix, label in (("directv:", "DIRECTV"), ("xfinity:", "Xfinity")):
        if item["number"].startswith(prefix) and not name.casefold().endswith(" " + label.casefold()):
            return name + " " + label
    return name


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
        number = normalize_tuning_id(number)
        if number in seen:
            raise ValueError(f"Favorites line {line_no}: duplicate channel {number}")
        seen.add(number)
        if len(result) >= 100:
            raise ValueError("Maximum 100 favorites per room")
        result.append({"name": name, "number": number})
    return result



def household_favorite_superset(contents: Iterable[str]) -> str:
    """Build editable favorites for a *new* room from configured room lists.

    Existing room order and spelling are retained, first appearance wins.
    Same normalized name with different numbers is ambiguous and omitted:
    do not silently pick a wrong local channel for a newly added room.
    Different labels for the same channel are deduplicated by channel, as
    required by parse_favorites. Leave existing rooms untouched. An explicit
    empty favorites field is allowed for rooms that want no presets.
    """
    order: list[str] = []
    names: dict[str, str] = {}
    numbers: dict[str, set[str]] = {}
    for content in contents:
        if not content:
            continue
        for favorite in parse_favorites(content):
            key = " ".join(voice_label(favorite).casefold().split())
            if key not in names:
                names[key] = favorite["name"]
                numbers[key] = set()
                order.append(key)
            numbers[key].add(favorite["number"])

    result: list[str] = []
    used_channels: set[str] = set()
    for key in order:
        if len(numbers[key]) != 1:
            continue
        number = next(iter(numbers[key]))
        if number in used_channels:
            continue
        result.append(f"{names[key]}|{number}")
        used_channels.add(number)
        if len(result) == 100:
            break
    return "\n".join(result)

def add_quick_favorite(content: str, name: str = "", number: str = "") -> str:
    """Add one selector/custom-label favorite to editable text.

    Empty helper fields mean no change. A partially filled pair or duplicate
    number is an error rather than a silent change to existing favorites.
    No guessed lineup IDs: the user must provide the actual channel number.
    """
    name, number = str(name or "").strip(), str(number or "").strip()
    if not name and not number:
        return content
    if not name or not number:
        raise ValueError("Choose or type a favorite name AND its channel number")
    new_item = parse_favorites(f"{name}|{number}")[0]
    existing = parse_favorites(content)
    if any(item["number"] == new_item["number"] for item in existing):
        raise ValueError("This channel number is already in the favorites list")
    if len(existing) >= 100:
        raise ValueError("Maximum 100 favorites per room")
    return (
        content.rstrip() + "\n" if content.strip() else ""
    ) + f"{new_item['name']}|{new_item['number']}"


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
