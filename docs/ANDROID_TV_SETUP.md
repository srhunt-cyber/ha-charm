# Android TV / Google TV setup for CHaRM

**Start here if Channels runs on a Sony, TCL, Philips, Google TV, TiVo Stream 4K,
or another Android/Google TV.** This guide covers both the TV's built-in app
and an external Android streaming box.

CHaRM requires no separate MQTT bridge for normal power, navigation and live
channel tuning. ADB app launching is optional: use it if Home Assistant's
normal Android TV Remote integration cannot open Channels on this device.

## 1. Understand the three integrations

A TV manufacturer is **not** the same as a Home Assistant integration.
A Sony Android TV can be enrolled through Android TV Remote, through Sony
Bravia TV, and through Android Debug Bridge at the same time. Those
integrations may all create `remote.*` entities. Their **entity names do not
tell you which protocol they use**.

| Home Assistant integration | Purpose inside CHaRM | Which CHaRM field? |
| --- | --- | --- |
| **Android TV Remote** | Everyday remote buttons, TV/streamer power, app identity; usually also `media_player` | **Navigation remote** and **Playback/power media player** |
| **Sony Bravia TV** | Optional *alternative* Sony-native navigation and TV control using Sony IP Control, with different button command names | **Navigation remote** and possibly **Playback/power media player**, only when those entities actually belong to Sony Bravia TV |
| **Android Debug Bridge** (ADB) | Optional Android shell command to open Channels from the Home screen when the ordinary app launcher does not work | **ADB app-launch remote**, or an ADB media player on installations exposing one |
| **Channels app's HTTP API** | Live tuning, Guide, live playback verification, program/channel metadata on the Channels **client** | **Channels app device IP**, port **57000** |

**Common Sony mistake:** A Sony-made TV added to HA under **Android TV
Remote** still needs CHaRM's **Android TV Remote** command profile, **not**
the Sony Bravia TV profile. CHaRM uses different key commands for these two
integrations: `DPAD_UP` versus `Up`, `DPAD_CENTER` versus `Confirm`.

To identify any entity's owner, open Home Assistant **Settings → Devices &
services → Entities**, select the entity, and inspect its **Integration**
field. Filter by integration when choosing from similarly named remotes.
Do not choose an Android Debug Bridge remote for the everyday **Navigation
remote** field.

## 2. Start with normal Android TV Remote

In Home Assistant:

1. Open **Settings → Devices & services → Add integration**.
2. Choose **Android TV Remote**, unless you deliberately chose and configured
   Sony Bravia TV as your primary TV navigation integration.
3. Pair with the television or Android streaming box; follow the on-screen
   pairing instructions.
4. Find the resulting `media_player.*` and `remote.*` entities. Confirm
   they belong to **Android TV Remote** in Home Assistant's entity details.
5. Test TV power, **Home**, arrows, **OK**, and **Back** in Home Assistant.

If you are using the **Sony Bravia TV** integration instead, choose its
*own* remote and media player and select CHaRM's **Sony Bravia TV** command
profile. You do **not** need to install that integration simply because the
television is a Sony.

