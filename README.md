# CHaRM

**Channels Home Automation Remote Manager** — an independent Home Assistant custom integration for controlling the [Channels DVR](https://getchannels.com/) app on multiple TVs.

**Alpha v0.2.0a18 UI preview (development branch).** Suitable for supervised testing in a second household. It is not an official Home Assistant or Channels integration, and hardware support varies. Back up your Home Assistant configuration first.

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
favorites retain the existing multiline Name|number editor and inherited
nonconflicting household defaults.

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
- Pre-fill new room favorites from other CHaRM rooms. Bulk-edit `Name|channel` lines, or **quick-add** one channel by choosing a name from a dropdown or entering a custom name plus the actual channel number.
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

## Installation (alpha)

1. Download the alpha source from this repository (or clone it, if you have GitHub access).
2. Copy `custom_components/charm/` to your Home Assistant configuration directory at `/config/custom_components/charm/`.
3. Restart **Home Assistant Core**. You do not need to reboot the host operating system.
4. In Home Assistant, open **Settings → Devices & services → Add integration → CHaRM**.
5. Add one room for each TV. Open **CHaRM** in the sidebar to control all rooms.

The code is currently distributed through a private GitHub repository; invited collaborators can download it. See [step-by-step alpha onboarding](docs/ALPHA_INSTALL.md). A public Marketplace listing is **not** implied by the presence of a GitHub repository or this alpha label.

### Setting up a room correctly

1. Choose **where Channels runs**: Apple TV, an external Android/Google TV device, or the smart TV itself.
2. Select that device's **playback media player** and **normal navigation remote**. Do not pick the audio AVR as the streamer. For Android boxes with both Google Cast and Android TV Remote, use the **Android TV Remote** player.
3. Optionally choose a separate **physical TV power/status entity** and **volume-control device** (TV or AV receiver).
4. On Android/Google TV, supply the **IP address of the device running Channels**, *not* the Channels DVR server IP. The local Channels client API uses TCP port `57000`.
5. If ordinary app launching fails, configure the separate **Android Debug Bridge (ADB)** integration and choose its launcher entity. ADB launches Channels; the regular Android TV Remote can still handle D-pad navigation.
6. Configure the **CEC cold-wake workaround only for TVs that cannot be awakened through their HA TV entity** and where a streamer HDMI-CEC pulse is verified to work. This is not tied to LG, Sony or any particular TV brand.
7. Enter favorites. Choose a station name or type a custom name in **Quick add**, enter its actual channel number, and save; or enter many `Name|number` lines in the multiline field. Example: `PBS|11.1`.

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
