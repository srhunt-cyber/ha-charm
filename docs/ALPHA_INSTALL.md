# CHaRM alpha — first-household installation guide

CHaRM is an **unofficial Home Assistant custom integration** for controlling Channels DVR playback across Apple TV and Android TV / Google TV rooms. It is an **alpha**, so install it alongside your normal TV integrations and test one room before adding the rest.

**Prerequisites:** Home Assistant Core (tested against the 2026.11 family), a working Channels DVR and Channels app installed on each playback device, and **each TV/streamer/AVR already integrated into Home Assistant**. Back up HA first. Read the [full prerequisites checklist](PREREQUISITES.md), including the separate Android Debug Bridge launcher and the two Alexa integrations needed for voice routing. Alexa and ADB are **not** mandatory for dashboard-only Apple TV or other working setups.

## 1. Identify where Channels runs

| Device | CHaRM setup selection | HA entities to use |
| --- | --- | --- |
| Apple TV | Apple TV + television | Apple TV media player + Apple TV remote |
| Android/Google TV streaming **box** (NVIDIA Shield, Google TV Streamer, Chromecast with Google TV, TiVo Stream 4K, etc.) | Android / Google TV streaming box | Android TV Remote media player + Android TV Remote remote |
| Smart TV running Channels **as an installed Android/Google TV app** (Sony, TCL, etc.) | Built-in Android / Google TV | Android TV Remote or compatible Sony Bravia TV media player + remote |
| LG webOS, Samsung Tizen, Roku or other TV using a separate Apple TV/Android streamer | Select the **external streamer** type | The streamer's media player/remote; optionally the physical TV power/volume entities |

**Do not confuse Google Cast with Android TV Remote.** A Chromecast *with Google TV* runs Android/Google TV apps. A Google Cast `media_player` is a casting endpoint and should not be the CHaRM playback player when the same device has an Android TV Remote entity. A cast-only Chromecast that cannot install Channels is not a supported playback streamer.

### Preview UI (development branch)

If testing the **v0.2.0a19 household + mobile preview**, use branch
`feat/mobile-remote-polish` instead of `main`; it has not replaced the
v0.2.0a17 Alpha release baseline. On a phone, CHaRM starts on the list of
rooms; tap one to open its remote, then use **All rooms** to return.
The D-pad and keypad are under **Advanced remote**. Volume is left,
channel right; transport keeps rewind/play/pause/forward together.

The Android Channels app setup dropdown now offers stable and beta
packages with a custom text value. Favorite editing continues to use
the multiline Name|number field (not a generic channel picker).
A new optional household config entry adds shared favorites, Auto/Single/Nested
start-screen mode, one Alexa scene publisher, and room ordering. Existing
TVs keep their individual favorites until you explicitly choose inheritance.

### Overview room tiles

In the v0.2.0a21 preview, desktop overview cards have equal height
even when room names wrap or the final row has fewer televisions.
The cards display a room-specific icon. CHaRM picks a generic icon
from familiar names such as Kitchen, Bedroom, Media Room, Bar, and
Family Room; an unfamiliar room gets a television icon.

To override any icon, open that TV's **CHaRM → Configure → Room icon**
picker and select the desired Home Assistant MDI icon. Leave it
empty for the automatic default. Existing rooms and the household
room order are unchanged; this is purely presentational.

### Household form labels

Starting with the v0.2.0a20 preview, the Household form is divided
into three expanded native Home Assistant sections: **Display and room
navigation**, **Household favorite channels** and **Alexa voice control**.
This makes the setting purpose readable above the large entry boxes,
instead of relying on small floating text such as `room_order`.
Saved field names and values are unchanged; no settings migration is
necessary. A full Core restart is required to load new translations.

## 2. Install the integration

