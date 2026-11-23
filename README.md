# CHaRM

**Channels Home Automation Remote Manager**

> **v0.2.0a3 — experimental.** Tested on one real Sony Android TV room
> for navigation/power, Channels HTTP live tuning, and ADB app launch.
> End-to-end CHaRM ADB launch, other hardware, and release testing remain incomplete.

CHaRM brings unified **Channels DVR** controls to **Apple TV**,
**external Android TV/Google TV streaming boxes**, and **Android/Google TV
built directly into smart TVs** (including Sony Bravia) already integrated
with Home Assistant, with optional AV receivers.

**Multiple TV rooms are supported from day one.** Install one integration,
then add a separate persistent CHaRM room entry for every TV. A single
responsive CHaRM sidebar panel discovers all rooms and displays the
appropriate control interface. No copied YAML remote dashboard required.

## Alpha features

- UI room onboarding and editable per-room configuration (add unlimited rooms).
- Choose from Apple TV, external Android TV box, or **smart TV with Channels
  built in**. Native Sony Bravia and Android TV Remote command profiles
  are available for integrated TV rooms.
- Use existing HA streamer `media_player`/`remote` entities and optional TV
  and AVR entities. Android built-in TVs can use an **optional separate
  Android Debug Bridge remote** for launching Channels when needed.
  CHaRM does not replace native integrations.
- HDMI-CEC-only rooms, with optional direct TV power control.
- Configurable cold-start HDMI/AVR settling delay and **post-tune HDMI/CEC
  playback watch** per room. Two paused observations trigger at most two
  spaced Play commands. Other rooms remain unaffected.
- Per-room **observed / inferred / hybrid** power models, with an opt-in rule
  for TVs whose state becomes `unavailable` when switched off.
- Apple TV and Android TV navigation, power, volume, transport and app selection.
- **Channels live tuning**: Apple tvOS deep links with per-room App Store
  `channels://` or TestFlight `channels-beta://` scheme (app playback confirmed,
  channel identity not exposed to HA) or Android client-local Channels HTTP
  API (confirms exact playing channel).
- One-button **Watch LIVE** (last live channel, then configured default),
  Channels Guide, editable per-room favorites, numeric keypad and per-room
  tuning status, all via one CHaRM sidebar page.
- Independent room locks for tuning and room-specific runtime status.
- Shared HA service API for integrations and automations.

## Install the experimental alpha

See **[Alpha installation and test plan](docs/ALPHA_INSTALL.md)**.
For Android smart TVs and external Android boxes, read the
**[Android TV setup and entity-role guide](docs/ANDROID_TV_SETUP.md)** first.
It explains the distinct Android TV Remote, Sony Bravia TV, and Android
Debug Bridge integrations, including how to authorize ADB and test app launch.
A [device-family compatibility guide](docs/ANDROID_TV_SETUP.md#which-tvs-and-streaming-devices-might-need-adb)
flags Sony Android TV, NVIDIA Shield, Chromecast/Google TV Streamer, Xiaomi,
and other Android TV models as possible ADB candidates. This depends on
app-launch software, not simply model age; test before enabling ADB.
Briefly, copy `custom_components/charm/` into the HA configuration, restart
HA, add CHaRM once **per room** from Settings → Devices & services, then open
**CHaRM** in the sidebar. All room controls appear automatically.

Example service call:

```yaml
action: charm.tune
data:
  room: guest_bedroom
  channel: "6073"
```

The important distinction between streamer platforms:

| Platform | Live tune | Verification |
|---|---|---|
| Apple TV | `channels://play/channel/<number>` | Channels playing, **exact channel unknown** |
| Android TV | Local Channels API on the configured **client IP**, port 57000 | Exact channel+playing twice |

Android client IP is *not* the DVR server IP. If Android's Channels API is
unavailable, power/navigation works, but live tune/Guide require configuring
the client IP and launching Channels at least once.

No Android monitoring bridge is required. Your local Channels app and native
HA streamer integrations must already be working.

## Alexa scenes — Phase 1, observe-only

**Alexa Phase 1 (v0.2.0a2+):** A room can opt in to publishing one **household-wide**
set of Home Assistant scenes for configured favorite channels plus six TV
controls (on/off, volume up/down, explicit play/pause intents). This
is an **observe-only developer pilot**: scene activation emits a diagnostic
`charm_alexa_intent_observed` event, **not** a TV command. It does not
change existing Alexa routines, Nabu Casa exposure, Echo routing, or
production automations. The Bar pilot will only dispatch live TV
commands after the existing router has an explicitly verified Bar Echo
mapping and a guarded CHaRM adapter.

**New in v0.2.0a3:** Every room's configuration screen has an optional
multi-select **Alexa: Echo devices assigned to this TV (voice events)**.
Choose the Echo voice-event entities exposed by Alexa Devices; an Echo
cannot be assigned to multiple CHaRM rooms. The assignment is persisted,
but **voice commands do not yet control TVs**. For the Bar pilot choose
`event.office_echo_voice_event` (Office Echo), not
`media_player.office_echo`.

See **[Alexa Phase 1: scene inventory, Echo assignment and safe tests](docs/ALEXA_PHASE1.md)**.

## Outside the initial alpha

- Physical remote button interception and reassignment; built-in Guide and
  number buttons remain dependent on manufacturer/OS/Channels Button Detector.
- Automatic import of channel lineup/favorites from a Channels DVR server.
- Active Alexa/Echo room routing, automatic sleep-idle cleanup, persistent last channel,
  MQTT companion telemetry, wizard-style CEC probing, install via Marketplace.
- Fully automated integration/hardware tests and a signed public release.

These are roadmap items, not promises of already functioning alpha features.

## Android TV and the optional companion

TiVo Stream 4K is an older **Android TV example**, not a separate platform.
The independent [Channels Android MQTT](https://github.com/srhunt-cyber/tivo-channels-mqtt)
companion publishes Android Channels playback and optional ADB/storage data.
It is **optional** and currently tested on TiVo Stream 4K. See
[companion documentation](docs/ANDROID_COMPANION.md).

## Roadmap and contribution

- [Architecture](docs/ARCHITECTURE.md)
- [Alpha installation and tests](docs/ALPHA_INSTALL.md)
- [Android TV / ADB setup and entity selection](docs/ANDROID_TV_SETUP.md)
- [Roadmap](docs/ROADMAP.md)

The alpha is being developed in a draft pull request. It must be tested on
two independently configured rooms before any production migration.
Your existing HA scripts and dashboards are not touched by this integration.

Unofficial community software, not affiliated with Channels DVR/Fancy Bits,
Apple, Google, TiVo or the Home Assistant project. MIT licensed.
