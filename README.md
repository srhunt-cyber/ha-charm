# CHaRM

**Channels Home Automation Remote Manager** — an **unofficial** community project for Home Assistant.

> **Status: early development / not release-ready.** This branch contains the first
> installable integration foundation, not the complete Channels DVR remote.

CHaRM is designed to offer one room-based control interface for Apple TV and
Android TV / Google TV streamers (including devices such as TiVo Stream 4K),
compatible Home Assistant televisions,
optional AVR audio, and eventually Channels DVR live tuning and Alexa routing.

## Goals

- Configure each room through Home Assistant's integration UI (no copied YAML).
- Reuse existing `media_player` and `remote` entities. CHaRM does not pair
  or replace the Apple TV / Android TV / television integrations.
- Support HDMI-CEC controlled TVs, optionally supplemented by a TV entity.
- Distinguish **observed** power from **inferred** power. Never pretend a
  last-issued command proves the hardware changed state.
- Share one portable command contract across streaming platforms. The platform is
  **Android TV**, not a device-specific TiVo driver.
- Support physical remote preferences—Guide, Home and numeric keypad buttons—
  through configurable key/button mappings where the streamer, remote, and
  Channels Button Detector support them; do not assume all remotes expose
  every key to Home Assistant.
- Eventually add verified Channels DVR live tuning, favorites, a numeric
  keypad, a generated dashboard and optional voice routing.

## Current development milestone

This branch implements:
1. A **CHaRM room** configuration flow, one entry per room, with entity selectors.
2. A CHaRM `remote` entity per configured room.
3. Power on/off, directional remote commands, and volume/mute through HA
   service actions (`charm.power_on`, `charm.power_off`,
   `charm.send_key`, `charm.volume_up`, `charm.volume_down`,
   `charm.mute`).
4. **Observed / inferred / hybrid** power-state policies, with optional
   `unavailable means off` for devices whose integration drops offline when off.
5. Platform-specific Apple TV and Android TV command translation.

**Not implemented yet:** Channels tune verification, Guide, favorites,
channel keypad, dashboard generation, Alexa event routing, streaming-idle
cleanup, device discovery, and HA Marketplace distribution. This is deliberately
isolated from any existing household scripts.

## Development installation (manual, not HACS/Marketplace yet)

1. Copy `custom_components/charm/` into your HA
   `/config/custom_components/charm/`.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → CHaRM**.
4. Add a room by choosing its existing streamer's media player and remote
   entities. Pick its platform and power policy. Optional: choose a TV power
   entity and an audio media player. Repeat for other rooms.
5. Look under **Developer tools → Actions** for CHaRM services.
   A configured "Guest Bedroom" is referenced as `guest_bedroom`.

Sample action:

```yaml
action: charm.send_key
data:
  room: guest_bedroom
  key: home
```

Your Apple TV/Android TV and TV integrations must already work independently
in HA. Enable HDMI-CEC on both the streamer and TV if relying on CEC.

### Power policies

| Mode | Meaning |
| ---- | ------- |
| observed | Only the configured TV power entity's state; unknown remains unknown |
| inferred | Tracks commands issued **by CHaRM since this HA start**; unknown initially |
| hybrid | Uses observed TV state when available, otherwise CHaRM's inference |

A TV reporting `unavailable` is **not** necessarily off; that is a per-room,
opt-in inference. `remote` entities may not report actual TV power even if their
state is `on`: prefer a trustworthy TV `media_player` when possible.

## Android TV and the optional Channels Android MQTT companion

TiVo Stream 4K is a tested example of an **Android TV streaming device**, not a
separate CHaRM platform or a recommended new hardware purchase. Its Guide,
TiVo Home, and numbered physical remote buttons are attractive, but its
limited memory/storage can constrain Channels live buffering. CHaRM must not
depend on TiVo hardware or special TiVo-specific configuration.

The separately maintained [Channels Android MQTT companion](https://github.com/srhunt-cyber/tivo-channels-mqtt)
is an **optional** bridge for Android TV devices running Channels. Its existing
repository, installation command and MQTT identifiers retain the historic
`tivo` spelling for compatibility. It is not required to use CHaRM.

It can supply Channels playback/channel/program status, optional ADB storage
telemetry, optional maintenance/recovery controls, and a Channels Button Detector
accessibility-service watchdog. The bridge is tested on TiVo Stream 4K; Android
firmware, network ADB, the Channels API, and Button Detector behavior must be
verified on any other device. CHaRM can consume discovered MQTT entities if
configured, but shall not presume the bridge is installed or that telemetry
proves the TV panel is on.

See [Android streaming and optional companion design](docs/ANDROID_COMPANION.md).

## Contributing and release approach

Build and test on a **separate branch**; keep the existing TV scripts and
dashboards unchanged until CHaRM can reproduce their behavior. See
[Architecture](docs/ARCHITECTURE.md) and [Roadmap](docs/ROADMAP.md).

CHaRM is not affiliated with Channels DVR, Fancy Bits, Apple, Google, or
Home Assistant. All associated marks belong to their owners.

Licensed under MIT.
