# Migrate existing Alexa Routines to CHaRM without editing Alexa (v0.2.0a7)

This is a **temporary compatibility bridge**, not a permanent dual-router.
Do not rename every Home Assistant package: many contain non-TV features.

## Principle

Keep your existing Alexa Routines and the exact same `script.alexa_tv_*`
entities they invoke. Replace only the *implementation* of those HA scripts
with one-line wrappers calling `charm.legacy_voice`.

CHaRM's action converts the historical request (channel, app, key, volume,
power) into the **same native voice intent** used by CHaRM scenes. It sends
that intent through the **same existing** `AlexaVoiceRouter`, including
source Echo identification, duplicate protection, queueing, and the per-room
**Alexa: Enable live voice control** switch. There is no second competing
router. It invokes the same per-room device methods as the CHaRM dashboard.

A legacy channel (for example CBS `2.1`) is retained as the default for
all rooms. If a CHaRM room defines a matching favorite name, its own
channel number overrides the legacy default. If neither a channel nor a
matching favorite is known, the command is rejected, not guessed.

## Two migration modes: native CHaRM vs old dashboard fallback

**Recommended: native CHaRM-only controls.** CHaRM's own sidebar already
includes power, guide, favorites, navigation, apps, volume and numeric entry.
Once each room is configured and tested, retire the old TV scripts entirely.
Keep only `charm_alexa_compat.yaml` as a *temporary* script-ID adapter so
existing Alexa Routines do not need to be edited. The adapter calls
`charm.legacy_voice`, NOT the old whole-house router.

For the November 23 package listing, rename these FOUR active files to
non-`.yaml` extensions:
- `whole_house_tv.yaml` -> `whole_house_tv.bak112326`
- `alexa_tv_probe.yaml` -> `alexa_tv_probe.bak112326`
- `tv_channel_keypad.yaml` -> `tv_channel_keypad.bak112326`
- `mom_bedroom_tv.yaml` -> `mom_bedroom_tv.bak112326`

Do NOT install `charm_legacy_nonvoice_support.yaml` in this mode.
That support file exists ONLY for the old Whole House TV dashboard,
which still calls `script.whole_house_tv_*`, `script.tivo_*` and
`script.tv_channel_keypad`. Its functions are replaced by CHaRM's
native remote, but the old dashboard itself will no longer work.
Check any other automations that invoke those old script IDs.

Keep `tivo_idle_cleanup.yaml` if its separate one-hour TiVo
cleanup automations are still wanted. Those automations do not depend
on the old TV scripts. HVAC, RTI and all existing backup files stay as is.

**Alternative: keep the old Whole House TV dashboard working.**
Retain `tv_channel_keypad.yaml` and `mom_bedroom_tv.yaml`, and install
`charm_legacy_nonvoice_support.yaml` alongside the new Alexa wrappers.
This is a deliberate fallback arrangement, NOT a dependency of CHaRM.
Because Florence's old `mom_bedroom_tv.yaml` calls
`script.tivo_verified_live_tune`, it cannot operate without that
support package until migrated or retired.

CHaRM does not yet reproduce every legacy dashboard visual element
such as TiVo MQTT storage widgets. Its core TV commands are native.
## Packages and backup

1. Update CHaRM to v0.2.0a7 or newer; restart HA and verify
   `charm.legacy_voice` appears under Developer Tools → Actions.
2. In each intended CHaRM room, select the correct
   `event.*_voice_event` from **Alexa Devices**, and enable
   **Alexa: Enable live voice control for this TV**.
   The rooms' device/Channels/favorite settings live in the **GUI**, not
   package YAML. Make sure each TV already works through the CHaRM panel.
3. Find old YAML package files defining `alexa_tv_router` or
   `alexa_tv_cbs`. Do not rename all packages by filename pattern:
   some may also contain TiVo and other integrations. Home Assistant's
   `!include_dir_named` scans only `.yaml` files, so an explicit
   `.yaml.bak112326` extension disables loading while keeping a backup.
