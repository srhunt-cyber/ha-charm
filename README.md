# CHaRM

**Channels Home Automation Remote Manager**

> **v0.2.0a16 — experimental.** Tested on one real Sony Android TV room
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

## No-Routine-edit Alexa migration bridge (v0.2.0a8)

CHaRM registers the `charm.legacy_voice` action. Temporary YAML wrappers
can preserve all existing `script.alexa_tv_*` entity IDs and Nabu Casa
friendly names while forwarding commands to CHaRM's **single existing**
Echo-aware router. No duplicate router or manual Alexa Routine edits are
needed. The routine-triggered script and native CHaRM scenes are separate
entry points into the **same** voice router.

The wrapper supplies the legacy channel as fallback. A room's CHaRM
favorite with the same name can override that value. Scripts whose
historical channel is unknown can send only a favorite name; CHaRM
fails closed if that favorite is absent from the selected room.

See [Alexa migration with existing routines](docs/ALEXA_MIGRATION.md).
Do not delete other packages whose TiVo and whole-house TV services are
still used by automations or dashboards.

## Alexa source Echo diagnostic (v0.2.0a6)

When a voice Routine activates a CHaRM scene but the router logs
`no_echo`, CHaRM now logs an `observed_echo_states` snapshot with
the configured Echo's timestamp relative to scene activation and a
reason (missing event, outside the five-second lookback, missing from the
Alexa Devices registry, or already consumed). No speech text is logged.
The normal eight-second correlation deadline and all fail-closed routing
safeguards remain unchanged. An Alexa app manual Routine run is not
equivalent to a spoken Echo command. The first live Bar pilot should be
spoken into the Office Echo.

## Whole-house TV status in the room list (v0.2.0a16)

The CHaRM left-hand room list now shows **ON / OFF / UNKNOWN** alongside
each room name, and a separate one-line **Now playing** label. Metadata
comes from Home Assistant's already-loaded entities; CHaRM does not send
new hardware commands or constantly poll each device itself.

- **Apple TV:** Use the configured Apple TV media_player's current app,
  media title, series/channel title and artist when available.
- **Android / built-in Sony:** Read the configured streamer media_player
  and Android TV Remote current_activity; use a configured Android Debug
  Bridge **media_player** as a supplemental metadata source when one is
  selected. An ADB `remote.*` remains a launcher and does not publish
  playback title.
- **TiVo running Channels:** If the TiVo is displaying Channels, enhance
  the app label with the existing `sensor.<room-id>_tivo_mqtt_playback`
  sensor's verified playback, channel/station and program title.
  Also recognizes a first-word room ID for names such as "Master Bedroom"
  mapping to the "master" bridge device. If the MQTT bridge is absent,
  expired, or unavailable, show whatever reliable app/media information
  remains; do not guess a program.
- **Physical TV off:** Never show a stale TiVo program as currently playing
  simply because Channels continues buffering while the LG/Sony panel is
  powered down. Use CHaRM's existing room power policy; UNKNOWN is never
  silently represented as ON.

Long titles scroll *horizontally inside that room's sidebar button*, so
the sidebar remains compact rather than wrapping to many lines. Hover
over the line to see the full text via a tooltip. Users who prefer
reduced motion get static text; the display remains one line.

The status updates through the existing HA state subscription and 3s
room-list refresh. No per-room configuration changes or old YAML needed.
See `tests/test_room_status.mjs` for TV-off buffering, Apple/ADB/TiVo
metadata, app precedence, and overflow scrolling regressions.

## Pre-filled room favorites from the existing household (v0.2.0a15)

When adding a CHaRM room, its editable **Favorite channels** field is
pre-filled with the union of favorites already saved in other CHaRM rooms
(including the latest per-room Configure/options changes). Each existing
room is an independent source; rooms do **not** have to be loaded or
online. The saved lists are not modified, and the user can edit or
remove any suggested lines before saving a new room.

If a CHaRM room already exists **without saved favorites**, opening its
Configure form also suggests favorites from *other* rooms. Existing
custom lists are preserved. If a user explicitly saves an empty list
to opt out, later Configure visits respect that choice.

To avoid bad channel mappings, the suggestions preserve first appearance
order, use the standard `Name|number` syntax, deduplicate by channel,
skip any favorite label that has conflicting channel numbers across
rooms, and cap the result at the normal 100-favorite limit. A
conflicted channel is not silently guessed for a new room.

