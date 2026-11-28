# Historical alpha release notes

These notes describe older development builds, not the current installation procedure. See the [current README](../README.md).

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

