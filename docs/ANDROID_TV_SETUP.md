# Android TV / Google TV setup for CHaRM

For the complete Home Assistant integration and ADB requirements,
start with the [prerequisite checklist](PREREQUISITES.md).

Use this guide when the **Channels app** runs on an Android TV/Google TV **streaming device** or directly on an Android/Google smart TV. Android TV and Google TV refer to compatible application platforms, not a specific manufacturer.

## 1. Which devices qualify?

- **External Android TV/Google TV devices:** NVIDIA Shield, Google TV Streamer, Chromecast *with Google TV*, TiVo Stream 4K and other compatible devices that can actually install and run the Channels Android TV app.
- **Integrated Android/Google TV:** Sony, TCL, Philips, etc., when Channels is installed **on the television itself**.
- **Not an Android TV/Google TV Channels client:** A cast-only Chromecast or Google Cast media-player endpoint without local Android TV app installation. For example, when a Chromecast with Google TV shows both a *Google Cast* player and an *Android TV Remote* player in Home Assistant, choose the **Android TV Remote** player for CHaRM.
- **LG webOS, Samsung Tizen, Roku:** These are not Android TV operating systems. Use a separate Apple TV or Android/Google TV streaming box, not the TV's own app player.

## 2. Understand the control layers

| Interface/integration | Does what | Use in CHaRM |
| --- | --- | --- |
| **Android TV Remote** in Home Assistant | Normal remote keys, power and active application when exposed | Playback media player + normal navigation remote |
| **Sony Bravia TV** in Home Assistant | Optional Sony-native IP remote/TV control | Alternative **Sony direct** command profile, only if those are the selected remote's actual integration |
| **Android Debug Bridge** (ADB) in Home Assistant | Runs authorized Android shell commands; useful for launching Channels when ordinary app launch fails | Required **separate ADB launcher** remote/media_player |
| **Channels app client HTTP API** | App Guide, channel tuning and verified live playback | Private IP of the **device running Channels**, TCP `57000` |
| **Google Cast** in Home Assistant | Media casting endpoint, not Android TV Remote control | Not the CHaRM Android playback entity |

**These may all create `media_player.*` or `remote.*` entities.** Verify each entity's **Integration** in Home Assistant's entity/device details before selecting it. Choosing the same physical box twice under different protocols is not necessarily a duplicate device.

## 3. Normal Android/Google TV setup

1. Pair the device through Home Assistant's [Android TV Remote](https://www.home-assistant.io/integrations/androidtv_remote/) integration, or choose the [Sony Bravia TV](https://www.home-assistant.io/integrations/braviatv/) integration only when its native navigation commands are what you intend to use.
2. Confirm the Channels Android TV application starts from the physical remote.
3. Add CHaRM room type **External Android / Google TV streaming device** or **Built-in Android / Google TV**, matching where Channels is installed.
4. Set **playback media player** and **normal navigation remote** to that same streamer's Android TV Remote entities (or corresponding Sony native entities). Keep **Sony direct remote command type** off unless the navigation remote is actually from the Sony Bravia TV integration.
5. Enter the **device's private LAN IP** in **Android Channels device IP**. This is **not** the computer/NAS IP hosting the Channels DVR server. Reserve the client's IP on your router using DHCP reservation before configuring ADB or CHaRM; also reserve the DVR server and separately IP-controlled TV/AVR addresses.
6. Test opening Channels and tuning a known, currently live channel. CHaRM checks the Channels app's status twice before declaring live tuning verified.

Example read-only test from the same LAN:

```text
http://192.168.1.50:57000/api/status
```

Replace the example IP with the **Android TV/box client IP**.

## 4. Why Android app launching may need ADB

Some devices running Android TV Remote are able to navigate normally but cannot launch apps by package ID. The upstream app-launch mechanism may return a Google Play `market://launch` failure or accept a launch action without opening Channels. This is not specific to Sony, TiVo, Shield, Google TV Streamer or any TV model year.

CHaRM can use **ADB for app launch while keeping Android TV Remote for ordinary navigation**. Configure the Android Debug Bridge integration for every Android room:

