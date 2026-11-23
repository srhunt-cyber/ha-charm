# CHaRM alpha — installation and practical testing

> **Experimental development branch.** Back up your existing working
> Home Assistant scripts and custom integration directory. CHaRM can be
> installed alongside your existing TV setup; do not replace that setup
> until real multi-room testing is successful.

## Start with your hardware type

| Where Channels runs | Setup instructions |
| --- | --- |
| Apple TV connected to a television/AVR | Apple TV section below |
| External Android TV / Google TV box (including TiVo Stream 4K) | [Android TV and ADB guide](ANDROID_TV_SETUP.md) |
| **Channels installed directly on an Android/Google smart TV**, including Sony | **[Android TV and ADB guide](ANDROID_TV_SETUP.md)** |

The Android guide also includes a **TV and streaming-device compatibility
risk table** explaining why ADB may be needed after the August 2026 Google
Play Store app-launch change; there is no reliable model-year cutoff.
It explains how to test app launching before enabling ADB.

The Android guide explains how to distinguish **Android TV Remote**
(everyday navigation), **Android Debug Bridge** (optional app launcher),
and **Sony Bravia TV** (alternative Sony-native control integration).
All three can create entities called `remote.*`.

## Install CHaRM

1. Download the code from the development branch
   [feat/initial-integration-foundation](https://github.com/srhunt-cyber/ha-charm/tree/feat/initial-integration-foundation).
2. Copy only `custom_components/charm/` into
   `/config/custom_components/charm/` in Home Assistant. Replace prior
   alpha files if you are updating.
3. Restart Home Assistant. If the sidebar UI seems outdated, perform a
   hard refresh of the browser.
4. **Settings → Devices & services → Add integration → CHaRM**.
5. Give the room a name and choose where Channels runs. Select the
   corresponding Home Assistant playback media player, normal navigation
   remote and optional power/volume entities.
6. For an Android TV or box, enter the **Channels client IP**, *not* the
   DVR server IP. Add the optional **ADB app-launch remote** only if needed
   and only after confirming that entity can launch Channels.
7. Enter favorites one per line with the format `Name|number`, for example:
   ```text
   CBS|2.1
   NBC|5.1
   ESPN|9068
   ```
   These are examples, not a detected lineup.
8. Repeat **Add integration → CHaRM** for each additional room. All rooms
   appear in the **CHaRM** sidebar panel without hand-written dashboard YAML.

To edit a room later, go to **Settings → Devices & services → CHaRM → room
entry → Configure**.

## Apple TV rooms

Choose **Apple TV + television**, the Apple TV `media_player` and `remote`
from its HA integration, and an optional separate TV and AVR media player.

- The navigation profile uses standard Apple TV commands; **do not select
  Sony Bravia native just because the attached TV is made by Sony**.
- For tvOS Channels choose `channels` (App Store) or `channels-beta`
  (TestFlight).
- Leave Android client IP and ADB launcher blank.
- Leave HDMI source blank to preserve physical remote/HDMI-CEC switching
  unless explicitly configuring a known source. CHaRM does not need to
  continually force an AVR input.
- A per-room **cold-start HDMI settle delay** (0–20 sec) can help slow
  projector/AVR connections.
- A per-room **Apple TV post-tune playback watch** (0–30 sec) can detect
  a late pause after Sony/AVR/CEC handshake. It only tries Play when HA
  reports paused twice and limits retries; an intentional pause during
  that watch might be resumed. It is not yet proven safe for every AVR
  source-switching scenario.

tvOS deep links request a live channel, but HA can't reliably verify the
**exact** channel number from Apple TV playback state. CHaRM labels
that uncertainty explicitly. Physical remote HDMI-CEC behavior should
remain independent of CHaRM.

## Integrated Android/Google TV rooms

Choose **Smart TV with built-in Android / Google TV**. The television is
both display and streamer—**no HDMI input switching is required**.

- Normal navigation remote and playback media player come from the
  **Android TV Remote** integration, *or* both from the **Sony Bravia TV**
  integration if deliberately chosen.
- **Do not** pick a Sony Bravia navigation profile when the selected
  entities belong to the **Android TV Remote** integration.
- If Channels is already open, CHaRM can tune live via the client's
  local HTTP API (TCP 57000).
- If HA cannot foreground Channels, configure a **separate optional**
  Android Debug Bridge remote as the app launcher (details and YAML
  test in [Android TV guide](ANDROID_TV_SETUP.md)).
- TV state can default to the built-in playback media player; separate
  TV entity/HDMI source are left blank.
- App power and remote control do not require the separate MQTT companion.

## External Android box rooms

Select **Android / Google TV streaming box**, its HA Android TV Remote
media player and navigation remote, and optionally the physical TV and
AVR. Enter the Android **box's** IP for Channels. An optional ADB launcher
also applies if package app launching is unreliable. TiVo Stream 4K is
one Android TV example, not its own CHaRM platform.

## What the current alpha supports

| Feature | Implementation and caveat |
| --- | --- |
| Multiple rooms | Independent HA config entries, one CHaRM sidebar UI |
| Remote power, arrows, Home, volume | Routes to the selected HA device entities |
| Live channel tuning — Android | Channels client API verifies actual channel twice |
| Live channel tuning — Apple TV | tvOS deep link; confirms app playback, not exact channel |
| Android foreground app launching | Optional HA Android Debug Bridge remote/media player, using a known package launch command |
| Guide, favorites, channel keypad | Per-room actions; Guide requires platform-specific control |
| Power-state quality | Observed, inferred or hybrid, clearly labeled |
| Audio source / HDMI | Optional configuration, preserves existing CEC when left blank |
| Now-playing telemetry panel | **Not yet implemented**; Android API can supply title, channel, episode and artwork without MQTT |
| Storage watchdog, Button Detector recovery | Not included; optional Channels Android MQTT companion still handles this separately |
| Automatic physical remote interception | Not provided by CHaRM |

## Multi-room alpha validation

Test at least **one Apple TV** and **one Android TV** room, and ideally an
integrated Android smart TV as a third. Confirm room isolation, app launch,
Guide, favorites, volume, power state, and that an AVR source change made
with a physical remote is not unexpectedly overridden. Test with TV on,
off, and with Channels backgrounded; verify observed channel versus screen
output. Restart HA and confirm room configuration persists.

We have **successfully tested** an integrated Sony Android TV's CHaRM
power and channel tuning (when Channels was foreground), its Channels
local HTTP API, and manual app launching via ADB, including through
Home Assistant's ADB remote entity. **End-to-end CHaRM app launch followed
by live tuning from the Home screen remains to be tested** on the updated
branch. CI covers syntax and offline mocked tests; full HA/hardware
regression coverage is still required before production release.

For the precise Bar Sony entities and ADB action tests, use
[Android TV setup — tested example](ANDROID_TV_SETUP.md#6-tested-example-bar-sony-xbr-49x800h).
Old exploratory attempts are preserved in
[historical alpha field notes](ALPHA_FIELD_NOTES.md); do not follow their
superseded commands.

## Problems and fixes

- **No CHaRM integration:** confirm folder name
  `/config/custom_components/charm`, restart, and check HA logs.
- **New options or dashboard labels don't appear:** replace the full
  development folder, restart HA, and hard-refresh.
- **Android package launch returns a `market://launch` error:** use
  optional ADB and the [Android setup guide](ANDROID_TV_SETUP.md).
- **Android Channels API refused:** check the *client* IP/port 57000,
  open Channels once, and test `/api/status`.
- **ADB can launch from Linux but HA cannot connect:** authorize HA
  separately, disconnect only that TV from the old ADB client if needed.
- **CHaRM thread-safety errors from `remote.py`:** older alpha builds
  lack the HA event-loop callback fix. Replace the integration folder.
- **Apple TV pauses after AVR handshake:** try the optional per-room
  post-tune playback watch only during a controlled test and verify
  that physical remote/CEC input switching still works.

**Reference:** Home Assistant
[Android TV Remote](https://www.home-assistant.io/integrations/androidtv_remote/),
[Android Debug Bridge](https://www.home-assistant.io/integrations/androidtv/),
and [Sony Bravia TV](https://www.home-assistant.io/integrations/braviatv/).

Unofficial community software, not affiliated with Home Assistant, Channels,
Apple, Google, Sony or TiVo.


## Current Sony Bar alpha checks (navigation / Guide / keypad)

The experimental build includes three targeted improvements in response
to real Sony XBR-49X800H reports:

- A new optional, **per-room ADB navigation** checkbox for remotes where
  the ordinary Android TV Remote arrow/OK key commands don't work.
- Android Guide first foregrounds Channels (using ADB when configured);
  the HTTP Guide navigation command alone may act in the background.
- On Android, the numeric keypad automatically tunes short OTA majors
  after a 3-second pause, e.g. `32` or `32.` → `32.1`. Exact integer
  favorites take priority for the no-dot input; longer cable numbers
  still need explicit Tune LIVE or Enter.

Test the underlying remotes with direct Home Assistant actions before
enabling ADB navigation. Full commands and caveats are in
[Android TV setup — Navigation, Guide and keypad](ANDROID_TV_SETUP.md#navigation-guide-and-keypad-alpha-tests).

### Config warning: `KEYCODE_DOWN` on navigation
The normal Android TV Remote and the separate Android Debug Bridge
integrations both create `remote.*` entities. `Enum RemoteKeyCode
has no value defined for name KEYCODE_DOWN` usually indicates that the
ADB navigation action was accidentally sent to the normal Android TV
Remote. Newer CHaRM checks the ADB entity's Home Assistant registry
platform and sends explicit Android numeric keycodes. Confirm the field
selection by owning integration; see
[Android TV setup troubleshooting](ANDROID_TV_SETUP.md#troubleshooting-remotekeycode-keycode_down-from-charmsend_key).

### Auto-selecting ADB navigation when keycodes fail

The latest alpha tries the normal Android TV Remote first. If a known
remote-keycode error occurs, and the optional separate ADB launcher is
configured, CHaRM retries through ADB. When Home Assistant accepts
the retry, it saves the **Use ADB for navigation** checkbox for that
room automatically. If the remote silently ignores commands while
reporting success, it cannot be detected safely; manually enable
the checkbox instead. ADB and MQTT are not prerequisites for Apple TV.
See [Android setup](ANDROID_TV_SETUP.md#automatic-adb-navigation-selection).

## iPhone / narrow-screen dashboard navigation

The CHaRM panel now places the **Home Assistant navigation (☰)** button
at the **top left** on iPhone-sized layouts, beside a compact **CHaRM**
heading. Tap it to open Home Assistant's sidebar, then choose
**Overview** or another dashboard. The **Rooms ⚙** button is now
separate at the **top right**, with a full-sized **Manage rooms** label
on desktop. The Rooms button opens the CHaRM integration's own
configuration page rather than the full integrations directory.

The mobile header uses a single, non-wrapping row with accessible
44-pixel minimum tap targets and hides the long alpha subtitle only
on narrow layouts. The existing TV room selector, remote controls,
tuning behavior and Alexa automations are unchanged.

**On-device check:** Open CHaRM from the Home Assistant iOS app in
portrait and landscape. Verify the ☰ navigation button is left,
CHaRM title stays centered between controls, Rooms ⚙ is right,
Overview can be selected from the HA navigation, and Rooms ⚙
opens CHaRM's configuration entries. Confirm desktop header unchanged.
If iOS still shows an old header, refresh/reload the app's frontend
asset after installing the new development branch. Hardware layout
validation is still pending.

## Alexa Phase 1 publisher (v0.2.0a2)

This build includes an **opt-in, observe-only** scene inventory for one
global favorite per name plus six TV controls; it does not change
existing Alexa behavior. To test safely, enable **Create household
Alexa scenes (observe-only pilot)** on the Bar room only,
find the created `scene.*` entities, and activate one while
listening for the `charm_alexa_intent_observed` event. No
TV should change. Do not replace existing production Alexa Routines.
See [Alexa Phase 1](ALEXA_PHASE1.md) for full setup, caveats, and
the required Bar Echo router validation before live voice control.

## Alexa Echo-to-room selection (v0.2.0a3)

The existing CHaRM **Configure** screen now includes
**Alexa: Echo devices assigned to this TV (voice events)** — a
multi-select listing Alexa Devices `event.*_voice_event` entities.
Choose **Office Echo Voice event** in the **Bar** room to save
`event.office_echo_voice_event`. One Echo can be assigned to
one room only; multiple distinct Echos may point to one room.
The persisted mapping is **observe-only** in this alpha:
it does not invoke TV actions or replace the production Alexa router.
The global **Create household Alexa scenes (observe-only pilot)**
checkbox is an independent setting and remains off by default.
See [Alexa Phase 1](ALEXA_PHASE1.md#assign-echo-sources-in-the-charm-gui-v020a3).