This seeds a room's **dashboard presets only**. Existing independent
room favorites and the global Alexa favorites catalog continue to
work unchanged. Creating another room doesn't retroactively rewrite
existing ones.

For Family Room now: install v0.2.0a15 and restart Home Assistant Core.
If the Family Room entry is not yet created, open Add Integration
to see the suggested favorites. If already added with no favorites,
open that room's Configure form. No old YAML is required.

## TiVo remapped Home versus Android circle Home (v0.2.0a14)

Physical TiVo Stream 4K remotes have distinct concepts: the remapped TiVo
button (Channels Button Detector, normally opens Channels Library), and
the round Android system Home key (goes to the TiVo launcher). HA's generic
`remote.send_command HOME` sends **Android system Home**, not the
remapped TiVo button. Pressing old CHaRM Home during a guide issue therefore
left Channels, unexpectedly landing in Android's launcher.

CHaRM now displays two distinct buttons for external Android rooms:
- **CH Home** in the D-pad navigation cluster, wired to
  `charm.channels_home`. It uses Channels client API
  `POST /api/navigate/Library` (port 57000) after verifying Channels is
  foreground. This is the intended in-app equivalent of the remapped
  TiVo button.
- **○ Android Home**, wired to the existing native
  `charm.send_key` `home`, which opens Android's home screen.

The existing `Guide` action remains `POST /api/navigate/Guide`;
`Back` remains a genuine native remote back key. Apple and built-in
Android rooms keep their current Home key behavior. A native
`charm.channels_home` action is separately available to HA automations.

**Limit:** If Channels itself is truly hung, its local navigation API may
also stop responding. This new button is a direct in-app navigation path,
not a guaranteed force-restart. Do not silently force-stop Channels
during playback or guide navigation; report errors for hardware testing.

## Kitchen TiVo Channels Beta foreground timeout (v0.2.0a13)

On the first Kitchen test after a cold LG wake, CHaRM correctly declined to
tune because `remote.kitchen4k_tivo` reported
`com.google.android.tvlauncher`, not the expected
`com.getchannels.dvr.app.beta`. The older YAML had allowed **10 seconds**
for TiVo's `current_activity` to switch; CHaRM v0.2.0a12 allowed only
**about 4.25 seconds** before rejecting the launch.

The foreground verification window is now ~13 seconds, without adding any
mandatory delay when Android reports Channels promptly. The same proven
`remote.turn_on(activity=com.getchannels.dvr.app.beta)` action is used,
and CHaRM still refuses to send blind live tuning commands while the TV
continues to report its launcher.

If foreground verification fails after the longer window, the error now
identifies the precise `remote.*` and `media_player.*` entities, their
reported foreground/activity attributes, and whether they disagree.
This distinguishes slow Home Assistant state updates from a failed launch
or an incorrectly selected duplicate TiVo media player. Do not confuse
TiVo Home Assistant media_player duplicates with the physical LG webOS TV.

For isolated hardware diagnosis, use HA Developer Tools → Actions:
`remote.turn_on` with entity `remote.kitchen4k_tivo` and activity
`com.getchannels.dvr.app.beta`. Check whether the LG physically shows
Channels Beta and whether Developer Tools → States subsequently updates
`remote.kitchen4k_tivo` `current_activity` to that package. This is
a control-only app launch test; it does not tune any live channel.

## Multi-room startup and reload fix (v0.2.0a12)

Home Assistant can initialize multiple CHaRM room config entries concurrently.
In v0.2.0a11 and earlier, every room attempted to register the same web
panel static URL `/charm_static/charm-panel.js`. When room setup overlapped,
aiohttp rejected the second GET route with
`RuntimeError: Added route will never be executed, method GET is already registered`.
That room's CHaRM entry then failed setup, often noticed with Kitchen
after restarting HA. **This was not an LG or TiVo connection failure.**

In v0.2.0a12, web panel registration belongs to `async_setup`, once
per Home Assistant process, before TV entries are initialized; individual
rooms never register it. A lock protects against accidental overlapping
calls, and the static URL is tracked separately from the sidebar panel so
a partial panel setup cannot trigger a duplicate static route on retry.
Regression tests cover ten concurrent registrations and partial failures.

**Recovery:** Install v0.2.0a12, restart Home Assistant, verify the
existing Kitchen CHaRM entry loads. No re-add or per-room configuration
changes should be needed. If the Kitchen physical LG itself remains
`unavailable`, that is a separate TV power/network issue handled by
the Kitchen CEC cold-wake option.

