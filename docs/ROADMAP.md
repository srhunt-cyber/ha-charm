# CHaRM milestones

## M0 — foundation and private draft

- [x] GitHub repository, MIT license, draft development branch
- [x] HA custom integration skeleton and platform-specific remote commands
- [x] Initial room config entries and power-state policies

## M1 — multi-room software alpha (v0.2.0-alpha.1, this draft)

- [x] Add any number of independently configured rooms through UI
- [x] Built-in Android/Google TV layout: TV itself is Channels client
- [x] Per-room native Sony Bravia or Android TV Remote command profile
- [ ] Validate Sony Bravia native app launch, power, and channel commands on hardware
- [x] Per-room TV/streamer/audio and power-state options
- [x] Optional per-room cold-start HDMI delay and post-tune late-pause watch
- [ ] Real hardware validation of delayed Sony/Denon HDMI/CEC audio switching
- [x] One auto-populated sidebar remote interface across all rooms
- [x] Channels Guide and per-room favorite/channel keypad UI
- [x] Apple TV Channels deep-link tune (playback confirmation only)
- [x] Android client-local Channels API tune with exact-channel verification
- [x] Per-room tune lock, bounded retries, error reporting
- [x] Dev installation guide, pure unit tests, CI syntax checks
- [ ] CI checks passing on GitHub
- [ ] HA 2026.11 setup test (actual runtime)
- [ ] Two simultaneously configured rooms tested with real devices
- [ ] TV-CEC, app selection and audio control verified across model families
- [ ] Correct problems found during live alpha tests

## M2 — low-friction onboarding

- [ ] Device discovery suggestions and TV/streamer binding validation
- [ ] Guided CEC wake/sleep tests, better diagnostics and error repair hints
- [ ] Automatically detect Channels Android client API availability
- [ ] Channel catalog import and editable favorite sets
- [ ] Persistent last-live channel across HA restart
- [ ] Optional idle cleanup, including implied-off devices
- [ ] Localization, accessibility, adaptive controls and UX polish

## M3 — optional capabilities and community beta

- [ ] Configurable physical Guide/Home/numeric remote mappings when possible
- [ ] Optional Channels Android MQTT telemetry/health adapter
- [ ] Optional Alexa/Echo attribution and router with ambiguity safeguards
- [ ] HA integration-level tests and multi-brand hardware test matrix
- [ ] Installer / Marketplace distribution and release tooling
- [ ] A separate-household clean installation without developer intervention

TiVo Stream 4K is only an Android TV test example; no TiVo-specific CHaRM
platform or required TiVo companion.
