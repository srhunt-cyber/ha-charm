# CHaRM roadmap

## Milestone 0 — repository foundation (this branch)

- [x] GitHub repository and isolated development branch
- [x] Home Assistant manifest, UI room setup, editable device options
- [x] Shared Apple TV / Android key translations and room remote entity
- [x] Observed / inferred / hybrid power-state policies
- [x] Power, navigation and volume actions
- [x] Offline unit tests for mappings and power-state semantics
- [ ] Test installation on HA 2026.11 with real devices
- [ ] Confirm precise Apple TV and Android key/power behavior on target devices
- [ ] Document platform-neutral Android TV support; validate TiVo only as one legacy test device

## Milestone 1 — Channels DVR

- [ ] Configurable channels-server/client connection and device capabilities
- [ ] Live-only tuning with verified playback (bounded retries)
- [ ] Guide, favorites and channel keypad
- [ ] Room-independent channel catalog with overrides
- [ ] A channel tuning status entity/diagnostic trace
- [ ] Optional capability detection for Channels Android local API; not tied to TiVo hardware
- [ ] Optional MQTT ingestion from Channels Android MQTT; independent of baseline tune controls

## Milestone 2 — dashboard and rooms

- [ ] Automatically generated dashboard, no manual YAML copying
- [ ] Standard and advanced remotes
- [ ] Configurable Guide/Home/numeric key behavior and physical remote button capability documentation
- [ ] A clear distinction between virtual HA remote commands and physical-button remapping
- [ ] App launching and input selection
- [ ] User-selectable behavior for implied-off devices and idle cleanup
- [ ] Settings for TV/AVR volume and default HDMI input

## Milestone 3 — optional integrations and public release

- [ ] Alexa event routing with timeout and competing-Echo safeguards
- [ ] Packaging for Home Assistant Marketplace/HACS as applicable
- [ ] Automated CI and HA validation, release versioning
- [ ] Ryan / second household clean-install trial
- [ ] Trademark/non-affiliation language and contributor documentation
