# CHaRM alpha — system architecture and boundaries

## Design

CHaRM is a Home Assistant custom integration. It **reuses existing Home Assistant device integrations** and the Channels app's own documented client controls. It does not install the Channels app, discover a DVR server, modify Android device firmware or require a separate MQTT companion.

- One HA config entry per room, plus **one optional household config entry**, independently reloadable. Existing rooms without Household continue to work.
- One process-global CHaRM sidebar panel, service API and read-only room WebSocket endpoint.
- The same room schema supports Apple TV, an external Android/Google TV streaming device, and an Android/Google TV built into a television.
- Config entries store user-selected entity IDs, not hard-coded TVs, brands, addresses, room names or channel lineups.
- Native HA services control physical devices; CHaRM composes them into room actions.
- Each room has separate power state, last live channel and optional custom favorites. Rooms configured to inherit resolve shared favorites dynamically from Household; tune tasks are cancelable and last request wins for that room only.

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

## Household settings and migration

The optional **CHaRM Household** entry is identified by
`entry_type: household` and does not represent a television. It owns
**interface_mode** (Auto/Single/Nested), a validated shared
**household_favorites** list, the optional **alexa_scenes** publisher,
and **room_order** (ordered room slug IDs). The global room API returns
safe interface settings and sorted rooms. Display-only preferences do
not alter the device-control implementation.

Existing room entries that do not contain `favorites_mode` continue
using **custom** favorites even after Household is added. New rooms
created with Household configured default to **inherit**. Room-specific
Custom overrides are complete replacements; an empty custom list hides
presets. The room's configured default live channel remains independent.

Creating Household initially suggests the conflict-safe favorites union
from existing TV rooms. It does **not** rewrite their entries. Inherited
favorites resolve on use and when rendering, so editing Household does
not require editing every room. If Household is temporarily unloaded,
inheriting rooms have no shared favorite list; saved custom drafts are
not destroyed.

The Alexa scene publisher is now household-owned when Household exists.
The global scene manager reconciles shared favorites plus room-specific
names and channel-number overrides without changing stable scene IDs.
Legacy room-based publisher flags are ignored after migration. Echo
voice-event mapping and live-routing opt-in remain **per room**.
See [Alexa prerequisites](PREREQUISITES.md#alexa-voice-control--two-separate-home-assistant-integrations).

## Favorites and setup helpers

Persisted shared and custom favorites use validated multiline `Name|number` text, maximum 100 items per list. With Household present, room favorite inheritance is **dynamic**, not a copied suggestion. Without Household, the legacy one-time prefill from other rooms remains available. A generic station-name quick-add picker was removed because it suggested lineup-agnostic names. The Android **app-package** selector separately supports Stable/Beta or a validated custom package ID.

Channel numbers are explicitly user-entered; CHaRM does not assume a universal lineup. Existing saved favorites and per-room differences are preserved.

## Now playing and optional companion

The panel reads HA state for power/app/title and optional metadata from the independently deployed Channels Android MQTT companion. That companion retains historical `_tivo_mqtt_` entity ID names for backwards compatibility; the CHaRM platform is **not** TiVo-specific.

CHaRM does not issue arbitrary MQTT maintenance commands, force-stop playback while browsing, or reboot Android devices as a side effect of a remote button.

## HA service surface

`charm.power_on`, `power_off`, `send_key`, `tune`, `watch`, `guide`, `channels_home`, `launch_app`, `volume_up`, `volume_down`, `mute`, and optional voice-bridge actions.

All source integrations and device entities retain their own lifecycle. Household and room config-entry reloads are independent; Python upgrades still require Home Assistant Core restart. Home Assistant Cloud/Nabu Casa and Alexa Devices are optional for dashboard operation but both are part of the tested Echo-aware Alexa scene workflow. ADB is an optional launcher per Android device.

## Release/testing boundary

The alpha has offline unit/regression checks and real tests across several device families in one household. It still needs independent household validation for device-specific app launch, HDMI-CEC, receiver switching, power-state reporting, Alexa voice routing, media metadata and long-running reliability. See [the test and installation guide](ALPHA_INSTALL.md).
