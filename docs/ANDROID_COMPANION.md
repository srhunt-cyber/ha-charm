# Android TV, physical remote keys, and the optional Channels companion

CHaRM's streaming platforms are **Apple TV** and **Android TV / Google TV**.
TiVo Stream 4K is merely an older Android TV example, **not** a dedicated
CHaRM platform and not recommended hardware. Its appealing Guide, TiVo Home
and numeric-key remote made it useful in one installation, but low
memory/storage capacity can be problematic for Channels live TV buffering.

## Separate two input paths

1. **CHaRM virtual remote:** generic UI buttons call a CHaRM action, mapped
   onto HA's Android TV `remote` entity (or Apple TV).
2. **Physical remote:** button presses from a handheld Android remote may be
   handled by the OS, manufacturer, or Channels Button Detector accessibility
   service. CHaRM does not automatically intercept those physical key events.

Guide/Home/numeric keys should be configurable where supported, with
capability-based fallbacks. Do not assume every Android remote has the
buttons or that every firmware exposes their events. In particular, hardware
Home and manufacturer-specific buttons may have system-level restrictions.

## Independent companion project

Project: **Channels Android MQTT**

Repository: https://github.com/srhunt-cyber/tivo-channels-mqtt

The older `tivo-channels-mqtt` repository/package names, shell commands, MQTT
topics, and HA entity IDs intentionally remain for backwards compatibility.
That does **not** imply TiVo-only compatibility.

The companion is a Python/Linux-host bridge. It polls the Channels Android
API for live playback and channel/program information and optionally uses
authorized network ADB for storage and accessibility telemetry. It publishes
Home Assistant MQTT-discovery sensors and provides optional, gated
maintenance operations.

Documented capabilities in its own repository:

- Channels playback, channel number/name, program/episode metadata.
- Separate API and ADB availability states; MQTT discovery.
- Optional internal/adopted-USB storage monitoring and low-space watchdog.
- Optional restart-live, app-restart, and Android-device-reboot maintenance,
  with confirmation/bounded verification and explicit enablement.
- Optional Channels Button Detector accessibility-service watchdog:
  checks enabled/bound/crashed state and attempts non-destructive restoration.

**Important restrictions:**

- Its README says it is **tested on TiVo Stream 4K only**; other Android
  devices and firmware are not verified.
- The companion requires an independent Linux service, MQTT broker and
  Channels Android API connectivity. ADB is needed for its ADB-derived features.
- It reports *streamer playback*, not the TV panel's actual power state.
- Manual device maintenance and automatic recovery are opt-in, separate
  from ordinary remote actions. CHaRM must not expose destructive maintenance
  commands as everyday remote buttons or automatic installation defaults.
- The Channels API and device-specific button permissions are capabilities,
  not universal assumptions. Preserve bounded retries and live-only
  validation; do not treat a recording as a successful live tune.

## CHaRM integration policy

- Core Android TV controls work using existing HA integrations even if the
  companion is absent.
- A room may optionally bind to MQTT entities from the companion, when
  installed, for richer play/status indicators and device health.
- CHaRM should not install, configure, control, or reboot companion-managed
  devices implicitly.
- Runtime code must avoid hardcoded addresses, legacy TiVo IDs, and
  assumptions about fixed storage thresholds.
- Any shared functionality should be implemented through an optional,
  documented adapter contract, preserving independent project lifecycle.

## Implementation status

The CHaRM alpha already provides multi-room remote controls, **Channels live
tuning**, an automatically created sidebar dashboard and optional current
program display. When the companion's MQTT playback entity follows the
historical `sensor.<room-id>_tivo_mqtt_playback` pattern and Channels is the
foreground app, CHaRM can show the live station/program from that sensor.
That legacy `tivo` string is a **compatibility naming convention** in the
separately maintained companion, not a limitation on Android/Google TV brands.

The companion remains **optional**. If it is absent or unavailable, CHaRM
uses whatever metadata the selected Home Assistant media player/remote
provides. CHaRM does not configure MQTT, send companion recovery commands,
intercept proprietary physical buttons or automatically restart applications.