1. With access to the GitHub repository, download the tested alpha source from its main branch. For developer builds, use the separately identified development branch.
2. Copy the entire `custom_components/charm/` folder into `/config/custom_components/charm/` on your Home Assistant machine. For upgrades, replace all files in this folder to avoid mixed versions.
3. Restart **Home Assistant Core** (not the physical computer/VM).
4. Open **Settings → Devices & services → Add integration** and choose **CHaRM**. If it doesn't appear, check that `manifest.json` exists in the target folder and inspect HA logs.
5. Select **Household settings** if you want global favorites, start-screen
   choices, room order and a shared Alexa scene publisher. It is independent
   of the TVs and can also be added after existing rooms. Create it only once.
6. Select **Add television** to configure each room. Existing TV entries are
   preserved when the household entry is created. Open **CHaRM** in the
   Home Assistant sidebar.

The GitHub repository is currently private: another tester must be granted GitHub access to download its files. This is a manual custom-integration installation; a public Marketplace listing is not assumed.

## 3. Fill in the room configuration

The configuration is organized by what each device **does**, not its brand:

| Field | Meaning |
| --- | --- |
| Room name | Your own label such as Living Room |
| Where Channels is installed | Apple TV, Android/Google TV streaming box, or integrated Android/Google TV |
| Playback media player | The actual streamer running Channels — not the separate television, AVR, or Google Cast entity |
| Normal navigation remote | The matching Apple TV / Android TV Remote / Sony Bravia remote; not ADB |
| Physical TV power/status (optional) | For external streaming boxes, a separate television remote or media_player |
| Volume control (optional) | TV speakers or AV receiver media_player |
| Remote command type | Standard for Apple TV and Android TV Remote; Sony direct only for the Sony Bravia TV HA integration |
| Power-state policy | Hybrid recommended initially; Observed and Inferred also available |
| Android Channels device IP | Private LAN IP of the *client box or TV running Channels*, not DVR server |
| Android Channels app package | Usually leave blank if defaults work; beta package is `com.getchannels.dvr.app.beta` |
| ADB app launcher (optional) | A **separate** Android Debug Bridge integration entity if ordinary app launch fails |
| HDMI-CEC cold TV wake (optional) | Only for **external Android boxes** when the TV's own HA power command cannot wake it and CEC wake has been tested |
| Favorites mode (when Household exists) | **Use household favorites** (automatic inheritance) or **Custom for this TV** (independent list; empty means none). Existing TVs default to Custom. |
| Favorites | Validated multiline `Name|number` entries; used for custom TV favorites, or configured centrally in CHaRM Household |

The streamer can be a different device from the physical TV. A built-in Android/Google TV usually needs **no separate TV entity** and **no HDMI source**.

### Android/Google TV app launch

Try opening Channels from the CHaRM panel. Some Google Play versions block Android TV Remote's app-launch mechanism. If app launching fails, configure the **Android Debug Bridge** integration separately, then choose its remote/media player in CHaRM's ADB field. Keep the regular navigation remote unchanged. See [Android/Google TV setup](ANDROID_TV_SETUP.md) for pairing, launch checks and security.

### Why the cold TV wake option is separate

Some TVs stop answering IP-control requests while powered off or appear `unavailable` to HA. **This is a device/power-settings behavior, not an LG-only limitation.** With an external Android/Google TV box, CHaRM can pulse that box's CEC power (OFF → 2 seconds → ON), then wait for the physical TV to report on. Use this only when verified to work and when normal power commands cannot wake your screen. Avoid enabling `unavailable = off` unless you have confirmed what the TV reports when off and when the network is down.

### Favorite channels — household defaults or independent TV lists

The Favorites multiline text remains the fastest way to paste a whole lineup:

```text
PBS|11.1
Sports Network|404
```

The multiline editor is the only station editor. **Without a household
entry**, rooms keep their existing independent lists and new rooms can
receive the old one-time suggested union. **With a household entry**, its
shared list is suggested from the prior rooms when you first configure
the household. New TVs default to **Use household favorites**, and any
future household edit flows through automatically. Existing rooms remain
**Custom** until you explicitly change each room. Empty **Custom** means
hide favorites. Keep per-TV default Watch LIVE channel independent.
The previous station-name dropdown was removed because channel names
and numbers are different in every Channels DVR lineup.

