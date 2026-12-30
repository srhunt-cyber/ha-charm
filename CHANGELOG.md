# Release notes

## v0.3.13 — Room-specific Android app favorites

- Add installed Android/Google TV apps to individual room favorites using the app name and package ID. Supports the Hisense CanvasTV Art Mode package `com.vt.arttv.artmode` and other TV-launchable apps on rooms with an ADB launcher.
- App shortcuts remain room-specific, are not inherited from household favorites, and are not automatically published to Alexa. Existing favorites and bridge installations are unchanged.
- Automated tests passed; integrated Home Assistant hardware validation is pending.

## v0.3.12 — More Channels remote actions

- Add fixed relative seeks (8 seconds, 30 seconds, 1 minute, 5 minutes and 15 minutes in either direction), closed captions, playback stats, player mute, explicit playback/channel commands and more Channels navigation shortcuts to the remote action picker. Playback-only API commands require active Channels and a reachable client IP; they do not launch the app. Fixed jumps are relative, not aligned to timeline marks.
- Default Previous/Replay and Next/Advance to the normal configured skip intervals. The separate Skip button continues to jump to commercial markers. Existing explicit Previous/Next mappings retain their marker behavior.
- The dedicated Netflix button now launches Netflix using the existing room app launcher. Existing custom mappings remain unchanged. No bridge upgrade required.


## v0.3.11 — TiVo-style Live TV and Enter/Last defaults

- Physical Live TV uses the native Channels Live TV command during active live playback: on TiVo Stream 4K it restores full-screen video from the Guide with PiP and cycles to the previous channel when already full screen. When no live player is active, the existing room last-channel/default tune still applies. Dashboard and automation Watch LIVE retain their explicit tune behavior.
- Physical Enter/Last still commits pending channel digits; with no digits it invokes Channels' native previous-channel command during active live playback. No new bridge firmware or reassignment needed; existing overrides are preserved. API behavior verified on Android TiVo Stream 4K; Apple TV behavior requires hardware validation. Requires a reachable Channels client IP or unique DVR client mapping for native actions.

## v0.3.10 — Guide with Picture-in-Picture on Android TV

- Extend the existing opt-in **Guide with Picture-in-Picture** room setting to Android TV, including integrated Android/Google TV rooms. The same guarded Channels API toggle runs before Guide during active live playback. Normal Guide navigation still works if PiP is unavailable. Direct API behavior confirmed on TiVo Stream 4K; other Android models still need hardware validation. No bridge update or change to existing mappings is required.
- Default behavior remains unchanged. Enable the setting separately for each room. Repeated Guide presses may toggle PiP off if it is already active; Channels does not expose PiP state.

## v0.3.9 — Optional Guide with Picture-in-Picture

- Apple TV rooms can opt in to **Guide with Picture-in-Picture** under Channels app and startup. CHaRM toggles PiP before opening the guide during active live Channels playback; normal Guide navigation remains available if the client API is unavailable. Channels still controls PiP availability. As the API does not report PiP state, another Guide press while PiP is active may toggle it off. Off by default; existing remotes, Android behavior and bridge installations are unchanged.

## v0.3.8 — Home Assistant shortcuts and more TiVo remote controls

- Map physical remote buttons directly to Home Assistant scripts, scenes, and light actions. Use short presses, holds and optional double taps on Thumbs Up/Down to control the room without another remote. Holds adjust brightness until release, with a safety limit; other hold actions run once. Double taps run their own action instead of the single tap. Existing assignments are preserved.
- Cleaner mapping summaries display friendly names and separate Tap, Hold and Double tap actions. Room-specific HA targets and hold/double-tap actions are not copied to other remotes.
- Info on Apple TV opens Channels program details with a touch swipe, avoiding channel surfing conflicts. Press Back to dismiss. We deliberately do not guess whether the banner is open, because a mistaken Back command could stop playback.
- Optional physical Record tap or hold-to-toggle for current live Channels playback. Disabled by default. Picture-in-Picture can be assigned to an available button and requires active Channels playback and compatible client support.
- Last-channel tracking also observes active live Channels playback approximately every 20 seconds, including changes made with another remote. Very brief visits may be missed.
- Remote Bridge 0.1.6 adds optional TiVo Slide Pro USB receiver support, contributed by [@Fofer](https://github.com/Fofer) in [#20](https://github.com/srhunt-cyber/ha-charm/pull/20). The contributor tested the hardware on Raspberry Pi/Debian 13 with Apple TV; original Slide, Android TV and systems with hid-tivo remain unverified. The slide-out keyboard publishes MQTT text; forwarding it to Apple TV requires a separate HA automation. See the [Slide Pro instructions](bridge/README.md#tivo-slide-pro-usb-receiver) before installing, especially input power protection and keyboard privacy. One receiver per bridge host.

Thanks to Fofer for the Slide Pro contribution and for sharing the Apple TV touch-swipe approach and playback ideas that helped shape this release.

**Updating:** Update CHaRM in HACS and restart Home Assistant. Existing VOX/LUX bridge installations do not need an update for the new HA features. Slide Pro users must install the separate bridge add-on. See [setup](SETUP.md) and [bridge instructions](bridge/README.md).

Earlier releases: [GitHub Releases](https://github.com/srhunt-cyber/ha-charm/releases).