## LG Kitchen cold wake through TiVo HDMI-CEC (v0.2.0a11)

The old Kitchen TV package could not reliably wake the LG webOS TV
through `media_player.turn_on` when its state was `unavailable`. Its
proven cold-wake path was:
`remote.turn_off(remote.kitchen4k_tivo)` → wait 2 seconds →
`remote.turn_on(remote.kitchen4k_tivo)` → wait up to 15 seconds for
the LG television to report powered on. The TiVo's HDMI-CEC power
transition wakes the LG indirectly.

CHaRM now supports this as a **per-room, opt-in** checkbox:
**Cold TV: wake using streaming box HDMI-CEC (TiVo)**. Use only for an
external Android streaming box configured with a separate physical TV
state entity. When the TV already reports on, CHaRM uses the normal
path; the off/wait/on sequence is not sent. Without the checkbox,
all existing rooms retain the original power behavior.

Kitchen setup: streamer remote `remote.kitchen4k_tivo`,
physical LG `media_player.lg_webos_tv_43un7300aud`,
**Treat unavailable TV as off = on**, and **Cold TV: wake using
streaming box HDMI-CEC = on**. Keep the actual Channels client IP
`192.168.1.145` and app ID `com.getchannels.dvr.app.beta`.
The checkbox requires saving the Kitchen room options; no old package
YAML is needed. Saving CHaRM room options reloads just that room.

Unlike the legacy `wait_template` with `continue_on_timeout`,
CHaRM reports an error when the LG is still off or unavailable after
15 seconds rather than silently declaring power-on successful.
If the LG physically wakes but its Home Assistant state stays stale,
this will surface as a verification gap to investigate on hardware.
No other TV receives this CEC pulse.

## Independent TV favorites, household-wide Alexa union (v0.2.0a10)

Each room's native CHaRM dashboard displays **only its own configured
favorites**. The single Alexa scene publisher gathers the **union of favorite
names across all CHaRM rooms**, creating one household scene per name.
This publisher is not a "master" TV or a source of channel numbers.

If a favorite exists anywhere and has **the same channel number wherever
configured**, the scene can tune that number from *any mapped Echo*, even in
rooms where the favorite is not displayed. E.g. add
`Food Network|6102` to Media Room only: Bar, Family Room, Guest and
other rooms can still voice-tune 6102. CHaRM does not add Food Network
to those other room dashboards.

If the *same name* has **different channel numbers**, explicit room
mappings take precedence. A room with no mapping has no safe universal
fallback and CHaRM declines to guess. This avoids treating the scene
publisher (Bar) as a privileged source of channel numbers.

The old-script Alexa migration bridge (`charm.legacy_voice`) uses the
same household fallback for aliases that have no historical channel
number (such as Food Network). Existing aliases with a historical
channel retain that fallback, with per-room overrides where configured.

New scenes appear in Home Assistant when the publisher refreshes.
Actual Alexa discovery still requires exposing those HA scenes
through your Alexa/Home Assistant Cloud setup and syncing devices
as needed. This feature doesn't rewrite Alexa Routines automatically.

## Apple TV warm-tune and remote usability refinements (v0.2.0a9)

Basement Media room testing identified three issues in v0.2.0a8:
- **Warm channel changes:** CHaRM stopped Channels, waited for Apple TV to
  report stopped/paused, and then sent a new deep link. On a confirmed
  *already-playing Channels* session, it now goes straight to the requested
  live-channel deep link and skips redundant power/CEC and app re-selection.
  Cold-start stop/deep-link logic and paused-playback recovery remain.
- **Channel surfing lockout:** verification can take tens of seconds, but a
  newer tune now cancels the previous per-room monitor, waits for its
  lock to release, then sends the latest channel request. Old results do not
  overwrite the last successful tune. The native panel keeps favorite and
  number-tune controls available while that monitor runs and does not
  surface obsolete cancellation errors.
- **Apple TV app picker:** a native select popup was replaced by a persistent
  scrolling app list sourced from the Apple TV's actual `source_list`. It
  preserves scroll position across frequent HA updates; a separate
  no-sources explanation appears if the integration has not supplied apps.
  The panel now shows Apple-specific keypad instructions.
- **Configuration UX:** simpler labels distinguish streaming player,
  playback remote, physical TV power and sound/AVR volume, with clearer
  choices for Standard vs Sony-native keys and the power mode.