1. On the Android/Google TV device, enable Developer options (often Settings → About → repeatedly select Build; menus vary) and allow network debugging if available. Keep ADB on a **trusted LAN**; do not expose port `5555` to the Internet.
2. In Home Assistant, install **[Android Debug Bridge](https://www.home-assistant.io/integrations/androidtv/)** as a **separate integration** for that TV/box. It may provide a `remote.*` or a `media_player.*`, depending on integration version and configuration.
3. Approve the debugging authorization prompt on the device if requested. An external ADB service on another computer has its **own** authorization key and does not automatically authorize Home Assistant.
4. In CHaRM, select this new ADB entity under **Separate Android Debug Bridge launcher**. Leave the usual Android TV Remote entity under **Normal navigation remote**.
5. Reopen Channels from its Android home screen through CHaRM. If that succeeds, test a live channel tune.

### Direct ADB test in Home Assistant

If the ADB integration supplied a `remote.*` entity, test the command in Developer Tools → Actions, substituting the actual ADB remote entity:

```yaml
action: remote.send_command
target:
  entity_id: remote.your_android_adb
data:
  command: "monkey -p com.getchannels.dvr.app -c android.intent.category.LEANBACK_LAUNCHER 1"
```

For **Channels Beta**, substitute `com.getchannels.dvr.app.beta`. This tests app launching, not live channel tuning. Do not accidentally send shell commands to the **Android TV Remote** integration's remote; the two remotes are different.

If Android Debug Bridge exposes only a media player, CHaRM can also use its supported `androidtv.adb_command` path. The app must be installed under the specified package name.

## 5. Physical TV power, HDMI-CEC and AVR

When Channels is installed **on** an Android smart TV, that television is both playback client and screen; generally leave the separate physical TV and HDMI input fields blank.

When Channels runs on an **external Android streaming device**, the physical TV may have its own Home Assistant power/status entity, while audio may be controlled by an AVR. Select them by *function* rather than brand.

**Some TVs cannot be awakened over IP** after standby or report `unavailable` while off. If the normal HA TV power command does not wake your physical screen, and your external Android streamer can wake it over HDMI-CEC, CHaRM offers **Use streamer HDMI-CEC to wake an unresponsive TV**. On a cold wake only, it pulses the streaming remote OFF then ON (two seconds apart), then waits up to 15 seconds for the TV's state to reflect power. This is an **optional verified workaround**, not a statement that all LG TVs or other brands lack network-on support.

When using HDMI-CEC and an AVR, test that the receiver selects the expected input and audio follows. Do not force a fixed HDMI source unless your hardware needs it.

## 6. Guide, Home and the physical remote

On external Android/Google TV streaming devices the CHaRM D-pad shows:

- **CH Home:** navigate to the Channels application's Library via its client HTTP API.
- **○ Android Home:** send Android's system Home key, which exits to the device launcher.
- **Guide:** navigate to Channels Guide. This is not a generic Android TV key.

A physical streaming remote may have vendor-specific buttons remapped by another application such as Channels Button Detector. CHaRM's virtual generic Android Home key is **not** the same as a remapped proprietary TiVo or other hardware button.

For a genuinely hung Channels guide, even the HTTP Library command might not recover it. ADB force-restart is a separate disruptive maintenance operation, not an ordinary channel-change shortcut.

## 7. Troubleshooting

| Observation | Likely issue | Next step |
| --- | --- | --- |
| Device exposes two media players (Cast and Android TV Remote) | Different protocols for one physical device | Choose Android TV Remote for CHaRM, not Cast |
| Normal remote keys work but Channels stays at Android Home | Standard package-ID launcher is blocked/ignored | Set up separate ADB launcher and retest |
| ADB remote cannot launch Channels | Wrong HA integration entity, unauthorized debugging, incorrect package | Check entity's Integration, authorization and installed package |
| Status API is unreachable | Wrong client IP, Channels not running/listening, network issue | Verify client device IP and port 57000 from trusted LAN |
| Guide remains stuck on first few columns | Channels app initialization/DVR connectivity issue | Let the app initialize; verify DVR connectivity, then test Guide/Library |
| TV switches OFF but Channels reports playing | Streaming device continues background buffering | Distinguish physical TV state from app playback |
| TV never wakes, app does launch | Physical TV power/CEC chain | Verify the TV's IP standby settings and use CEC workaround only if it works |
| Sony remote keys fail on standard profile | Selected `remote` may belong to Sony-native rather than Android TV Remote (or vice versa) | Match CHaRM remote command type to the entity's actual HA integration |

For device-specific findings, refer to [historical alpha field notes](ALPHA_FIELD_NOTES.md). They document one test household; **do not copy its room entity IDs or IP addresses as installation defaults**.

Home Assistant references: [Android TV Remote](https://www.home-assistant.io/integrations/androidtv_remote/), [Android Debug Bridge](https://www.home-assistant.io/integrations/androidtv/), [Sony Bravia TV](https://www.home-assistant.io/integrations/braviatv/).
