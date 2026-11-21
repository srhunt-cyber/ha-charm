# CHaRM architecture (initial proposal)

## Contract

Every room has a stable ID, a streamer platform, a streamer `media_player`
and `remote`, optional TV power entity, optional audio media player, and a
power-state policy.

CHaRM delegates pairing and device-specific network protocols to existing
Home Assistant integrations; it does **not** impersonate Apple TV or Android TV
on the LAN.

A CHaRM room remote and service actions provide the stable control surface.

## State model

- **Observed:** Based on a configured TV entity. Returns unknown if no
  trustworthy state is available.
- **Inferred:** Represents CHaRM's last successful power command, not a
  physical measurement. Starts unknown at each integration load.
- **Hybrid:** Observed state wins; inferred is a fallback.
- **Unavailable means off:** Optional, per-room policy only for TVs known to
  drop network connectivity in standby. Not a global assumption.

The system must not silently convert unavailability to an off signal.

## HDMI-CEC

CEC is a *path*, not a Home Assistant integration. CHaRM tells the streamer to
wake/sleep, which may propagate through CEC if enabled and supported. If there
is a TV entity, CHaRM may also use it for explicit TV power and state.
A TV supporting CEC but not exposed to HA is allowed; its power is inferred.

## Streamer drivers

Currently the backend maps CHaRM's small, canonical key set to HA remote
commands using a platform-specific translation table:
- Apple TV: lowercase HA Apple TV commands, including `suspend` for off.
- Android TV: DPAD and MEDIA_* commands, including `BACK`.

These are initial command mappings based on an existing Home Assistant
configuration, not universal hardware guarantees; actual behavior varies
across HA integrations and must be validated on hardware.

Android TV includes devices such as TiVo Stream 4K. **There is no TiVo driver.**
Physical remote buttons and CHaRM's virtual remote commands are different
layers: a Guide, Home or numbered key on the *physical* remote may be handled
by Channels Button Detector, the Android OS, or the device manufacturer.
CHaRM should allow optional per-device button mappings only where supported;
it cannot guarantee that a physical key event is interceptable.

## Channels DVR — future layer (not implemented here)

`tune_live(room, channel)` must be a separate high-level operation.
Do not equate opening an app or an arbitrary deep link with a successful
live tune. The adapter shall validate that playback is LIVE and corresponds
to the requested channel, with bounded retries and diagnostics. Recording
playback must never be accepted as a successful tune.

Apple TV and Android TV adapters can use different approaches to open the
Channels app and inspect playback. The local Channels Android API (when
available, commonly on TCP 57000) is a **Channels application interface**,
not a TiVo-specific API. Actual API availability and authentication/network
behavior must be validated per device. CHaRM must degrade gracefully when
it is unavailable.

An optional, separately installed Android monitoring companion may provide
MQTT telemetry and maintenance actions. It must never be a requirement
for generic Android TV operation. See [Android companion](ANDROID_COMPANION.md).

No hostname, IP, channel number, app ID, or Echo entity ID may be hardcoded
for a household in CHaRM runtime code.

## Planned frontend

Generate a room-selector dashboard, per-room remote, favorite channels,
numeric keypad, guide, app launch, and diagnostics. Prefer relying on HA
entity registry and config entries rather than copied dashboard YAML.

## Voice

Alexa voice-event discovery is a completely optional adapter. The existing
household event router's stale/competing-event protections will be extracted
and tested before making this generally available. Different Alexa connectors
may offer different attribution data.

## Safety and migration

- Never overwrite existing HA scripts or dashboards on install.
- Develop on a separate branch with a test HA instance.
- Validate per-room actions against existing working control paths.
- Expose observed vs inferred state to users rather than masking failures.