**Live hardware acceptance remains required.** Watch for whether a direct
Channels deep link still launches paused in the Media Room; if so, collect
Apple TV media_player state around the tune. Do not increase the HDMI
pause guard simply because playback pauses without an HDMI handshake.

## TiVo Channels Beta activity launching (v0.2.0a8)

On an external Android TV streaming box such as **TiVo Stream 4K**,
configure the per-room Channels app ID as `com.getchannels.dvr.app.beta`
when using Channels Beta. CHaRM can launch that app through the existing
Android TV Remote `remote.turn_on(activity=...)` mechanism used by the
previous working TiVo scripts. It verifies the reported foreground app
before using the Channels client HTTP live-play endpoint or Guide.
The optional ADB launcher also honors the configured safe Channels package
ID rather than always launching the stable app. No ADB integration is
required *if the TiVo remote's activity launcher works*. This is
mock-tested but must be verified on the actual Kitchen, Master and Florence
devices after installation.

For a full retirement of legacy TV packages, use the
[CHaRM-only cutover procedure](docs/ALEXA_MIGRATION.md#permanent-charm-only-cutover).
The old dashboard and its scripts are *not* dependencies of CHaRM.

## Android Channels cold-start recovery (v0.2.0a5)

After a long idle period, the Android/Fire TV Channels app can show an
incompletely populated guide while the client is still initializing.
Its local HTTP API may already answer status requests without being ready
to honor the first live-channel request. CHaRM now detects a cold/long-idle
Android session and allows up to **95 seconds**, with at most **six** spaced,
verified live-tune attempts. CHaRM reports cold-start progress in the room
status. A responsive app tunes immediately; recently active Android clients
retain the original **two-attempt** fast path. Apple TV behavior is unchanged.

## Alexa scene catalog and Echo assignment

One household-wide set of CHaRM scenes is generated from room favorites
and TV commands, with stable `CHaRM ...` names for Alexa discovery.
Scenes are **observe-only by default** and do not affect existing Alexa
Routines, Cloud exposure, or the legacy voice router.

Assign one or more `event.*_voice_event` entities to a TV room in the GUI.
One Echo cannot be assigned to multiple CHaRM rooms. A selected mapping
persists across restart, but alone does **not** enable live control.

See [Phase 1: scene inventory and Echo assignment](docs/ALEXA_PHASE1.md).
Phase 2 requires separate per-room live-control opt-in as described below.

## Alexa Phase 2 — opt-in Bar-only pilot (v0.2.0a4)

CHaRM now publishes **21 global control scenes** (including the six stable
original scene identities) and **one global scene per configured favorite**.
No hand-written scene YAML is needed. Existing Alexa Routines, legacy
script IDs, names, and Cloud exposure remain untouched.

Scenes remain observe-only **until a specific CHaRM room enables**
**Alexa: Enable live voice control for this TV** in its configuration.
A room also needs one or more Alexa Devices `event.*_voice_event` selections.
For the initial pilot **only enable Bar**, with
`event.office_echo_voice_event`.

Live voice scene activation enqueues a background room-attribution request:
the eight-second deadline, five-second event lookback, serialized queue,
duplicate consumption, and competing-Echo rejection follow the November 21
working YAML router. Events are correlated from the Alexa Devices integration;
Alexa scenes do not supply the spoken Echo identity on their own. A successful
match dispatches **one** room-specific CHaRM action, not the legacy script
router. CHaRM-owned consumed signatures are persisted independently, so
they do not modify the production Alexa router helper.

Voice **TV On** resumes the last successfully tuned live channel (now
persisted across HA restarts) or the room's configured default. Explicit
Play/Pause are **not toggles**. Channels streaming/HDMI retry behavior is
owned by the existing CHaRM room/channel adapter, not replicated in a new
Alexa script.

Additional scenes for Guide, mute, channels, transport, navigation, Netflix,
and Prime Video are also generated. Hardware support for individual actions
varies by room/provider.

For setup and diagnostic events, see
**[Alexa Phase 2 pilot guide](docs/ALEXA_PHASE2.md)**. This is a development
pilot, not a verified replacement for production Family/Media/Walkout scripts.
Keep those existing Alexa Routines and scripts in place.

## Outside the initial alpha

- Physical remote button interception and reassignment; built-in Guide and
  number buttons remain dependent on manufacturer/OS/Channels Button Detector.
- Automatic import of channel lineup/favorites from a Channels DVR server.
- Broad live Alexa migration of existing production Apple TV rooms, automatic sleep-idle cleanup,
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