Official references:
[Android TV Remote](https://www.home-assistant.io/integrations/androidtv_remote/)
and [Sony Bravia TV](https://www.home-assistant.io/integrations/braviatv/).

## 3. Install Channels and verify its local HTTP API

1. Install the Channels Android TV app **on the TV or box that will play it**.
2. Open Channels once on that device and ensure it is connected to the DVR.
3. Find that **device's own IP address**. **Not** the IP of the DVR server.
4. From another host on the same LAN, test:

```bash
curl -sS http://DEVICE_IP:57000/api/status
```

A response such as `{"status":"stopped","dvr_ready":true}` means the
Channels client API is reachable and connected to the DVR. It does **not**
mean Channels is currently visible or playing on the TV.

With Channels visible, test a *live* channel that exists in your lineup:

```bash
curl -sS -X POST http://DEVICE_IP:57000/api/play/channel/2.1
curl -sS http://DEVICE_IP:57000/api/status
```

On a successful test, the JSON should report `status: playing` and
`channel.number: "2.1"`. Replace `2.1` with a real number from your
lineup. When the Channels app is closed or backgrounded, its HTTP API may
remain reachable but **does not necessarily open the Android app visually**.
That's a separate launcher task.

## Which TVs and streaming devices might need ADB?

**There is no reliable model-year cutoff.** In August 2026, a Google Play
Store software change disrupted the `market://launch?id=...` app-launch
path used by Home Assistant's **Android TV Remote** integration and several
other control systems. An older TV can be affected after a Play Store update;
a brand-new streaming box can have the same issue. Other device software,
apps with working **deep links**, and alternate launch methods may still work.

This is a **risk guide, not a definitive compatibility list**:

| TV or streaming-device family | Status for CHaRM's Channels app launch |
| --- | --- |
| **Sony Bravia with Android TV / Google TV** (older and newer) | **Confirmed:** Bar XBR-49X800H needed ADB to launch Channels; other Sony Android/Google TV models are reported affected by the package-launch regression |
| **NVIDIA Shield TV / Shield Pro** | **Reported affected:** HA community users saw package-ID launch failures; test your exact model and software |
| **Chromecast with Google TV / Google TV Streamer** | **Reported potentially affected** by the August 2026 Play Store change; exact model/software results vary |
| **Xiaomi Mi Box / TV Stick** | **Reported potentially affected**; app-launch test is necessary |
| **TCL, Hisense, Philips and other Android TV / Google TV televisions** | **Possible:** they use the same Android TV platform, but we have **not validated specific models** or confirmed universal impact |
| **TiVo Stream 4K and other Android TV boxes** | **Possible, not verified for CHaRM:** TiVo shares the Android TV ecosystem, but the known household TiVos have **not yet been tested** for CHaRM package launch or ADB fallback |
| **Apple TV** | **Not applicable:** CHaRM uses tvOS integration and deep links, not Android ADB |
| **LG webOS, Samsung Tizen and Roku TVs without an Android streamer** | **Not applicable to this Android setup:** they don't run the Channels Android TV client natively |

**The difference is usually launch software, not hardware age.** Home
Assistant warns that app-package launching is currently unreliable for many
apps after a Google Play Store change. A vendor report specifically names
Sony Bravia, NVIDIA Shield, Xiaomi, Google TV Streamer/Chromecast and
several Android-powered cable boxes; those reports are **not universal
model-by-model verification**. Apps with supported deep links may be
unaffected. CHaRM has **not established a working Channels Android deep
link**; its direct Channels HTTP API controls playback, not foregrounding.

Sources (compatibility may change as Google or app vendors update software):

- [Home Assistant Android TV Remote — launching apps and current limitation](https://www.home-assistant.io/integrations/androidtv_remote/#launching-apps)
- [AVA report, updated September 2026 — affected device families and August 2026 regression](https://support.ava.com/hc/en-us/articles/38717944348061-Fix-for-Google-TV-Android-TV-App-Launching-Broken-by-Google-s-Play-Store-Update-in-August-2026)
- [Home Assistant community — NVIDIA Shield launch regression](https://community.home-assistant.io/t/remote-play-no-longer-opens-applications-on-nvidia-shield/1025212)

### How CHaRM users should decide

**Don't enable ADB just because a model appears in the table.** Test:

1. Install Channels on the target Android TV/box and verify its client
   HTTP API on port **57000**. This confirms live tuning, not app launching.
2. Put the device on its **Home** screen.
3. Try launching Channels via the standard Android TV Remote integration
   (through `media_player.play_media`, type `app`, app package
   `com.getchannels.dvr.app`), or via a known working app deep link.
4. **If Channels opens:** no ADB launcher is needed for that room.
5. **If it fails, especially with `market://launch` errors:** configure
   **Android Debug Bridge** and test the documented app-launch command.
6. **If the user wants manual-only operation:** leave ADB unconfigured;
   CHaRM can tune when Channels is already foregrounded, but cannot
   guarantee one-click launch + tune from Home.

This distinction applies to **external Android streaming boxes as much
as televisions with Android/Google TV built in**. It does not require
the optional Channels Android MQTT companion.

### TiVo Stream 4K with Channels Beta (v0.2.0a8)

For external TiVo Stream 4K boxes running the **Channels Beta** app,
set **Where does Channels run?** to external Android streaming box and
**Optional Channels app ID or title** to:
`com.getchannels.dvr.app.beta`.

When Channels is not in the foreground, CHaRM first uses the existing
Android TV Remote's supported `remote.turn_on` activity launcher with
that package. It then checks that the reported foreground activity is
a known Channels app before issuing any live-channel requests. This
matches the household's historical TiVo script and does not require ADB
if activity launch succeeds. If it is rejected or does not foreground the
app, CHaRM fails closed; configure a tested ADB launcher instead.

The ADB launcher, if configured, now respects
`com.getchannels.dvr.app.beta` instead of accidentally launching the
stable Channels app. Built-in Sony Bar behavior is unchanged.
The TiVo fallback has offline tests but still needs live verification.

## 4. Optional: enable Android Debug Bridge to launch Channels

**Only do this if your normal Android TV Remote launch doesn't work**, as
happened on the tested Sony XBR-49X800H. The standard integration's
package-ID launch may use `market://launch?id=...`, which can fail on
some Google Play Store versions. We tested a separate ADB solution.

**On the Android/Google TV itself:**

1. Go to **Settings → Device Preferences → About** (menu wording varies).
2. Press OK on **Build** repeatedly (typically seven times) to enable
   Developer options if not already visible.
3. Return to **Developer options** and turn on **USB debugging/ADB
   debugging**, plus network debugging if separately required and supported.
4. Keep the TV powered on for authorization. Use ADB only on your trusted
   private LAN; do not forward ADB port 5555 to the internet.
5. Settings such as **Sony Simple IP Control** and **Remote Start** are
   separate from ADB debugging and cannot substitute for it.

**In Home Assistant:**

1. Open **Settings → Devices & services → Add integration**.
2. Select **Android Debug Bridge** (different from Android TV Remote).
3. Enter the **TV/box IP**, choose **Android TV** if auto-detection fails,
   and use port **5555** when supported by the device.
4. Start with the default **Python ADB implementation**, as Home Assistant
   recommends. You do not need to install a command-line `adb` executable
   inside Home Assistant for this approach.
5. The TV should show an **Allow debugging** prompt. Select **Always allow
   from this computer** and **Allow**. HA's ADB client may present its *own*
   prompt even if you already authorized your Mac or a Linux host.
6. Find the new entity created by this Android Debug Bridge integration.
   It may be a `remote.*` rather than a `media_player.*`. **Both are
   supported by CHaRM's optional ADB launcher field.**

**Test the ADB remote in Home Assistant** before configuring CHaRM. In
**Developer Tools → Actions → YAML mode**, replace the sample entity with
the real **Android Debug Bridge** entity:

```yaml
action: remote.send_command
target:
  entity_id: remote.YOUR_ADB_REMOTE
data:
  command: "monkey -p com.getchannels.dvr.app -c android.intent.category.LEANBACK_LAUNCHER 1"
```

Place the TV on its **Home** screen first. The command should visibly
bring Channels onto the screen. If your ADB installation created an
ADB-specific **media player** instead, use its documented
`androidtv.adb_command` action with the same shell command. Do not
prefix the command with `adb -s ... shell` when sending it via HA.

**If connection fails even after the TV shows an authorization prompt:**
another computer/ADB server may already own the TV's ADB session. Disconnect
**only that TV** from the other host, then retry Home Assistant and approve
the prompt again. For example, on the other Linux host:

```bash
adb disconnect DEVICE_IP:5555
```

Avoid `adb kill-server` when the same host monitors other devices.
Home Assistant also supports an existing ADB server for installations where
the Python ADB implementation is unstable; this is an advanced alternative,
not the default. Remember that HA running inside a container/VM may not
share the Linux host's `localhost`.

Official reference:
[Android Debug Bridge setup and troubleshooting](https://www.home-assistant.io/integrations/androidtv/).

## 5. Configure the CHaRM room

In **Settings → Devices & services → CHaRM**, add or configure a room.
Fill the fields by **role**:

| CHaRM field | Built-in Android/Google TV example |
| --- | --- |
| **Where does Channels run?** | Smart TV with built-in Android / Google TV |
| **Navigation remote command type (not ADB)** | Android TV Remote, if that is the integration supplying normal controls |
| **Playback / power media player** | The TV's media player from Android TV Remote |
| **Navigation remote (not ADB)** | The TV's remote from Android TV Remote |
| **ADB app-launch remote** (optional) | The *different* remote created by Android Debug Bridge |
| Separate TV power/state entity | Leave blank for built-in TVs |
| TV / AVR volume media player | Leave blank to use the playback media player, or choose a separate AVR |
| Channels app device IP | The IP of the TV itself, not the DVR server |
| Channels app ID or title | Usually leave blank; ADB launcher uses the tested Channels package |
| External TV HDMI source | Blank — the app is running directly on the TV |
| Power state policy | Observed, once you have confirmed the media-player state tracks TV power |
| HDMI start delay / Apple TV pause watch | 0 seconds on a direct smart TV |
| Default channel / favorites | Your actual channel numbers, such as `CBS|2.1` |

For an **external Android streaming box**, select the external Android
box arrangement, choose the box's playback media player and navigation remote,
enter the **box's IP** for the Channels API, and optionally choose a separate
physical TV entity/AVR. ADB can still be optional if launching is broken.

**Never choose the same ADB remote for both remote roles just because the
friendly names look similar.** Verify which HA integration owns each.

## 6. Tested example: Bar Sony XBR-49X800H

The following is a *known hardware example*, not a universal default:

| Purpose | Value |
| --- | --- |
| TV/Channels client IP | `192.168.1.229` |
| TV arrangement | Built-in Android/Google TV |
| Normal navigation integration | **Android TV Remote** |
| Normal navigation remote | `remote.basement_bar_sony_xbr_49x800h` |
| ADB app-launch remote | `remote.bar_bar_sony_tv` |
| Channels package | `com.getchannels.dvr.app` |
| Channels API | TCP **57000** |
| ADB endpoint | TCP **5555** |

The same Sony was successfully controlled by CHaRM for power/navigation
and live channel changes **while Channels was open**. A direct
`POST /api/play/channel/2.1` returned playing CBS 2.1 with program data.
A raw ADB `monkey` command from Linux launched Channels from the TV Home
screen. The **Home Assistant ADB remote.send_command** equivalent also
successfully launched it. The *combined* CHaRM one-click launch+live tune
must still be checked with the newest alpha build.

The normal playback media-player entity ID was not recorded in these notes;
select it from the actual **Android TV Remote** integration rather than
guessing an ID from the TV's friendly name.

## 7. Test the complete sequence

1. Update CHaRM to the development version that supports **ADB remotes**
   in the launcher field, restart Home Assistant, and refresh the browser.
2. Ensure the CHaRM room uses Android TV Remote for **normal navigation**
   and the ADB remote **only for app launching**.
3. Press **Home** and confirm the TV is on the Android launcher.
4. From CHaRM, choose **Open Channels**. Verify Channels opens.
5. Return Home, then choose a live favorite (e.g. **CBS 2.1**).
   Expected: CHaRM launches Channels and tunes that live channel.
6. Verify the on-screen channel and the Channels local API status.
7. Test turning the TV on/off, remote arrows, volume, and switching between
   two different rooms without affecting each other.

CHaRM's Android API tuning uses two agreeing playback status readings before
reporting a verified channel. Android foreground app identity is checked
separately because the HTTP API may play in the background. This build
remains **experimental** until full Home Assistant runtime and multi-room
hardware testing has been completed.

## Troubleshooting reference

| Symptom | What to check |
| --- | --- |
| Wrong button behavior | CHaRM **command type** must match the HA integration owning the **navigation remote**, not the TV's brand |
| App plays via API but TV still shows Home | API tuning is not an app launch; configure and test an **ADB app-launch remote** |
| ADB authorization appears but HA setup fails | Another ADB host may be connected; disconnect **only the TV** and retry |
| No `remote.*` with expected name | Inspect **Settings → Devices & services → Entities** and the **Integration** field; names may be automatically renamed |
| `market://launch` error | Android TV Remote package launcher may be blocked by Play Store; test separate ADB launching |
| `57000` connection refused | Launch Channels once and check its client IP/API; ADB `5555` and Channels `57000` are independent |
| "No items" under Browse Media → Applications | Does not prove Channels is absent; Android TV Remote may show the foreground package ID but not an app browser |
| ADB launch succeeds but CHaRM fails | Make sure latest CHaRM is installed; select the ADB **remote** in the optional launcher field and reload the integration |

**Security:** ADB exposes powerful controls over the television. Keep
debugging limited to trusted private networks and disable debugging if no
longer needed. Never publish TCP 5555 publicly.


## Navigation, Guide and keypad alpha tests

With the Sony XBR-49X800H or another Android TV using CHaRM:

**Navigation:** The everyday `Android TV Remote` integration should
accept `DPAD_UP`, `DPAD_DOWN`, `DPAD_LEFT`, `DPAD_RIGHT`, and
`DPAD_CENTER`. CHaRM already sends these documented commands. If its
arrows and OK do not work, check that **Navigation remote command type**
is **Android TV Remote** (not Sony Bravia) and **Navigation remote** is
owned by the Android TV Remote integration.

Use **Developer Tools → Actions** to distinguish a CHaRM mapping problem
from Android TV Remote rejecting/ignoring the input. For example:

```yaml
action: remote.send_command
target:
  entity_id: remote.basement_bar_sony_xbr_49x800h
data:
  command: DPAD_DOWN
```

If it does not move selection, test the already-connected separate Android
Debug Bridge remote instead:

```yaml
action: remote.send_command
target:
  entity_id: remote.bar_bar_sony_tv
data:
  command: DOWN
```

For OK, try `command: DPAD_CENTER` on the Android TV Remote entity versus
`command: CENTER` on the ADB remote. If ADB navigation works, turn on
**ADB for navigation arrows and OK (optional)** in CHaRM room Configure,
and keep both separate remote roles configured. CHaRM will route arrows,
OK, Back and Home through ADB for that room only; other media and
channel-up/down commands still use the normal navigation remote. This option
is disabled by default, to avoid changing controls in other rooms.

**Guide:** The newest alpha now checks the Channels foreground app and,
when needed, calls the configured ADB app launcher **before** sending the
Channels app's documented `POST /api/navigate/Guide` request. Guide
should therefore open from Android TV Home, not only while Channels is
already open. This needs a real hardware re-test.

**Numeric keypad:** On Android devices, typing a 1- or 2-digit OTA
major channel (2–69) and waiting **3 seconds** will auto-tune its
`.1` subchannel: typing `32` or `32.` resolves to `32.1`.
Pressing Tune LIVE or Enter also resolves the same way. If the exact
integer channel is configured as an explicit CHaRM favorite, it takes
priority over automatic `.1` inference when entering just `32`.
A longer 3–6 digit channel (e.g. `6073`) still requires Tune LIVE or
Enter; explicit `32.2` remains unchanged. Apple TV numeric entry
still uses manual Tune LIVE/Enter. The OTA inference is a convenience
heuristic, not a guarantee the `.1` channel actually exists; Channels
will report a verification failure if it cannot play it.

**Avoid accidental recording:** CHaRM numeric tune uses the Channels
client live-channel playback endpoint only, not recording endpoints.

Official references:
[Android TV Remote key commands](https://www.home-assistant.io/integrations/androidtv_remote/#remote),
[Android Debug Bridge remote commands](https://www.home-assistant.io/integrations/androidtv/#remote),
[Channels client HTTP API](https://getchannels.com/docs/apps/automation/channels-api/).

## Troubleshooting: `RemoteKeyCode KEYCODE_DOWN` from `charm.send_key`

If Home Assistant reports:
`remote.send_command failed: Enum RemoteKeyCode has no value defined
for name 'KEYCODE_DOWN'`, the `DOWN` command almost certainly reached
the **Android TV Remote** integration, not the **Android Debug Bridge**
integration. This may happen if the wrong `remote.*` was selected in
CHaRM's optional ADB field. Standard Android TV Remote requires
`DPAD_DOWN`; the separate Android Debug Bridge remote supports raw
`input keyevent 20`. They are **not interchangeable**.

For the tested Bar Sony, verify:
- **Navigation remote:** `remote.basement_bar_sony_xbr_49x800h` — owned
  by Home Assistant **Android TV Remote**.
- **ADB app-launch remote:** `remote.bar_bar_sony_tv` — owned by Home
  Assistant **Android Debug Bridge**.
- **ADB navigation checkbox:** Enable only when desired, *after* verifying
  both entities by their owning integration.

Newer CHaRM validates an ADB entity's Home Assistant integration registry
platform before issuing ADB shell commands. If it is actually from
`androidtv_remote`, CHaRM raises a clear configuration error instead
of dispatching an invalid key. The ADB navigation path uses explicit
numeric Android key events (`input keyevent 19/20/21/22/23` for
Up/Down/Left/Right/OK). Existing standard navigation stays on
`DPAD_*` commands when the checkbox is off.

Official Home Assistant references:
[Android TV Remote keys](https://www.home-assistant.io/integrations/androidtv_remote/#sending-key-commands),
[Android Debug Bridge remote shell](https://www.home-assistant.io/integrations/androidtv/#remote).

## Automatic ADB navigation selection

The **Use ADB for navigation** checkbox is now an override *and* a
stored auto-detected result. You don't need to preselect it just because
you configured ADB for launching Channels.

For Android TV / Google TV, CHaRM tries the configured **normal navigation
remote** first. If it throws a recognized invalid/unsupported-key error
(such as `Enum RemoteKeyCode has no value defined for name KEYCODE_DOWN`),
and the room already has a separately configured Android Debug Bridge
launcher, CHaRM:

1. Retries **that one navigation button** through the ADB integration
   using the numeric `input keyevent` command (for example `20` for Down).
2. If Home Assistant accepts the ADB action, immediately routes future
   supported navigation buttons through ADB.
3. **Saves `adb_navigation: true` in that room's Home Assistant
   config-entry options**. The **Use ADB for navigation** checkbox
   will appear checked when the room is opened in Configure, and the
   setting survives a Home Assistant restart.
4. Does not change the normal navigation remote, ADB launcher selection,
   other room configurations, or the TiVo/MQTT companion.

**Important limitation:** A normal HA remote can return *success* even
though the TV visibly ignores the input. There is no reliable key
acknowledgement to distinguish that case from a working remote. If
navigation is still unresponsive but shows no error, **enable the
checkbox manually**. CHaRM does not send speculative duplicate arrow/OK
commands, since two Down/OK events could cause unintended actions.

If no ADB launcher is configured, or the ADB command fails, CHaRM
does not enable the checkbox. The fallback is restricted to explicit
Android TV keycode/protocol errors and supported navigation buttons
(Up/Down/Left/Right/OK/Back/Home), not media, power, Apple TV, or
unrelated connection failures. Some installations may trigger a
room-entry reload when options are saved programmatically; repeated
keystrokes should be tested after auto-selection.

## Slow Channels launch after overnight idle (v0.2.0a5)

On Android TV / Fire TV, the Channels app may display only an edge of its
Guide or show empty program data before the app finishes initializing.
The local port-57000 API can already answer GET /api/status, yet initial
POST /api/play/channel/<number> requests may not result in playback.

CHaRM now treats a TV wake, a foreground app launch, a first tune since
Home Assistant restarted, or three hours without a verified CHaRM tune
as a **cold-start**. It allows a 95-second total Android API startup/tune
window and up to six verified, spaced play attempts. This does not force
a 95-second wait: it finishes as soon as two consecutive status responses
show the **requested live channel playing**. Warm client changes continue
to use the original short, two-attempt tuning path.

This is a client-initialization workaround, not a claim that Channels
offers a guide-ready API. When the issue persists after roughly 95 seconds,
look for connectivity problems from the TV to the Channels DVR server,
check the Channels client **Settings → Support → Test Speed to DVR Server**,
and submit a Channels diagnostic log. Do not clear the application's
stored data as a first step (that can remove device-specific settings).
