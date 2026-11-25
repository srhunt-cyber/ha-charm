# Historical Alexa migration notes (legacy household, v0.2.0a10)

> **Historical/private-household migration guide.** This file records an
> earlier deployment's entity names, backups and room-specific procedures.
> **Do not use these as generic installation instructions.** For a fresh
> CHaRM install or the v0.2.0a19 Household configuration, first read
> [CHaRM prerequisites](PREREQUISITES.md) and
> [Alpha setup](ALPHA_INSTALL.md).
>
> CHaRM's tested source-aware Alexa routing needs **two distinct HA
> integrations**: **Home Assistant Cloud / Nabu Casa with Amazon Alexa**
> to expose CHaRM scenes to Alexa, **and Alexa Devices** to provide
> `event.*_voice_event` data showing which Echo heard the request.
> The Alexa scene publisher is now a single **CHaRM Household** option
> when Household is configured, not an arbitrary designated television.
> Echo assignment and enabling live voice routing remain per television.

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

## Permanent CHaRM-only cutover

This is the chosen migration path for the November 23 household package
inventory. **Temporary downtime is accepted**, so there is no need to
recreate the old scripts to preserve the old Whole House TV dashboard.
CHaRM's native dashboard becomes the sole TV control interface. One small
compatibility package preserves existing Alexa Routine script IDs until
you eventually retarget those Routines directly to CHaRM scenes.

### Preconditions

1. Install CHaRM **v0.2.0a9 or later** from the development branch and
   restart Home Assistant. Confirm `charm.legacy_voice` is available under
   Developer Tools → Actions. CHaRM v0.2.0a9 includes TiVo Stream 4K
   Channels Beta activity launch.
2. Keep or configure the existing Bar CHaRM room. You can add the other
   rooms **after the cutover**; they will not respond until configured.
   Do not create duplicates for rooms already registered.
3. For each TiVo Stream 4K room, configure
   `com.getchannels.dvr.app.beta` in **Optional Channels app ID/title**,
   correct Android TV Remote entity and client IP, and physical TV power.
   CHaRM's TiVo activity launch is mock-tested, not yet hardware-proven.
4. Copy any *current* HDMI sources from the old
   `input_text.tivo_*_hdmi_source` helpers into CHaRM's per-room
   **External TV HDMI source** options before retiring the helpers, if
   they differ from their hard-coded defaults. The legacy remembered
   last-channel helpers are not imported automatically; CHaRM starts
   with its configured default (e.g. `6073`) and persists new successful
   tunes independently.
5. Check any non-package automations, dashboards and scripts for
   dependencies on retired `script.whole_house_tv_*`,
   `script.tv_verified_tune_*`, `script.tivo_*` and
   `script.tv_channel_keypad`. The old dashboard **will stop working**.
   It does not have to be retained when CHaRM replaces it.

### Exact changes to /config/packages

Rename these four active files, retaining backups:

```bash
cd /config/packages
mv whole_house_tv.yaml whole_house_tv.bak112326
mv alexa_tv_probe.yaml alexa_tv_probe.bak112326
mv tv_channel_keypad.yaml tv_channel_keypad.bak112326
mv mom_bedroom_tv.yaml mom_bedroom_tv.bak112326
```

Add only **`charm_alexa_compat.yaml`** from the prepared migration bundle
to `/config/packages/`. It defines the 32 unchanged
`script.alexa_tv_*` names from the old package and the separately exposed
Food Network script; each simply calls `charm.legacy_voice`.

**Do not install `charm_legacy_nonvoice_support.yaml`.** If previously installed, archive it too with the same backup suffix.

Leave these active and unchanged:
- `tivo_idle_cleanup.yaml`: independent one-hour Channels Stop after
  the TVs are off; **no legacy TV script dependency**
- `bedroom_comfort_with_airtap_v2.yaml`: HVAC
- `rti_ad8x_media_players.yaml`: RTI audio
- Any other unrelated packages, and previously inactive backups

Check HA configuration, restart **once**, and test. During the interval
before all rooms are configured in CHaRM, TV voice control may not work
in those rooms. This is an expected cutover state, not grounds for
re-enabling the old router.

### Kitchen LG cold-wake migration (CHaRM v0.2.0a11)

The Kitchen LG could not wake directly from a cold/off state. The retired
whole-house YAML used its TiVo remote's HDMI-CEC power cycle instead:
turn TiVo OFF → wait 2 seconds → turn TiVo ON → wait up to 15 seconds
for the physical LG TV to appear online. CHaRM now reproduces this
behind **Cold TV: wake using streaming box HDMI-CEC (TiVo)** in Kitchen
room options.

