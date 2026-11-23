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
- [ ] [Safe observe-only room onboarding and power/CEC regression guard](https://github.com/srhunt-cyber/ha-charm/issues/7) before adding existing production Apple TV rooms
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
- [ ] Alexa: reuse existing ~95%-reliable Nabu Casa-exposed scripts, Echo-event room attribution and room router; opt-in CHaRM backend dispatch without duplicating Alexa Routines ([issue #6](https://github.com/srhunt-cyber/ha-charm/issues/6))
- [ ] HA integration-level tests and multi-brand hardware test matrix
- [ ] Installer / Marketplace distribution and release tooling
- [ ] A separate-household clean installation without developer intervention

TiVo Stream 4K is only an Android TV test example; no TiVo-specific CHaRM
platform or required TiVo companion.

## Priority order after Sony Android alpha (November 2026)

The first integrated Sony Android TV has confirmed HA power control, live
Channels client HTTP tuning, ADB app launching (both Linux CLI and HA's
ADB remote); **end-to-end CHaRM launch+tune from Android Home still requires
hardware validation**. Don't broaden provider support until the existing
working home infrastructure is safe to test.

1. **Prove Sony end-to-end and avoid regressions.** Finish one-click
   launch/tune and error reporting.
2. **Safe onboarding/observe-only** ([#7](https://github.com/srhunt-cyber/ha-charm/issues/7))
   before adding working Apple TV/AVR rooms; preserve external YAML, native
   HA integrations, Alexa automations, and physical remote HDMI-CEC.
3. **Alexa voice pilot** ([#6](https://github.com/srhunt-cyber/ha-charm/issues/6))
   by preserving the existing ~95%-reliable Alexa Routines, Nabu Casa
   exposures, Echo voice-event routing and basement timing workaround.
   CHaRM should become an optional backend tune target for the existing
   router, not create parallel scripts or duplicate voice triggers.
4. **Apple TV hardware and multi-room testing** once safe enrollment exists,
   with source-switch/pause guard from
   [#2](https://github.com/srhunt-cyber/ha-charm/issues/2).
5. **Only later:** source-agnostic provider adapters such as YouTube TV,
   Xfinity and DIRECTV Stream (research
   [#5](https://github.com/srhunt-cyber/ha-charm/issues/5)). Keep the
   first release centered on Channels and avoid requiring subscriptions
   not available to the developer.

The first two steps are release-safety gates; Alexa testing may overlap
with the Bar Sony validation. Provider expansion is not a dependency of
voice integration: all invocations should use CHaRM's existing
`charm.tune`/`charm.watch` service API.

## Alexa Phase 1 scene inventory (v0.2.0a2, draft branch)

- [x] Build a pure, deterministic **global** favorite catalog with
  per-room channel hints; exclude ambiguous favorites.
- [x] Add a single opt-in **scene publisher** per CHaRM household;
  include six global voice control entities.
- [x] Activate scenes in **observe-only** mode with no TV action;
  emit `charm_alexa_intent_observed` for safe manual validation.
- [x] Document separate Nabu Casa exposure and Alexa Routines;
  preserve existing production voice scripts and assignments.
- [ ] Verify scene registration and Alexa discovery on real HA/iPhone.
- [ ] Read **current live** router YAML and validate Bar Echo source.
- [ ] Add Bar-only, exactly-one-command router→CHaRM adapter;
  test routing without changing Family/Media/Walkout.
- [ ] Add and hardware-test explicit non-toggle CHaRM Play and Pause.
- [ ] Consider expanding active routing to other rooms after guard tests.

See [Alexa Phase 1](ALEXA_PHASE1.md) and
[issue #6](https://github.com/srhunt-cyber/ha-charm/issues/6).

## Alexa Phase 1 — Echo-to-room configuration (v0.2.0a3)

- [x] Add per-room, multi-select **Alexa Devices voice-event**
  source assignment in Home Assistant CHaRM config/options GUI.
- [x] Verify registered source integration and correct
  `event.*_voice_event` format, reject duplicate assigned sources
  across all CHaRM rooms, allow several distinct Echos per TV.
- [x] Preserve saved mappings when a room reloads; allow GUI removal.
- [x] Keep the assignment **observe-only** until a tested router adapter
  can enforce fresh, unique Echo attribution and exactly-once commands.
- [ ] Validate on the user's actual HA with
  `event.office_echo_voice_event` → Bar; confirm persistence and UI.
- [ ] Perform Bar-only active voice routing pilot in a later build,
  leaving the existing working production Alexa paths intact.
