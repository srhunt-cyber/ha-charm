# CHaRM alpha — system architecture and boundaries

## Design

CHaRM is a Home Assistant custom integration. It **reuses existing Home Assistant device integrations** and the Channels app's own documented client controls. It does not install the Channels app, discover a DVR server, modify Android device firmware or require a separate MQTT companion.

- One HA config entry per room; independently reloadable.
- One process-global CHaRM sidebar panel, service API and read-only room WebSocket endpoint.
- The same room schema supports Apple TV, an external Android/Google TV streaming device, and an Android/Google TV built into a television.
- Config entries store user-selected entity IDs, not hard-coded TVs, brands, addresses, room names or channel lineups.
- Native HA services control physical devices; CHaRM composes them into room actions.
- Each room has separate power state, favorites and last live channel. Tune tasks are cancelable and last request wins for that room only.

## Device role mapping

| Role | Examples | Interface |
| --- | --- | --- |
| Streaming playback device | Apple TV, NVIDIA Shield, Google TV Streamer, Chromecast with Google TV, a TV with built-in Android | HA `media_player` |
| Normal navigation | Matching Apple TV/Android TV Remote; optional Sony Bravia native remote | HA `remote` |
| Physical television power | Separate HDMI-connected screen; built-in smart TV reuses its streamer | HA media player/remote and, where available, HDMI-CEC |
| Sound volume | TV or AV receiver | HA media player |
| Android app launcher | Optional Android Debug Bridge when standard package launching fails | HA ADB remote/media player |
| Channels live tune/Guide | Android/Google TV client app | Client-local Channels HTTP API at private IP port `57000` |
| Channels live tune/Guide | Apple TV app | App-specific tvOS deep links |

**Google Cast is not Android TV Remote.** A Cast media player is a casting endpoint; CHaRM's Android player must represent the actual Android/Google TV device running Channels.

## Power model

Each room supports Observed (device state), Inferred (last CHaRM command), or Hybrid (prefer observed, else inferred). Unknown remains unknown unless an explicit unavailable-as-off option is configured.

A separate Android streamer can remain running while the physical TV is off. The sidebar prioritizes the physical TV's power state over any background client playback telemetry.

The optional HDMI-CEC cold-wake workaround is **brand-neutral**, for external Android streaming devices paired with a TV that cannot be awakened through its HA TV integration. It sends streaming-remote OFF, waits two seconds, sends ON, and observes physical TV power for up to 15 seconds. A device-specific test is required.

## Channels app behavior

**Android/Google TV:** On a live tune, CHaRM verifies Channels is foreground, launching it via configured ADB (when available) or the normal integration. It waits for the Android client-local API and sends bounded stop/play requests. Cold clients have a longer readiness window; warm changes are shorter. Success requires two consecutive reads showing the requested channel number in `playing` state. Guide and Channels Home use the Channels app's own navigate endpoints; Android system Home is a distinct hardware key.

**Apple TV:** A deep link requests the live channel (`channels://` or `channels-beta://`). CHaRM verifies observed Channels playback, but the Apple TV integration does **not** guarantee the exact tuned channel identity. An optional post-tune playback guard handles certain late HDMI/AVR pauses.

No recording URL or recording playback is treated as a successful live tune.

## Favorites and setup helpers

Persisted favorites use a validated per-room multiline `Name|number` representation, maximum 100 items. New rooms can inherit an editable conflict-safe union of other CHaRM room lists. A previous generic station-name quick-add picker was removed from the GUI; no misleading guessed channel names or lineup numbers are presented. The Android **app-package** selector, separately, supports Stable/Beta or a validated custom package ID.

Channel numbers are explicitly user-entered; CHaRM does not assume a universal lineup. Existing saved favorites and per-room differences are preserved.

## Now playing and optional companion

The panel reads HA state for power/app/title and optional metadata from the independently deployed Channels Android MQTT companion. That companion retains historical `_tivo_mqtt_` entity ID names for backwards compatibility; the CHaRM platform is **not** TiVo-specific.

CHaRM does not issue arbitrary MQTT maintenance commands, force-stop playback while browsing, or reboot Android devices as a side effect of a remote button.

## HA service surface

`charm.power_on`, `power_off`, `send_key`, `tune`, `watch`, `guide`, `channels_home`, `launch_app`, `volume_up`, `volume_down`, `mute`, and optional voice-bridge actions.

All source integrations and device entities retain their own lifecycle. CHaRM config-entry reloads are room-specific; Python upgrades still require Home Assistant Core restart.

## Release/testing boundary

The alpha has offline unit/regression checks and real tests across several device families in one household. It still needs independent household validation for device-specific app launch, HDMI-CEC, receiver switching, power-state reporting, Alexa voice routing, media metadata and long-running reliability. See [the test and installation guide](ALPHA_INSTALL.md).
