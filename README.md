# CHaRM

**Channels Home Automation Remote Manager** — an independent Home Assistant custom integration for controlling the [Channels DVR](https://getchannels.com/) app on multiple TVs.

**Alpha v0.2.0a25 remote usability build (development branch).** Suitable for supervised testing in a second household. It is not an official Home Assistant or Channels integration, and hardware support varies. Back up your Home Assistant configuration first.

## a25 remote usability build

Compact room/power header, four app shortcuts in a single row (Channels first), three-column phone favorites, larger Guide action and smaller Channels Home navigation action. Playback uses the existing play/pause toggle service; the icon follows available playback metadata. ADB setup guidance remains in configuration documentation rather than the remote. App shortcuts use compact text branding pending verified logo assets. DVR catalog and collections integration is intentionally deferred to a26.

## Combined alpha test build

One button. One voice command. Any room. CHaRM combines one-touch live Channels favorites, a whole-house mobile remote, and optional room-aware Alexa control. Android rooms require a separate Android Debug Bridge integration for reliable one-touch app launching; without it, manually opening Channels may be necessary. Netflix, Prime Video and Apple TV shortcuts launch installed apps on Android. Household → Configure now lets you select the TVs that inherit shared favorites; unselected TVs retain their custom lists. New Alexa scenes still need exposure and routines in Alexa as applicable.

## Uniform television cards and room icons — v0.2.0a21 preview

The Nested/Single room overview grid now uses **146px uniform-height
tiles**, including its last incomplete row, instead of allowing a
wrapped two-line room name to make one row taller than the next.
Long room labels are limited to two display lines, with the full
name available on hover. The mobile overview keeps smaller, comfortable
touch rows rather than fixed-height desktop tiles.

Each TV tile displays a native Home Assistant MDI icon. Existing rooms
automatically receive contextual defaults based on their room name
(kitchen, bedroom, family/living, media/theater, bar, outdoor/walkout,
office); unknown names receive a television icon. A **Room icon**
field in the TV's Configure screen uses Home Assistant's native icon
picker, and overrides the automatic suggestion. Icons are display
metadata only — they do not change TV control, favorites, power state,
room ordering or Alexa behavior. Existing TV entries require no edits.

## Clear household setup — v0.2.0a20 preview

Home Assistant renders filled multiline fields with small floating field
labels. Without prominent grouping, fields like `room_order` and
`alexa_scenes` can look like technical configuration keys rather than
human-readable settings.

The CHaRM Household create/edit forms now use Home Assistant's native
**expanded sections**, with large descriptive section headings and help:
- **Display and room navigation** — opening view and television order;
- **Household favorite channels** — one shared editable list;
- **Alexa voice control** — publish household CHaRM scenes.

These are visual form groups only. HA sends the values nested by section,
but CHaRM validates and stores the **same flat settings keys** as before.
Existing Household config entries and TV rooms remain compatible.
English titles, descriptions and field labels are provided in
`strings.json` and `translations/en.json`; installing the new Python and
translation files requires a Home Assistant Core restart. A browser hard
refresh can help if old translations remain cached.

## Shared CHaRM Household settings — v0.2.0a19 preview

This optional global configuration entry is separate from all television
entries. When adding CHaRM, choose **Household settings** once, then
**Add television** for each room. The household form suggests a safe union
of previously configured room favorites and whether the older TV-based
Alexa scene publisher was enabled.

Household settings:
- **Start screen:** Auto (one room opens its remote, several start at the
  overview on phones), Single (open the selected remote first), or Nested
  (always open the household overview first).
- **Shared favorites:** Validated `Name|channel` list, available immediately
  on TVs that choose **Use household favorites**. Updates do not require
  copying favorites into every room.
- **Alexa scene publisher:** One global setting, with stable scene identities.
  Existing per-room publisher choices become inactive after the household
  entry takes ownership; each room still assigns Echo voice-event entities
  and opts in to *live* voice control independently.
- **Room order:** Optional newline/comma-separated room IDs; unspecified
  TVs remain alphabetical.

**Migration safety:** Every already-configured TV remains on its existing
custom favorites list until you explicitly choose inheritance. A custom
empty favorites list means no presets on that TV. A TV's default live
channel, device/AVR/ADB/HDMI settings and Echo assignment stay per-room.
The existing v0.2.0a17 Alpha on `main` remains unchanged pending review.

## Mobile remote redesign — v0.2.0a18 preview

The refreshed CHaRM panel uses a **room-list → controls drill-down** on
phone-sized screens. The list shows each television's power/app/playback
status, and tapping one room opens its remote. **All rooms** returns to
the list. On desktop, the room sidebar and selected remote are visible
together.

The remote's primary page groups transport in fixed
**rewind / play / pause / fast-forward** order, then has two fixed columns:
**Volume Up / Down on the left** and **Channel Up / Down on the right**.
Mute, Guide, Watch LIVE and Channels Home remain immediately available.
The D-pad, Android system Home and numeric keypad sit under an expandable
**Advanced remote**. Android Home is intentionally separate from Channels
Home. Apple TV shows its installed Netflix/Prime Video apps as featured
tiles only when those apps appear in Home Assistant's actual Apple TV
source list; other apps remain available in Browse.

Configuration UX now uses **Channels Stable / Channels Beta** in a
dropdown with an optional typed package ID. The unrelated generic
station-name Quick Add picker has been removed from the setup form:
favorites retain the existing multiline Name|number editor. New shared
household favorites now provide true inheritance rather than one-time copying.

**Status/verification:** The existing tuning, room power, AVR and
navigation service actions have not been remapped by the visual redesign.
Custom Android app-package identifiers are syntactically validated before
being used in ADB shell commands. The native Sony Bravia app-title option
remains supported when no ADB launcher is configured. Automated tests
cover room-list navigation, button placement, status and safe package
handling. Live handset/hardware acceptance is still required.

This update is staged on `feat/mobile-remote-polish` until accepted;
the existing v0.2.0a17 Alpha remains on `main`.

## What it does

CHaRM adds one configurable room per television and one sidebar dashboard for the household. It builds on your **existing Home Assistant device integrations** rather than replacing them.

- Turn TVs and streamers on/off; navigate, change volume, control playback and open installed apps.
- Tune a **live** Channels DVR channel, with room-specific favorites, keypad and Watch LIVE.
- Open the Channels Guide and, on external Android/Google TV streamers, open **Channels Home** separately from the system **Android Home**.
- Show each room's ON/OFF/UNKNOWN state and available app, channel and program information. Long labels scroll inside the room list.
- Configure validated household favorites once and let TVs inherit them, or keep an independent custom `Name|number` list. Station names and channel numbers come from your Channels lineup.
- Optionally route Alexa voice events to a room using the configured Alexa Devices entities; disabled until explicitly enabled.

No copied remote-dashboard YAML is required.

## Supported playback devices

| Where the Channels app runs | CHaRM room type | Main Home Assistant entities |
| --- | --- | --- |
| Apple TV | Apple TV + television | Apple TV `media_player` + `remote` |
| NVIDIA Shield, Google TV Streamer, Chromecast **with Google TV**, TiVo Stream 4K or another Android/Google TV box | External Android / Google TV streaming device | **Android TV Remote** `media_player` + `remote` |
| Sony, TCL, Philips or another smart TV running Android TV / Google TV with Channels installed | Built-in Android / Google TV | Android TV Remote or compatible Sony Bravia TV entities |

**Chromecast naming:** A Google Cast / Chromecast entity is for casting, and is not interchangeable with an **Android TV Remote** entity. A cast-only Chromecast (without Android TV/Google TV and app installation) cannot be configured as a Channels Android playback device. A *Chromecast with Google TV* is supported as an Android/Google TV streaming device, subject to device testing.

CHaRM does not run Channels directly on LG webOS, Samsung Tizen or Roku. Those screens **can still be used with a separate supported Apple TV or Android/Google TV streamer** over HDMI.

## Prerequisites

CHaRM operates on Home Assistant entities you have **already paired and
tested**. The [complete prerequisite checklist](docs/PREREQUISITES.md)
explains the required and optional integrations.

| Use case | Home Assistant integrations / requirements |
| --- | --- |
| **Basic TV controls** | Channels DVR and a working Channels client app; Apple TV, Android TV Remote, or compatible Sony Bravia TV integration (streamer media player and remote); optional physical TV/AVR integration for power and volume |
| **Android app launch (required)** | Home Assistant **Android Debug Bridge** (ADB) integration, authorized on the TV/box, required for Android / Google TV; not used for Apple TV |
| **Alexa scene exposure** | **Home Assistant Cloud / Nabu Casa Alexa** (or separately configured manual Alexa Smart Home alternative) to expose the scene to Alexa |
| **Which Echo issued a voice request** | The separate **Alexa Devices** integration, providing `event.*_voice_event` entities for each Echo; required for the tested source-aware voice router |
| **Extra Android now-playing metadata** | Optional separate Channels Android MQTT companion and its MQTT broker; not required for controls |

For the **tested Alexa workflow, use both Nabu Casa's Alexa connection
and Home Assistant's Alexa Devices integration**. They serve different
purposes; Alexa Media Player is **not** a substitute for Alexa Devices'
`voice_event` entities. Neither Alexa integration is needed if you only
want the CHaRM dashboard.

## Installation (alpha)

1. Download the alpha source from this repository (or clone it, if you have GitHub access).
2. Copy `custom_components/charm/` to your Home Assistant configuration directory at `/config/custom_components/charm/`.
3. Restart **Home Assistant Core**. You do not need to reboot the host operating system.
4. In Home Assistant, open **Settings → Devices & services → Add integration → CHaRM**. Choose **Household settings** once to configure shared favorites, start screen and Alexa scenes. You can also skip this and keep existing per-room behavior.
5. Use **Add integration → CHaRM → Add television** to create independent TV rooms. Choose household or custom favorites for each TV. Open **CHaRM** in the sidebar to control all rooms.

The code is currently distributed through a private GitHub repository; invited collaborators can download it. See [step-by-step alpha onboarding](docs/ALPHA_INSTALL.md). A public Marketplace listing is **not** implied by the presence of a GitHub repository or this alpha label.

### Setting up a room correctly

1. Choose **where Channels runs**: Apple TV, an external Android/Google TV device, or the smart TV itself.
2. Select that device's **playback media player** and **normal navigation remote**. Do not pick the audio AVR as the streamer. For Android boxes with both Google Cast and Android TV Remote, use the **Android TV Remote** player.
3. Optionally choose a separate **physical TV power/status entity** and **volume-control device** (TV or AV receiver).
4. On Android/Google TV, supply the **IP address of the device running Channels**, *not* the Channels DVR server IP. The local Channels client API uses TCP port `57000`.
5. For Android / Google TV, configure the separate **Android Debug Bridge (ADB)** integration and choose its launcher entity. ADB launches Channels; the regular Android TV Remote can still handle D-pad navigation.
6. Configure the **CEC cold-wake workaround only for TVs that cannot be awakened through their HA TV entity** and where a streamer HDMI-CEC pulse is verified to work. This is not tied to LG, Sony or any particular TV brand.
7. If household settings exist, choose **Use household favorites** or **Use my own favorites**. Enter custom favorites as one `Name|number` pair per line (e.g. `PBS|11.1`). Legacy rooms retain custom favorites until you switch them.

Channel numbers depend on *your own* Channels DVR lineup. CHaRM does **not** assume or automatically download a standard set of channel numbers.

## What can be verified

| Platform | Live tune | Success criterion |
| --- | --- | --- |
| Android / Google TV | Client-local Channels HTTP API | The actual requested channel reports `playing` on two consecutive reads |
| Apple TV | Channels app deep link | Channels playback is observed; **exact channel identity is not verified** by the native Apple TV integration |

Every room has independent configuration and tune tasks. CHaRM cannot guarantee every model's power, HDMI-CEC, app-launch or navigation behavior; test your actual hardware.

### Power and current program

CHaRM uses the room's observed/inferred/hybrid TV power policy. TV ON/OFF does not mean a streaming box itself is stopped; an Android box can remain buffering after the physical screen is off. Apple TV and Android/Google TV apps contribute whatever metadata Home Assistant exposes. The optional [Channels Android MQTT companion](docs/ANDROID_COMPANION.md) can add live channel/program information; **it is not required** for TV controls.

### Useful HA actions

```yaml
action: charm.tune
data:
  room: living_room
  channel: "11.1"
```

Also available: `charm.watch`, `charm.guide`, `charm.channels_home`, `charm.power_on`, `charm.power_off`, `charm.send_key`, `charm.launch_app`, volume actions and the optional voice bridge.

## Documentation

- [Installation / first-room setup / troubleshooting](docs/ALPHA_INSTALL.md)
- [Prerequisites: device integrations, ADB, Nabu Casa + Alexa Devices](docs/PREREQUISITES.md)
- [Android TV, Google TV, Chromecast and ADB](docs/ANDROID_TV_SETUP.md)
- [System architecture and supported device roles](docs/ARCHITECTURE.md)
- [Optional Android monitoring and recovery bridge](docs/ANDROID_COMPANION.md)
- [Alexa voice routing and migration](docs/ALEXA_MIGRATION.md)
- [Development roadmap](docs/ROADMAP.md)
- [Historical hardware diagnostics (not setup instructions)](docs/ALPHA_FIELD_NOTES.md)

## Alpha expectations

This release has been exercised in a multi-TV home, with Apple TV, Android streaming boxes and at least one integrated Android TV. Automated checks cover integration modules, configuration, safe tuning and the dashboard. It is **not** a certification for all HDMI-CEC/ADB hardware or a substitute for a separate household test.

Updates to Python code require a Home Assistant Core restart. Reloading one CHaRM room is sufficient for most configuration changes. Browser cache may require a hard refresh for front-end changes.

Please report an issue with the CHaRM version, HA version, streamer type, whether Channels runs natively or via HDMI, integration names (Apple TV / Android TV Remote / Sony Bravia TV / ADB), and relevant error log. **Do not post passwords, MQTT credentials, access tokens or public IP addresses.**

MIT licensed. Unofficial community software; not affiliated with Channels DVR/Fancy Bits, Apple, Google, Sony, TiVo or Home Assistant.


### Fresh installation (a29)
Install the integration through HACS (custom repository, Integration category) when the repository is publicly accessible and the desired version is published. Restart Home Assistant. In Settings → Devices & services → Add integration → CHaRM, create **Household** first, enter the Channels DVR server hostname or LAN IP, then add each television as a separate Room. Open CHaRM in the sidebar and use the star button to manage household and room favorites. For Alexa voice routing, configure Home Assistant Cloud Alexa exposure and Alexa Devices, assign each room's Echo event, and enable scene publishing and live routing as appropriate. Android TV app control requires Android Debug Bridge. Existing Alexa scene names and mappings are not automatically removed or changed by favorites edits.