Configure the separate TV entity as
`media_player.lg_webos_tv_43un7300aud`, streamer navigation remote as
`remote.kitchen4k_tivo`, **Treat unavailable TV as off = checked**,
and the **CEC cold-wake checkbox = checked**. This is **not enabled by
default**, and it must not be turned on for Apple TV, built-in Android TV,
or another room that has a working TV power command.

The new CHaRM implementation verifies the LG power state after the
15-second window; unlike the old YAML it reports failure if the TV
still reports off/unavailable. Inspect the TV state in HA if a wake
appears to work physically but CHaRM raises this error.

### Acceptance tests, room by room

For **each** room:
1. Power on/off from the CHaRM native remote, then launch Channels from
   a different app or Android Home.
2. Tune CBS 2.1 live, change to a second channel, open Guide, and use
   Play/Pause. Do not confuse a Channels API response with proof that
   Channels is visible: the app must actually foreground on Android.
3. Verify volume and mute use the correct physical TV or AVR.
4. Turn the TV off; later test the cold launch. Confirm resume starts
   on the room's last verified live channel or its chosen default.
5. Assign exactly the relevant Alexa Devices `event.*_voice_event`
   to the CHaRM room; enable **Alexa live voice control** for that room.
6. Speak an existing, unchanged Alexa Routine. For successful routing,
   check `charm_alexa_route_result` for `dispatching` and `routed`.
   A brief post-HA-reboot first-command attribution failure has been
   observed; capture `no_echo` diagnostics without re-enabling legacy code.

Special attention during acceptance:
- **Apple TV** exact tuned channel is not exposed by HA; CHaRM can
  confirm Channels playback, not the specific channel.
- **Kitchen LG** reports `unavailable` when powered off; use
  **Unavailable TV means off** and verify actual wake separately.
- **Master and Florence** historically select their TiVo HDMI input.
  Check TV source and power before calling a room complete.
- The **Guest** legacy off flow performed a 12-second power check;
  CHaRM does not automatically reproduce every old power-off retry.
- TiVo monitoring/MQTT storage widgets belong to the old dashboard,
  and are not automatically reproduced by CHaRM's native panel.

### Safe rollback (if required)

Rename `charm_alexa_compat.yaml` out of active YAML, restore the four
archived originals to their exact `.yaml` names, check config and restart
HA. Do not enable the optional support package alongside the old
`whole_house_tv.yaml` (duplicate entity definitions). CHaRM may remain
installed; disable Alexa live voice switches if testing separate
CHaRM scenes while legacy scripts are restored.

The rollback is a safety net, **not a second code path to maintain**.

### Eventually remove the last compatibility YAML

When convenient, change each Alexa Routine to invoke the matching CHaRM
household scene, check it works, then retire
`charm_alexa_compat.yaml`. This final step is optional until you want
to remove the 33 wrapper scripts entirely.

## Display favorites versus Alexa favorites (v0.2.0a10)

CHaRM room favorites are independent display choices. The one enabled
scene-publishing integration gathers one union catalog of every favorite
name found in any room. It is not a master TV or master channel list.

If every configured copy of a favorite uses one channel number, Alexa
can tune it from any mapped Echo even if the room doesn't show a favorite
button. If different rooms use different numbers for the same name,
the mapped room's explicit number wins and rooms with no explicit mapping
fail closed rather than pick an arbitrary household number.

The compatibility bridge preserves old numeric script channel fallback,
but for name-only scripts it now inherits the unique household number
from the same native scene catalog. No YAML needs to be added when a room
adds an extra native favorite.

When new scenes are added in Home Assistant, ensure they are exposed
through Home Assistant Cloud's Alexa integration and run discovery/sync
as needed; publishing a scene in HA alone doesn't guarantee it appears
in the Alexa app.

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
If a room is missing or its live switch is disabled, the bridge will
*not* control it. This is expected during the CHaRM-only cutover.

The supplied **personalized** wrapper handles 32 commands from the
Nov 21 whole-house package, plus a Food Network script ID found in
`cloud.yaml` but missing from that package. No historical Food Network
channel number was found, so this script requires a **Food Network**
favorite configured per CHaRM room. We do not invent a numeric channel.

## Guardrails

- The only required Alexa compatibility YAML is
  `charm_alexa_compat.yaml`. Everything else in CHaRM is configured
  through its native integration entries.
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