**There is no universal channel number mapping.** Every number comes from your own Channels DVR lineup. The Android app-package selector offers Stable, Beta, or custom text; it is a different setting from channel favorites.

## 4. Verify the first room

1. Power the TV on and off using CHaRM. Confirm the physical screen (not just the streaming box) responds, especially when `unavailable`.
2. Navigate with arrows, OK, Back and, on Android boxes, test **Channels Home** versus **Android Home** separately.
3. Open Channels from Android/Google TV home or the Apple TV app selector.
4. Tune a known **live** favorite and inspect the video on screen. On Android/Google TV, CHaRM requires the exact requested channel and `playing` reported twice by the Channels app API. On Apple TV, the deep link and playback are verified but the precise channel ID cannot be confirmed from HA.
5. Check volume through the actual TV or AVR. Test physical remote HDMI-CEC switching if an AVR is involved.
6. Check sidebar ON/OFF/app/program status. TiVo or other Android streamers may keep playing while their physical TV is off; this must not display as TV ON.
7. Restart Home Assistant Core and confirm the room's configuration and last live channel persist.
8. Add your next room. With Household configured, it defaults to inherited
   favorites. Without Household, it offers the previous nonconflicting
   one-time union from existing rooms. Test the Auto/Single/Nested appearance
   setting in the household Configure form.

## 5. Reloading, upgrading and troubleshooting

| Situation | Recommended action |
| --- | --- |
| Edit household favorites, start-screen mode, Alexa scenes or room order | Settings → Devices & services → CHaRM → **CHaRM Household → Configure**; the household entry reloads. Existing TVs do not need re-creation. |
| Favorite override, ADB launcher or remote entity | Save the TV's CHaRM Configure form; that TV entry reloads |
| One room disconnected | Settings → Devices & services → CHaRM → room menu → Reload |
| Installed a new CHaRM Python version | Replace the folder and restart Home Assistant Core |
| Dashboard shows older buttons/text after upgrade | Hard refresh the browser (cached JavaScript) |
| Android app launch reports launcher instead of Channels | Test ADB app launcher; confirm the configured ADB entity belongs to Android Debug Bridge |
| Android API fails at port 57000 | Confirm the client box IP, Channels app running, and `http://DEVICE_IP:57000/api/status` from your LAN |
| No exact channel confirmation | Confirm a real live channel number, the Channels app's access to its DVR, and correct client IP |
| TV can only wake from the physical remote | Check device IP control/standby settings and HDMI-CEC before enabling the cold-wake workaround |

CHaRM is deliberately not a DVR setup wizard, device-pairing replacement or native application for non-Android TVs.

## Alpha testing and issue reports

Please report: CHaRM version, HA Core version, streaming platform, actual HA integration names (Apple TV, Android TV Remote, Sony Bravia TV, Android Debug Bridge), whether Channels is built-in or runs on an HDMI streamer, and the observed error. Never share authentication tokens, device credentials or full public IP information.

### Alexa voice prerequisites

CHaRM's **tested source-aware Alexa feature needs two distinct integrations**:
[Home Assistant Cloud / Nabu Casa's Alexa connection](https://www.home-assistant.io/cloud/alexa/)
for exposing CHaRM scenes to Alexa, and
[Alexa Devices](https://www.home-assistant.io/integrations/alexa_devices/)
to provide the source Echo's `event.*_voice_event`. These do not replace
each other. After enabling **Publish CHaRM Alexa scenes** in the Household
entry, assign Alexa Devices voice-event entities per television, then
explicitly enable live voice routing for each room. Expose the CHaRM
scenes in Nabu Casa's Alexa settings and discover them in Alexa.
CHaRM does **not** automatically create or guarantee all Alexa Routines.
Neither Alexa integration is needed for normal dashboard operation.

The independent [Channels Android MQTT companion](ANDROID_COMPANION.md)
is optional; it contributes playback metadata and maintenance telemetry
but is not needed for basic TV control.

Unofficial community software, not affiliated with Channels DVR/Fancy Bits, Apple, Google, Sony, TiVo or Home Assistant.
