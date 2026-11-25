# CHaRM alpha early field notes (historical)

This is a preserved, chronological record of early testing, including outdated
attempts and commands. **Do not use this page as the current setup procedure.**
Use [Alpha install](ALPHA_INSTALL.md) and [Android TV setup](ANDROID_TV_SETUP.md)
instead.

---

# CHaRM alpha: multi-room installation and testing

**Experimental build**. Do not install over working custom TV scripts or use
for mission-critical control. CHaRM runs alongside existing automations.

## Requirements

- Home Assistant Core 2026.11 (target; actual in-HA installation not yet verified)
- Existing, working Apple TV **or** Android TV integration with a media_player
  and remote entity for each streamer.
- External streamer rooms: TV and streamer HDMI-CEC configured if using CEC.
- Built-in Android/Google TV rooms: **no HDMI streamer or CEC required**.
  Pair the TV via Sony Bravia TV and/or Android TV Remote integration. Both
  expose a remote and media-player entity, but their remote key vocabularies
  differ.
- Optional working native TV integration for observed TV power and TV volume.
- Channels app installed and linked to your Channels environment.
- Android clients: client IP on a private LAN and its Channels HTTP API enabled
  (port 57000; launch Channels at least once). **Not** your DVR server IP.

## Install the draft branch manually

1. Download the source from the draft branch.
2. Copy just `custom_components/charm/` into HA's `/config/custom_components/charm/`.
3. Restart Home Assistant.
4. Settings → Devices & services → Add Integration → CHaRM.
5. Add room 1 by selecting its streamer type, media player, remote, optionally
   a TV and AVR, and power-state mode. Enter favorites as Name|number lines.
6. Repeat **Add Integration → CHaRM** for room 2, room 3, and beyond.
   Each room is its own persistent HA config entry.
7. Open the new **CHaRM** item in the HA sidebar. It dynamically lists every
   room, with remote, power, Guide, favorites and numeric keypad.
8. To edit settings later, open the room's CHaRM entry → Configure.

No custom dashboard YAML or companion MQTT service is required.

## Example rooms (use *your* entity names)

- Apple TV + Sony Bravia: choose streamer media_player and remote;
  select Sony TV media_player for observed/hybrid power; choose Sony TV
  media_player for volume.
- **Built-in Sony Android/Google TV:** set arrangement to **Built-in Android
  / Google TV**, choose the **same physical TV** as the playback media player
  and the Sony Bravia `remote` entity. Choose **Sony Bravia** remote command
  profile. Leave separate TV entity and HDMI source empty. Enter the **TV's
  own private LAN IP** as the Channels client IP. Install/open Channels on
  the TV and verify `http://TV_IP:57000/api/status` is reachable from HA.
  Select the TV as audio output or choose an AVR media_player if connected.
  If you use the **Android TV Remote** integration instead, select its
  media-player/remote entities and Android TV command profile.
- Android TV box + LG: choose Android media_player and remote; enter the
  **Android client** IP for Channels API; if LG becomes `unavailable` when
  off, optionally enable **Unavailable TV means off** for that room.

### Favorites

In a room's configuration enter, for example:

```text
CBS|2.1
FOX News|6073
ESPN|9068
```

These are examples only. Every household defines its own lineup.

## Alpha scope and verification

| Feature | Alpha behavior |
| --- | --- |
| Multiple rooms | Independent config entries, dynamic room selector |
| Built-in Android/Google TV | TV itself is playback device + power-state source; no external streamer |
| Sony Bravia native remote | Model-dependent Up/Confirm/Return etc., selected remote profile |
| Apple TV remote | Existing HA remote, via key mapping |
| Android TV remote | Existing HA remote, via key mapping |
| HDMI-CEC | Dependent on streamer + TV settings |
| Per-room HDMI/AVR settle | Configurable 0–20 seconds, only on cold/unknown startup |
| Apple TV paused after tune | Observe two consecutive paused states; at most two Play attempts with 6-second cooldown |
| Late Apple TV pause after HDMI/CEC audio switch | Optional per-room 0–30 s post-tune guard; success waits until the watch period ends |
| Known / inferred / hybrid TV power | Per-room policy |
| Volume | Select TV or AVR media player |
| Favorite channels | Per-room editable name/number pairs |
| Watch LIVE | Last successful tune in this session, or configured default |
| Numeric keypad | Decimal entry + Tune |
| Apple TV live tune | Per-room stable/TestFlight scheme; confirm Channels playback, not exact channel |
| Android TV live tune | Channels client HTTP API; verify exact playing channel twice |
| Guide | tvOS deep link or Android client API |
| App launch | Streamer-reported source list |
| Alexa routing | Not yet integrated; existing Alexa automations remain separate |
| Companion MQTT | Optional future adapter, **not required** |
| Automatic retry | Two bounded attempts; no unbounded repeats |
| Last channel | Runtime memory only in alpha; does not survive HA restart |

