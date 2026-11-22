# CHaRM alpha architecture

## Multi-room contract

One CHaRM **config entry per room** with a stable room slug, streamer platform,
streamer media player and remote, optional TV entity, optional audio entity,
optional Android Channels client IP, optional default channel, and editable
favorites (`Name|number` lines). There is **no hardcoded entity ID, TV model,
IP address, channel lineup, or room count** in CHaRM.

Every room is a `CharmRoom` instance in a room dictionary. Its remote entity
has a stable unique ID based on the HA config-entry ID. Unloading one entry
removes only that room. Per-room tuning locks prevent double-requests to a
single streamer, but do not serialize independent rooms.

The frontend uses a read-only `charm/rooms` HA WebSocket command. A custom
sidebar panel is served by the integration and dynamically lists all rooms,
favorite channels, state and current tuning diagnostics. No user copies
dashboard YAML to add a room.

## Integrated Android/Google TV layout

An integrated Android TV uses the **television itself** as both display and
Channels playback client. Select a compatible HA media player and remote
representing that TV; no separate box or HDMI source is needed.

- `integrated_android_tv` reuses the Android Channels local API on port 57000
  against the **TV's own LAN IP**, not a DVR server.
- If no dedicated TV entity is configured, the room's streamer media player
  also serves as its TV power and observed state.
- Power on/off calls the TV media player **once**, never chaining separate
  TV+streamer+CEC commands to the same hardware.
- Native Sony Bravia remote commands (`Up`, `Confirm`, `Return`, etc.)
  differ from Android TV Remote keys (`DPAD_UP`, `DPAD_CENTER`, `BACK`).
  CHaRM exposes a per-room command profile; unrecognized keys must surface
  a normal error, not silently substitute a potentially different command.
- Sony Bravia media-player `play_media` can launch a matching app on the TV.
  CHaRM uses this to bring Channels to the foreground prior to an API tune.
- Where Android TV Remote integration is used, the API provides controls but
  native playback state can be limited; prefer Channels API for live status.
- HDMI source selection is not part of an integrated-TV room. Other external
  rooms retain normal HDMI-CEC switching and native remote control.

## Platform and device layers

- **Apple TV:** HA Apple TV integration `remote.send_command`, media player
  deep links, app sources and transport.
- **Android TV / Google TV:** native TV or external streaming box, HA Android
  Remote or Sony Bravia Remote `remote.send_command`, plus local
  Channels *client app* API, where configured (port 57000).
- **TV:** CEC commands propagate through the streamer where supported;
  an optional HA TV media player/remote can provide direct turn-on/off.
- **Audio:** configured AVR media player, else TV media player, else streamer.

TiVo Stream 4K is only a legacy Android device, not a platform or preferred
hardware. The separate Channels Android MQTT bridge is optional.

## Power semantics

- **Observed:** Trust configured TV entity's reported on/off status only.
- **Inferred:** Track last CHaRM power command (initially unknown).
- **Hybrid:** Prefer observed, fall back to inferred.
- **Unavailable TV means off:** explicit per-room option, never assumed.

A source `remote` reporting `on` may merely indicate network connectivity.
A physical remote used outside CHaRM can invalidate inferred power; the
dashboard labels the status as inferred instead of claiming a measurement.

## Channel verification

- `tune(room, number)` accepts numeric channel IDs and decimal subchannels.
- At most two attempts per request; one tune lock per room.
- **Apple:** select Channels if listed, stop old playback, invoke
  `channels://play/channel/<number>`, poll until HA reports Channels app
  playing twice. Status is **playback_confirmed_channel_unverified**.
  HA's normal Apple TV entity does not expose actual Channels channel number.
- **Android:** optional Channels client API, POST stop then
  `play/channel/<number>`; inspect `/api/status`, resume if paused, require
  the **requested channel number** plus `playing` twice before reporting
  `verified_channel`. Network/unknown status becomes an error, not success.

Tune and Guide for Android require the client-local API configured at an
explicit private LAN IP; CHaRM doesn't assume every Android TV supports it.
No data flow for recordings is considered successful as a live tune.

## HA integration surface

Services: `charm.power_on`, `power_off`, `send_key`, `tune`,
`guide`, `launch_app`, `volume_up`, `volume_down`, `mute`.

A CHaRM virtual `remote` entity per room supports standard HA remote
service actions, while CHaRM's custom services provide the higher-level
Channels behavior and room abstraction.

## Boundaries and future work

- CHaRM relies on official and community HA integrations for streamer pairing,
  not direct raw ADB control.
- Physical remote Guide/Home/number intercepts are platform/Channels Button
  Detector concerns; a future optional capability mapping may expose them.
- The independent Channels Android MQTT service offers playback metadata,
  optional storage/recovery telemetry and accessibility-service checks, but
  is neither required nor a source of TV power truth.
- Alexa event routing and automatic idle cleanup are not in this alpha.
- Device discovery and automatic favorite imports are next-stage work.
- Integration/runtime and hardware tests are still mandatory before release.
