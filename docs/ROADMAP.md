# CHaRM roadmap

## Alpha candidate — v0.2.0a17

**Status:** Implemented and being prepared for an invited independent-household tester; not yet a public Marketplace release.

Shipped in this software alpha:
- Independent Apple TV, external Android/Google TV, and built-in Android/Google TV rooms through HA UI config entries.
- Reusable sidebar remote and live channel tuning with explicit Android/Apple verification differences.
- Per-room power policies, optional physical TV and AVR, HDMI-CEC cold wake, optional ADB launch and navigation fallback.
- Channels Guide, Channels Home vs Android Home, numeric channel keypad, last-live channel persistence.
- Favorites union for new rooms with a validated editable multiline `Name|number` list; Android app-package selector supports stable/beta/custom values.
- Sidebar ON/OFF/UNKNOWN and now-playing state, optional Android MQTT playback metadata.
- Alexa scene publisher and opt-in Echo-aware voice routing, with legacy-script compatibility.
- Offline unit, integration-like and frontend tests running under GitHub Actions.

Known alpha limitations:
- HA cannot verify the exact Channels channel on Apple TV, only observed app playback.
- Not all streaming boxes, smart TV models or AVR HDMI-CEC chains are proven; ADB app launch may be required on Android/Google TV.
- Some Android TVs report unreliable power/app metadata; users may need to adjust room-specific settings.
- Current program details may be absent without optional companion metadata.
- No automated browser/real-hardware test suite. App and channel lineup discovery is not implemented.
- Repository is private until the maintainer explicitly chooses a sharing/publication model.

## Next: independent household acceptance

1. Install from a clean Home Assistant setup with the [alpha installation guide](ALPHA_INSTALL.md) and no knowledge of the development household.
2. Verify entity selection on Apple TV, Android TV/Google TV box and (if available) an integrated Android TV.
3. Validate app launch with and without ADB, channels from that home's actual lineup, Guide and Channels Home.
4. Confirm power behavior of an attached physical TV through an AVR or direct HDMI, including cold wake and CEC.
5. Verify favorites picker/editing, live tune failures, room reloads, dashboard layout and long-title scrolling.
6. Collect safe anonymized logs, resolve failures and publish a documented pre-release.

## Later: beta

- Interactive device and Channels client discovery; optional verified channel-catalog import.
- Safer guided CEC/ADB diagnostics and better physical-button mappings where supported.
- Configurable optional Channels Android MQTT sensor mapping independent of legacy TiVo entity IDs.
- Extended device/receiver matrix and automated Home Assistant runtime tests.
- Translation and accessibility review.
- Public repository/Marketplace availability **only** after explicit publication decision and privacy/security review.

Current device-specific test history lives in [historical alpha field notes](ALPHA_FIELD_NOTES.md) and is **not** a generic setup reference.
