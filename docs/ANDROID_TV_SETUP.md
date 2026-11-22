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
