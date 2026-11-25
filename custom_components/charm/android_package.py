"""Safe Android package identifiers for CHaRM app launching.

Unlike a display name, this value can be used in a shell command via the
Home Assistant Android Debug Bridge integration. Reject whitespace, shell
metacharacters and invalid Android package names before accepting it.
"""
from __future__ import annotations

import re

PACKAGE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+$")
KNOWN_CHANNELS_PACKAGES = frozenset({
    "com.getchannels.dvr",
    "com.getchannels.dvr.app",
    "com.getchannels.dvr.app.beta",
})


def normalize_android_package(value: str | None) -> str:
    """Return a safe package ID or blank for the built-in app default."""
    package = str(value or "").strip()
    if not package:
        return ""
    if len(package) > 128 or not PACKAGE_RE.fullmatch(package):
        raise ValueError(
            "Android package must use dot-separated letters, digits and "
            "underscores only (e.g. com.getchannels.dvr.app.beta)"
        )
    return package


def expected_channels_packages(configured: str | None) -> frozenset[str]:
    """Trusted foreground identities including a validated custom package."""
    package = normalize_android_package(configured)
    return KNOWN_CHANNELS_PACKAGES | ({package} if package else set())
