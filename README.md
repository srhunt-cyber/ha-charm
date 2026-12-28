# CHaRM — One seamless TV experience for your entire home

<img src="charm-logo.png" alt="CHaRM logo" width="110" align="right">

**Home Assistant · Channels DVR · Apple TV · Android TV · Alexa**

CHaRM (Channels Home Automation Remote Manager) is an open-source Home Assistant integration that brings your televisions, streaming devices, live TV, DVR recordings and home automation together. Configure each television once and control it from a clean, consistent dashboard, room-aware voice commands or an optional physical remote — without building and maintaining separate YAML dashboards for every room.

Mix Apple TV, Android TV and Google TV throughout your home. CHaRM takes care of the differences so your family doesn't have to.

[![GitHub release](https://img.shields.io/github/v/release/srhunt-cyber/ha-charm)](https://github.com/srhunt-cyber/ha-charm/releases) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://www.hacs.xyz/)

[See what it does](#what-charm-does) · [Screenshots](#screenshots) · [What you need](#what-you-need) · [Start installing](#complete-installation-guide--start-here)

<a name="what-you-can-do"></a>

## What CHaRM does

### 1. Room-aware Alexa voice control

Walk into the kitchen and say **“Alexa, watch ESPN.”** Say the same thing in the media room and the request goes to that television instead. No need to name the room, streaming box, TV input or AV receiver.

- Use the same voice phrase throughout the house, including direct tuning by a familiar channel number (for example, “watch channel 7.1” when that phrase is configured).
- Turn the TV on or off, open the guide, adjust volume, pause, play, launch streaming apps or set a sleep timer.
- CHaRM identifies which mapped Echo heard the request and routes it to the correct TV. One household scene can serve multiple rooms rather than maintaining a separate set of Alexa routines for every TV.

Alexa is optional. The tested voice setup uses Home Assistant Cloud / Nabu Casa's Alexa connection and the separate Alexa Devices integration. Configure the desired phrases and routines in Alexa once per command, not once per room. [Get started with voice control](docs/ALPHA_INSTALL.md#alexa-voice-prerequisites).

### 2. A consistent dashboard for every TV — no dashboard YAML required

CHaRM generates a whole-house TV overview and a dedicated remote page for each room. Apple TV and Android TV can sit side by side, with the same familiar controls regardless of the equipment behind the scenes.

- See which TVs are on and what they're watching when metadata is available. Control any room from your phone, tablet or desktop and save a shortcut to that room.
- Set up shared household favorites once, customize them by room, and tune directly by channel number. Alternate numbers let family members use the numbers they're accustomed to without duplicating guide entries.
- Bring OTA, TV Everywhere and PrismCast channels together through Channels DVR, alongside native DIRECTV and Xfinity Stream favorites, installed streaming apps and direct YouTube links (Apple TV or Android with ADB).
- Handle the room's power, inputs, audio device, guide, playback and sleep timer. CHaRM works with existing Home Assistant integrations instead of replacing them.
- Use existing Home Assistant automations and actions when you want to go beyond the dashboard.

Configure rooms and favorites through the CHaRM settings interface instead of creating separate remote-control cards and YAML for every TV. Channels DVR is optional if you only need streaming-device controls. App launching, playback, power and metadata capabilities depend on your equipment and installed apps. Streaming services require their own accounts when applicable.

### 3. Keep using your familiar physical remote (optional)

For those of us coming from TiVo, the remote is the final piece. There are already some clever ways to use TiVo remotes with streaming devices, including [Apple TV's IR learning and direct pairing approaches](https://community.getchannels.com/t/using-tivo-remote-with-channels-appletv/45834) and [FLIRC with a Bluetooth adapter](https://community.getchannels.com/t/ir-remote-hack-for-apple-tv-using-flirc-bt-adapter/40436). These may be all you need for basic TV control; FLIRC also supports [separate short- and long-press mappings](https://docs.flirc.io/flirc-usb/Command-Line%20Interface/Long%20Press/).

I wanted to go further than mapping keys on a streaming box. CHaRM captures the button presses from supported TiVo VOX (S6V) and LUX (S6V-BL) remotes directly over Bluetooth, including the special TiVo, Guide, Live TV, Info, Record, numeric, colored and thumbs buttons. This means the remote doesn't have to be pointed at an IR receiver, and its button choices are not limited to what Apple TV, Android TV or HDMI-CEC recognizes. The Slide Pro with its original USB receiver is also available as a contributor-tested preview.

- **One remote for the entire room.** Control the TV, streaming device, AVR or several devices together. For example, Power can turn on the necessary equipment and select the correct inputs. Home Assistant takes care of the underlying commands.
- **Guide means Guide, even outside Channels.** Watching HBO Max, Netflix or sitting on the Apple TV home screen? Press Guide to go directly to the full Channels DVR guide. Unlike a shortcut that only works inside the current app, CHaRM can launch Channels and navigate to the guide in one action. The same Guide action is available on the dashboard and through configured Alexa commands. On Apple TV or Android TV, optionally enable **Guide with Picture-in-Picture** per room to keep live TV playing in the corner. CHaRM explicitly toggles PiP before opening Guide because direct Channels navigation can bypass its automatic PiP setting; another Guide press while PiP is active may turn it off. See [room setup and features](SETUP.md#features).
- **TiVo-style channel entry.** See channel numbers accumulate on screen as you type in Channels on Apple TV when its local client IP is configured. Adjust the time between digits for each remote, or press OK/Enter to tune immediately.
- **TiVo-style Live TV and Enter/Last.** On physical remotes, Live TV uses the native Channels live player command when live video is active, or tunes the room's last/default channel otherwise. Enter/Last confirms digits or, with no pending digits, switches to the previous channel. The live navigation behavior was tested on TiVo Stream 4K; Apple TV hardware validation is pending.
- **Short presses and holds.** Hold OK to open the Channels context menu and access Multiview on Apple TV, or hold rewind/fast-forward to scan through playback on supported configurations. Program Info, recording, commercial skipping and other playback controls are available where supported.
- **More playback shortcuts.** Replay and Advance use the normal client skip intervals. Assign a spare button to jump forward or backward by 15 minutes (or shorter fixed increments), skip commercial markers, toggle captions or display playback stats. Netflix opens directly from its dedicated button.
- **Control your smart home, too.** Map supported buttons to favorites, Home Assistant scripts, scenes and lights. A thumbs-up tap can turn on the media room lights; holding it can brighten them; a double tap can activate a scene for the entire basement. A script can combine actions for any devices that your Home Assistant installation can control.

**The same remote approach works whether your room uses Apple TV or Android TV.** Direct Android Bluetooth pairing and FLIRC-based alternatives also exist, but [community reports describe proprietary TiVo buttons that Android does not recognize](https://community.getchannels.com/t/support-for-third-party-remote-tivo-bluetooth-remote/20603), even with a button-mapping app. By capturing these events at the bridge, CHaRM can give those buttons useful actions on either platform.

**Go beyond the CHaRM interface with native Home Assistant automations.** The bridge publishes captured button events as MQTT messages, so advanced users can subscribe directly and create their own automations without modifying CHaRM or waiting for a new action to be added to its interface. Control lights, shades, scenes, receivers or any other device Home Assistant can automate. Use the built-in button picker for everyday shortcuts and MQTT for more specialized ideas; the two approaches can coexist. [See the MQTT automation example and event format](SETUP.md#advanced-remote-automations-with-mqtt).

The difference is that button presses become actions within Home Assistant, not just commands sent to a streaming device. Exact button availability and playback functions depend on the remote model, player and app.

A small Linux bridge and MQTT are needed for this optional physical-remote feature, **not for the dashboards or normal Alexa controls.** One Raspberry Pi can receive multiple compatible remotes within Bluetooth range, each independently assigned to its own TV; a dedicated Pi per television is not required. Simultaneous multi-remote use on a single Zero 2 W has not yet been hardware-validated. No TiVo DVR is required. Siri voice input from a TiVo remote is not provided. [See the remote setup](bridge/README.md).

## Why I built CHaRM

I've been a TiVo user for years. With Xfinity dropping CableCARD support, I knew I was on borrowed time. I wanted one streaming device at each TV for live TV, sports, DVR recordings and modern streaming services. I also wanted everything in the house to behave consistently, whether it was running Apple TV or Android TV.

I started with Home Assistant, Alexa and a lot of custom YAML. I could make it all work, but I was maintaining dashboards, scripts and automations for individual rooms. I wanted to say the same simple voice command anywhere in the house and have the right TV respond. I wanted a clean dashboard that looked and worked the same on every television. And finally, I wanted my family to keep using the TiVo remotes they already knew.

My goal was to give them the experience of the TiVo they knew and loved, with everything I imagined it could have become if it had continued to evolve.

I wanted to avoid as many compromises in everyday use as possible. **If anyone was going to deal with the added complexity, it should be me, not my family.**

My 96-year-old mother-in-law is back to watching The Price Is Right, Jeopardy! and Wheel of Fortune on her own, using her familiar remote. She can even ask Alexa to change the channel. For me, that's the best measure of success.

CHaRM is not plug-and-play, especially if you're new to Home Assistant or want to add physical remotes. But I'd rather spend the time setting it up once than have my family deal with compromises every day. I've made it open source in the hope that it helps others on a similar journey.

[Read the original Channels Community discussion](https://community.getchannels.com/t/my-quest-to-replace-tivo-without-anyone-noticing/48112).

## Screenshots

### Whole-home TV overview

<img src="charm-household-overview.png" alt="CHaRM television overview showing room power and viewing information" width="850">

### Favorites from different sources, all in one place

In my media room, the same favorites screen includes over-the-air (OTA) channels, TV Everywhere (TVE) and PrismCast channels through Channels DVR, and direct links to YouTube videos (even our holiday Yule log). Tap a favorite and CHaRM takes care of getting you there, without having to remember which source or app carries it.

<img src="charm-mobile-favorites.jpg" alt="CHaRM mobile favorites with local OTA channels, TVE and PrismCast channels, direct YouTube video shortcuts and streaming apps" width="390">

The whole-home overview above and the following screenshots are from an earlier release (v0.2.0a35).

### Desktop remote and channel favorites

<img src="charm-desktop-remote.png" alt="CHaRM desktop remote with room selector, playback controls and channel favorites" width="850">

### Mobile remote and household settings

| Phone remote | Household settings |
| --- | --- |
| <img src="charm-mobile-remote.png" alt="CHaRM phone remote with application shortcuts and playback controls" width="300"> | <img src="charm-household-settings.png" alt="CHaRM household settings" width="300"> |

## Choose your setup

| Your goal | Start with |
| --- | --- |
| Whole-home dashboard and TV control | Home Assistant + CHaRM + supported streamers. Start with one TV. No Pi bridge, MQTT, DVR or physical remote needed. |
| Room-aware voice control | Add Home Assistant Cloud / Alexa and Alexa Devices, map your Echoes to rooms and configure voice routines. |
| Live TV, DVR recordings and guide | Add Channels DVR and its client app to the supported playback devices. |
| Familiar physical remotes | Add a supported TiVo remote, Linux bridge and MQTT to any of the above. |

## What you need

Start with the equipment you already own. For basic CHaRM dashboards and TV controls, you need only Home Assistant and a supported streaming device. Everything else depends on the features you want.

| Component | Purpose |
| --- | --- |
| Home Assistant server | Runs the automation system and CHaRM. An existing HA installation is fine. |
| Apple TV 4K or Android/Google TV device | Runs your TV and streaming apps. A supported Android/Google TV television can also be the player. |
| Channels DVR server and storage (optional) | Provides the live TV guide, recordings and DVR functions. Use a supported existing computer or server; a Channels DVR subscription and client app are needed for these features. |
| Alexa integrations (optional) | Home Assistant Cloud / Alexa for scene exposure and Alexa Devices for identifying which Echo heard the command. |
| TV sources (for live TV) | For over-the-air TV, an antenna and supported network tuner such as HDHomeRun. Other sources depend on your own TV subscriptions. |
| Optional physical remote: full-size TiVo VOX S6V or LUX S6V-BL, or Slide Pro with original USB receiver | Check the model before buying. Slide Pro is a [contributor-tested preview](bridge/README.md#tivo-slide-pro-usb-receiver). |
| Linux bridge host (physical remote only) | A Raspberry Pi Zero 2 W with power supply and microSD is a tested bridge option. A suitable existing Linux host works too. Needed only for supported physical TiVo remotes; Slide Pro uses USB instead of Bluetooth. |
| MQTT broker (physical remote or optional Android monitoring) | Software that carries remote button presses to Home Assistant. Reuse one if you already have it. |

The Home Assistant and Channels DVR servers do not need to be separate physical machines if your chosen installation supports running both reliably. Start with existing hardware and one room. Extra bridge Pis are only needed where Bluetooth coverage requires them.

**Important:** CHaRM itself is not a DVR and doesn't provide TV channels, subscriptions or a streaming service. Channels DVR is a separate product and is optional if you just want a remote for your streaming device.

## Complete installation guide — start here

**Already using Home Assistant and Channels DVR?** Getting started with CHaRM is relatively straightforward: install the integration and configure one television. If Home Assistant is new to you, expect a steeper learning curve, particularly when adding a physical remote. The good news is that you'll be building a foundation you can use for much more than controlling your television. The step-by-step guide and AI companion prompt below can help you get started.

Don't try to install everything at once. The [complete installation and reference guide](SETUP.md#complete-installation-guide--start-here) walks through the steps below, with checkpoints and troubleshooting.

1. **Get your television working.** Connect your Apple TV or Android/Google TV device. If you want DVR features, install [Channels DVR](https://getchannels.com/dvr/) and test its client app.
2. **Set up Home Assistant.** Follow the [official installation guide](https://www.home-assistant.io/installation/) if you're new, then add and test the [Apple TV](https://www.home-assistant.io/integrations/apple_tv/) or [Android TV Remote](https://www.home-assistant.io/integrations/androidtv_remote/) integration. Android also needs [ADB for app launching](docs/ANDROID_TV_SETUP.md).
3. **Install CHaRM.** Use HACS to install the integration, create the household and configure one TV. Test the phone remote first. See [first-room setup](docs/ALPHA_INSTALL.md).
4. **Expand the household after the first room works.** Add favorites and more TVs, then optionally configure [room-aware Alexa voice control](docs/ALPHA_INSTALL.md#alexa-voice-prerequisites). Optional Android monitoring is a separate helper, not required for basic control.
5. **Add a physical TiVo remote, if desired.** Set up MQTT, prepare the Pi or Linux host and follow the [remote bridge installation and pairing instructions](bridge/README.md). Verify the Linux power-button protections before pressing Power. This step can be skipped entirely.

### Install with HACS

[![Open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=srhunt-cyber&repository=ha-charm&category=integration)

CHaRM is a **custom HACS repository**, not in the default catalog. If needed, [install HACS first](https://www.hacs.xyz/docs/use/download/download/).

1. In HACS, open **Custom repositories** and add `https://github.com/srhunt-cyber/ha-charm` as an **Integration**.
2. Download the [latest stable release](https://github.com/srhunt-cyber/ha-charm/releases/latest).
3. Restart Home Assistant.
4. Open **Settings → Devices & services → Add integration → CHaRM**. Create **Household settings**, then add your television.
5. Open CHaRM in the sidebar and configure favorites and optional Channels DVR information.

For device-specific prerequisites, manual installation, or further configuration, see [the detailed guide](SETUP.md#install-with-hacs).

## Use AI as your installation companion

You don't have to learn all the terminology before getting started. If you're comfortable spending some time on the setup but don't know where to begin, try opening a new conversation in ChatGPT or another AI assistant that can read public GitHub repositories. Use it alongside the documentation, not instead of it.

Copy and paste this prompt into a fresh chat:

```text
I'd like one consistent way to control the TVs in my home
using Home Assistant and CHaRM, with Channels DVR, room-aware
Alexa voice control and/or a familiar TiVo remote if desired.
I'm starting from scratch unless I tell you otherwise.

Project: https://github.com/srhunt-cyber/ha-charm
Setup guide: https://github.com/srhunt-cyber/ha-charm/blob/main/SETUP.md
Remote bridge: https://github.com/srhunt-cyber/ha-charm/tree/main/bridge

Please read the current README, setup guide and relevant
linked documentation before recommending anything. If you
cannot access the files, ask me to paste the relevant text.

First, ask which features I want: dashboards, Channels DVR,
room-aware Alexa voice commands or physical remotes. Ask what
equipment and integrations I already have. Only ask about MQTT,
Linux and TiVo remote models if relevant to my chosen setup.
Help me decide what I actually need to buy or install. Don't
assume I have the developer's equipment or network.

Then guide me through one TV, one small step at a time.
Explain unfamiliar terms in plain English and tell me
exactly which device to use, what to click or type, and
what successful output should look like. Wait for me to
confirm each checkpoint before moving on.

Use the documented commands for my actual OS and versions.
Verify that each source and command matches the current
official project instructions. Do not invent commands or
ask me to reset working equipment, erase files, disable
network security or bypass the remote's power protections.
Start with read-only checks when troubleshooting. Ask before
making changes to existing services or configuration.

If something fails, ask me for the sanitized output and
troubleshoot it before continuing. Keep my existing TV setup
working until the new one has been tested.
```

An AI assistant can explain a screen, help interpret a terminal message or tailor the next documented step to your equipment. It cannot automatically verify your home network or guarantee the instructions are correct. Review commands before running them; never share passwords, tokens, private keys or unredacted logs. Read the actual bridge safety instructions before testing Power.

## Use a TiVo remote with Apple TV, with or without Channels DVR

The supported VOX and LUX remotes pair with a Linux Bluetooth host, not directly with Apple TV. CHaRM then routes the button events to your assigned room. The remote can control navigation, playback and configured power/volume equipment even without Channels DVR. Guide and numeric tuning require a configured Channels lineup.

The Slide Pro uses its original USB receiver and a separate add-on installer, as described in the bridge guide. Other TiVo remote models, including the smaller TiVo Stream 4K remote, have not been verified. For compatibility, pairing and button mapping, read the [remote guide](SETUP.md#use-a-tivo-remote-with-apple-tv-with-or-without-channels-dvr) and [bridge documentation](bridge/README.md).

## Supported playback devices

- Apple TV
- Android TV and Google TV streamers (including TiVo Stream 4K and NVIDIA Shield)
- Compatible Android TV / Google TV televisions

LG webOS, Samsung Tizen and Roku are not direct CHaRM Channels playback devices; you can still use those TV screens with an external supported streaming box. A cast-only Chromecast is not the same as Chromecast with Google TV. [Device details and prerequisites](SETUP.md#supported-playback-devices).

## Documentation

<a name="physical-remotes-v030"></a>

| Guide | Contents |
| --- | --- |
| [Complete installation and reference guide](SETUP.md) | The full step-by-step setup, configuration, detailed features, compatibility and troubleshooting. |
| [First room walkthrough](docs/ALPHA_INSTALL.md) | Install CHaRM and test your first TV. |
| [Prerequisites](docs/PREREQUISITES.md) | Home Assistant device integrations and requirements. |
| [Physical remotes](bridge/README.md) | Optional Linux bridge, Bluetooth/USB remotes, MQTT and safety checks. |
| [Android TV setup](docs/ANDROID_TV_SETUP.md) | Android TV / Google TV and ADB. |
| [Alexa](docs/ALPHA_INSTALL.md#alexa-voice-prerequisites) | Optional room-aware voice control and prerequisites. |
| [Android monitoring](docs/ANDROID_COMPANION.md) | Optional playback monitoring and recovery companion. |
| [Architecture](docs/ARCHITECTURE.md) | How the components work together. |
| [Other settings and features](SETUP.md#features) | Favorites, sleep timers, volume, TV shortcuts and available Home Assistant actions. |

## Compatibility and support

CHaRM has been used in my home on Apple TV and Android TV with several televisions. Each household's equipment and integrations are different; this is not a guarantee of compatibility with every model. See the [release notes](https://github.com/srhunt-cyber/ha-charm/releases) for version-specific testing and limitations.

If you run into an issue, [open a GitHub issue](https://github.com/srhunt-cyber/ha-charm/issues) with your CHaRM and Home Assistant versions, equipment, last successful step and sanitized error output. Please do not post credentials or personal network information.

MIT licensed. Unofficial community software, not affiliated with Channels DVR/Fancy Bits, TiVo, Apple, Google, DIRECTV, Xfinity or Home Assistant.