4. Back up and disable ONLY the old TV files being superseded, for example
   `whole_house_tv.yaml -> whole_house_tv.yaml.bak112326` and
   `alexa_tv_voice.yaml -> alexa_tv_voice.yaml.bak112326`
   **if those files are actually present and active**.
5. Install `charm_alexa_compat.yaml` under `/config/packages/`.
   It preserves old exposed script IDs. Do not have any other enabled
   YAML file defining the same `script.alexa_tv_*` keys.
6. If old TiVo / TV dashboards or automations still call
   `script.tivo_*`, `script.whole_house_tv_*` or
   `script.tv_verified_tune_*`, ALSO install
   `charm_legacy_nonvoice_support.yaml`. This temporarily preserves
   non-voice scripts, TiVo helpers, and REST commands from the Nov 21
   package; it does NOT mean they have been migrated to CHaRM.
   Do not install it alongside the old whole-house package.
7. Check HA YAML configuration; restart HA once.
   Never restart in the intermediate state with neither old scripts nor
   the new wrappers: keeping the script IDs stable is the entire point.
8. Verify e.g. `script.alexa_tv_cbs` still exists and that it calls
   `charm.legacy_voice`. Speak your unchanged CBS Routine into the
   Office Echo. Inspect `charm_alexa_route_result`.
   Test other Echos/rooms sequentially.
9. If an Alexa Routine already has **both** an old-script action and a
   CHaRM-scene action, remove the CHaRM scene action. The old script
   now forwards directly to CHaRM; calling both is unnecessary and may
   race on the same Echo timestamp.

The existing `cloud.yaml` exposure list and per-script custom Alexa names
can remain unchanged. Existing Routines should continue to target the same
script entity IDs; if Alexa temporarily cannot see an action after restart,
run Home Assistant Cloud Alexa sync/discovery.

## Required migrated room mappings

Each CHaRM room must be configured in the GUI; the wrapper does not
automatically create room config entries.

| Intended room | Assign this Echo event entity |
|---|---|
| Bar | `event.office_echo_voice_event` |
| Family Room | `event.alexa_family_room_voice_event` |
| Media Room | `event.media_room_echo_voice_event` |
| Walkout | `event.walkout_echo_voice_event` |
| Guest | `event.guest_bedroom_echo_voice_event` |
| Master TiVo | `event.master_bedroom_alexa_mom_voice_event` |
| Florence TiVo | `event.florence_studio_voice_event` |

The last six source assignments are derived from the Nov 21 existing
whole-house router; verify the actual room names/configuration in CHaRM.
If any room is missing or its live switch is disabled, the bridge will
*not* control it. Avoid switching off the known-working legacy routing
until that room is ready.

The supplied **personalized** wrapper handles 32 commands from the
Nov 21 whole-house package, plus a Food Network script ID found in
`cloud.yaml` but missing from that package. No historical Food Network
channel number was found, so this script requires a **Food Network**
favorite configured per CHaRM room. We do not invent a numeric channel.

## Rollback

1. Rename the new `charm_alexa_compat.yaml` and optional
   `charm_legacy_nonvoice_support.yaml` to extensions without `.yaml`.
2. Rename each backed-up `*.yaml.bak112326` to its original
   `*.yaml` name.
3. Check configuration and restart HA. The previous script IDs,
   aliases, and legacy TV router become active again.
4. CHaRM itself can stay installed. Disable **Alexa live voice control**
   on its rooms if you don't want separate CHaRM scene Routines active.

## Guardrails

- Do not enable both the old TV package and the new compatibility package.
  They use the same Home Assistant script IDs, and config may collide.
- Do not delete unrelated packages. This bridge replaces *Alexa voice
  dispatch*, not all other automations, helpers, TiVo/MQTT integrations,
  or house AV UI YAML.
- No forwarding is attempted when no fresh, uniquely attributable Echo
  event exists. A Routine run manually in the Alexa app may lack an Echo
  attribution event.
- CHaRM's native tuner always requests LIVE Channels playback, not
  recordings.