**Crucial:** Apple TV state cannot conclusively identify which live channel
played. CHaRM labels this as `playback_confirmed_channel_unverified` and
never claims exact-channel verification. Android's API *can* supply the
actual channel number. No generic Android tune is claimed when API is
unavailable; remote navigation still works.

The TiVo Stream 4K is merely one Android TV device, not its own platform.
The standalone [Channels Android MQTT](https://github.com/srhunt-cyber/tivo-channels-mqtt)
companion is optional.

## Test plan (test with two rooms from day one)

**Built-in Sony TV addition:** configure a third room as integrated Android TV
and select the Sony native media player + Sony remote. Confirm TV power is
issued just once, that CHaRM does not switch to an HDMI input, Channels opens
on the TV, and channel selection is verified against the TV-local client API.
Verify the Sony remote's **Up**, **Confirm**, **Return**, and **Home** key mapping.
Do not assume all Sony models support every media/channel key.

1. Install with **one** Apple TV room and **one** Android TV room, each using
   different TV power and audio entities.
2. Turn room 1 on and verify room 2 is unaffected.
3. Tune a live channel on room 1, then tune a different channel on room 2.
4. Verify Guide opens in both; check Android shows exact-channel success and
   Apple TV explicitly labels verification limits.
5. Toggle source and volume in room 1; confirm room 2 remains untouched.
6. Add a third room; it should show in CHaRM without editing frontend files.
7. Edit favorites on one room and confirm the other room's list is unchanged.
8. Disable TV control and use CEC-only in a test room. Verify inferred status
   is labeled accurately; do not confuse remote connected status with TV on.
9. Restart HA; all room definitions survive, while inferred runtime state and
   last-tuned channel reset to unknown.
10. Test removing one room; other room controls must still operate.

### Troubleshooting

- CHaRM absent from integrations: confirm folder name `charm`, manifest and HA logs.
- CHaRM sidebar missing: restart HA; check static path and panel registration log.
- TV doesn't power on: enable CEC, or choose a TV control entity.
- Android Guide/tuning disabled: enter the client's IP and launch Channels once.
  For a built-in smart TV, use the TV's IP, **not** a DVR server or separate box.
- Sony Bravia command fails: the Bravia remote has model-specific IRCC button
  names; compare supported command list in HA diagnostics and adjust the
  remote profile. Do not use Android `DPAD_UP` command names on a native
  Sony Bravia remote.
- Apple TV fails tune: select **channels** for the App Store app or
  **channels-beta** for the TestFlight app under room settings; examine app state and
  the deep-link support of the installed Channels version.
- Apple TV opens Channels **paused** on a room with an AVR/fiber HDMI chain:
  start with the room's **Apple TV post-tune handshake watch** at 20 seconds.
  This watches AFTER playing begins, so it can catch a late Sony/AVR
  external-audio switch that momentarily blanks the TV and pauses Channels.
  CHaRM requires two observations of paused playback and will send at most
  two Play commands with a six-second cooldown. It does not repeatedly retune.
  Only also add a cold-start **HDMI/AVR settle delay** (e.g. 5 s) if tuning
  happens before the display path is ready.
  This cannot prove which channel or whether the TV has synchronized.
  Compare a cold start against a tune after TV/AVR are fully on.
  The guard runs only during a new tune, not continuously. An intentional
  pause during the startup watch may be resumed; set watch=0 for rooms
  without this hardware behavior.
- After a problematic tune, note whether the HA Apple TV media_player shows
  `paused` versus `playing`. A stale HA state and a genuinely paused
  Channels picture need different fixes.
- Remote Home/Guide/numeric *physical buttons* depend on device OS and
  accessibility app—not intercepted by CHaRM automatically.

## Development checks

CI runs Python syntax compilation, JSON/YAML parsing, pure power/favorites/
keymap unit tests and frontend JavaScript syntax. Integration-level tests with
real Home Assistant services are **still required** before recommending a
production install or Marketplace release.

## First hardware report — Bar Sony XBR-49X800H (alpha)

- CHaRM installed and room configured successfully.
- The built-in CHaRM dashboard loads. Sony Bravia TV ON/OFF works.
- The Channels tune action could not reach `192.168.1.229:57000`;
  the TCP connection failed before any `stop` command was received.
- The 'Open Channels' button did not visibly launch the app.
- The D-pad was misaligned (initial grid CSS bug). Fixed in development
  branch; use exact grid-area positions for Up / Left OK Right / Down.
- The alpha now checks the Android Channels API with read-only GET status
  before sending any playback-altering command, with short startup retries.
- Errors from the TV app API are now actionable instead of nested HTTP stack
  traces, and dashboard polling no longer clears them immediately.

**On the actual Bar TV:** Open Channels manually from Sony Home first,
verify it is installed, then try `http://192.168.1.229:57000/api/status`
from a device on the same LAN. An HTTP connection refusal means there is
no reachable Channels client API on that IP/port at that moment. TV power
working independently does not prove Channels is installed or that its API
listener is enabled on that device.

For Sony native integration app launching, use HA media player → Browse
Media → Applications to locate the actual installed app title/URI. The
optional CHaRM 'Channels app name / activity' field can specify that app
label instead of the default `Channels`. The Sony integration supports
`media_player.play_media` with `media_content_type: app`.

No generic D-pad-based blind channel tuning is added when the Channels API
is unavailable; it could silently open recordings or the wrong channel.

## Actual Sony Bar app identification (follow-up)

A Home Assistant media-player screenshot reports the Android foreground app
as `com.getchannels.dvr.app` and the launcher as
`com.google.android.tvlauncher`, but Browse media → Applications is empty.
That **does not** establish that Channels isn't installed. These app IDs
strongly suggest the Android TV Remote media player, which reports foreground
package IDs; the Sony Bravia native integration does not provide app playback
details. Confirm each selected entity's Integration in HA before changing
the room's **Remote control integration** profile.

CHaRM now uses a per-profile app launcher:
- Android TV Remote profile: `media_player.play_media` with type `app`
  and default ID `com.getchannels.dvr.app`.
- Native Sony Bravia profile: `media_player.play_media` with type `app`
  and default title `Channels`.
- A configured `Channels app name / activity` overrides either default.

**Do not assume the API is working just because HA reports an app ID.**
With Channels actually visible on the Sony, test
`http://192.168.1.229:57000/api/status` from a device on the home LAN.
An unreachable API remains a separate live-tune blocker.

HA's Android TV Remote documentation notes that app-package launches can
fail on some Google Play Store versions. If `play_media` doesn't open
Channels, first test the package ID directly in Developer Tools → Actions;
the alternate `remote.turn_on` with `activity` may be tested separately.

## 2026-11-21 Bar Sony native API / app launcher findings

The Android TV Remote device reported an error after HA sent
`market://launch?id=com.getchannels.dvr.app`; it disconnected then reconnected.
This is consistent with the documented Google Play Store issue where launching
apps by package ID fails. The Channels client API itself was previously
confirmed reachable at `192.168.1.229:57000` with status
`{"status":"stopped","dvr_ready":true}`.

The CHaRM remote entity's state-change listener also triggered repeated
Home Assistant thread-safety exceptions because its callback lacked the
`@callback` decorator. A fix is included in this branch. Do not interpret
a green syntax/unit-test run as an in-Home-Assistant functional validation.

For a manual test, open Channels on the TV using its own Sony remote, then
tune a live favorite using CHaRM. The revised Android adapter skips the
package-ID app-launch request if HA's media player or remote already reports
Channels foreground and uses the HTTP API directly. This does not mean
CHaRM has solved launcher behavior in other app contexts.

The Android TV Remote integration documentation explicitly warns that
Google Play Store changes currently prevent package-ID launching for many
apps; use a supported app deep link if discovered, or optional Android ADB
control with explicit user consent and correct device setup. Do not disable
Play Store security/update mechanisms merely for CHaRM.

## Optional automatic Android app launch with ADB

**Verified Bar Sony XBR-49X800H:** Direct Channels HTTP API at
`192.168.1.229:57000` successfully played CBS 2.1. The JSON reported
`status: playing`, `channel.number: "2.1"`, and `dvr_ready: true`.
The same API does **not** guarantee the Channels activity is foreground
when the app is closed or another app is showing. The Android TV Remote
`market://launch?id=com.getchannels.dvr.app` path failed.

Optional per-room launch workaround:
1. On the Android TV enable ADB debugging only if you are comfortable using
   it and can secure access on your private LAN.
2. Add Home Assistant's separate **Android Debug Bridge** integration,
   targeting the TV's own IP, and authorize Home Assistant on the TV.
3. Test `androidtv.adb_command` on its ADB media player with the TV-tested
   Android launcher:
   `monkey -p com.getchannels.dvr.app -c android.intent.category.LEANBACK_LAUNCHER 1`.
   The Sony XBR-49X800H successfully opened Channels from Home using
   the same command sent from the ADB host. `androidtv.adb_command` uses
   only the command text — do **not** prefix it with `adb shell`.
4. In CHaRM → Bar → Configure, choose that **ADB media-player entity** in
   the new optional **Android Debug Bridge launcher** field. Keep the
   existing Android TV Remote entities for normal keys, status, and power.
5. Test **Open Channels** and **Tune** from the TV Home screen.

When Channels is already reported foreground, CHaRM skips launching and
uses the Channels client API immediately. When Channels is not foreground
and no optional ADB launcher exists, a tuning action now gives an explicit
error rather than silently playing a channel in the background. Existing
Apple TV and unrelated rooms need no ADB.

Home Assistant official guidance:
https://www.home-assistant.io/integrations/androidtv/
https://www.home-assistant.io/actions/androidtv.adb_command/

## Verified live Android Channels launch (Bar Sony)

2026-11-22: ADB on `rtipoll` successfully connected to the Sony
XBR-49X800H at `192.168.1.229:5555` after the TV's ADB
authorization dialog was accepted. The working launch command is:

```bash
adb -s 192.168.1.229:5555 shell input keyevent 3
adb -s 192.168.1.229:5555 shell monkey -p com.getchannels.dvr.app -c android.intent.category.LEANBACK_LAUNCHER 1
```

The user **confirmed Channels visibly launched** from the TV Home screen.
CHaRM now uses the same `monkey` command when an optional Android Debug
Bridge launcher entity is configured for that room, replacing the previously
unverified `am start -n ...MainActivity` command.

Home Assistant's independent Android Debug Bridge integration must be
configured and authorized separately from the already-installed
`adb` executable on the host. HA's built-in Python ADB connection is
the documented default, or an existing ADB server can be configured.
Confirm with a direct `androidtv.adb_command` action before using CHaRM.
Once verified, select the resulting ADB media-player entity under
**CHaRM → Bar → Configure → Optional Android Debug Bridge launcher**.
The original **Android TV Remote** media player and remote remain selected
for power, status, and navigation, and Channels API port 57000 handles tuning.

## Sony XBR-49X800H — ADB remote-only setup

The Home Assistant Android Debug Bridge integration successfully connected
after disconnecting the old `rtipoll` ADB session for only the Sony. It
created `remote.bar_bar_sony_tv`, not an ADB media-player.

Home Assistant Android Debug Bridge documentation explicitly supports
arbitrary ADB shell commands through `remote.send_command` on its ADB
**remote** entities, as well as `androidtv.adb_command` for the ADB
**media_player** entities. CHaRM accepts both. Verify the remote command
directly first:

```yaml
action: remote.send_command
target:
  entity_id: remote.bar_bar_sony_tv
data:
  command: "monkey -p com.getchannels.dvr.app -c android.intent.category.LEANBACK_LAUNCHER 1"
```

If that launches Channels from the Sony Home screen, set this `remote.`
entity in CHaRM → Bar → Configure → Optional Android Debug Bridge launcher.
Keep the existing Android TV Remote media-player/remote in their original
CHaRM fields. This uses `remote.send_command` ONLY for the ADB-remote
launcher, not for standard Android TV Remote. If ADB remote doesn't accept
the command, capture the exact HA action error before adding other fallback.
