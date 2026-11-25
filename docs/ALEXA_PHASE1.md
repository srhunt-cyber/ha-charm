# Alexa Phase 1 — safe household scene inventory

**Build:** `v0.2.0a3` — opt-in observation only. This phase creates
Alexa-compatible Home Assistant scene entities, **not** an operational
voice-driven TV controller. It does not edit your Alexa Routines, cloud
exposures, automations, `scripts.yaml`, or existing room router.

## Assign Echo sources in the CHaRM GUI (v0.2.0a3)

Each room now includes a native Home Assistant entity multi-select:

**Alexa: Echo devices assigned to this TV (voice events)**

- The chooser filters Home Assistant's **Alexa Devices** integration
  and the **event** entity domain. You choose the voice **event** entity,
  not the `media_player` entity for the same Echo.
- Select **one or more** Echo sources that should eventually route voice
  commands to this CHaRM room. For the first Bar-only pilot, select
  **Office Echo Voice event** (`event.office_echo_voice_event`).
  The Office speaker itself is `media_player.office_echo`, but that
  is **not** the entity needed for voice attribution.
- CHaRM verifies that every selected entity belongs to the
  `alexa_devices` integration and has a `_voice_event` ID.
  It rejects duplicate selections and refuses to assign the same
  Echo to two CHaRM rooms. Multiple distinct Echos can target one TV.
- This Echo selection is **independent of** the one-household
  **Create household Alexa scenes (observe-only pilot)** checkbox.
  The latter is turned on in only one room to publish scenes; Echo
  assignments can be maintained in each room.
- Saving reloads only the edited CHaRM room and persists the assignment.
  To unassign a previously selected Echo, remove it from the chooser
  and save. No YAML changes are needed for this step.
- **Critical:** This build merely stores the mapping. Even with both
  settings selected, it does **not** subscribe to Echo events, route
  production Alexa commands, launch Channels, or tune a TV.
  The existing `alexa_tv_router` and its source-room mapping are
  untouched. A later explicitly tested adapter will consume these
  assignments while retaining stale/replay/ambiguity protections.
- If the chooser is empty, confirm the **Alexa Devices**
  integration is installed/running and offers
  `event.*_voice_event` entities in Developer Tools → States.
  You already confirmed `event.office_echo_voice_event` exists.

**Bar test:** Install the latest `0.2.0a3` development build,
restart Home Assistant, go to
**Settings → Devices & services → CHaRM → Bar → Configure**,
select **Office Echo Voice event**, and save. Reopen Configure and
verify the selection persists. Confirm that using the Office Echo
alone still changes no TV through CHaRM. The prior Phase 1 scene
observation test remains separately available.

## Why this is two phases

Normal Alexa Smart Home scene activation does **not** provide the originating
Echo identity. Your existing production voice router separately correlates
Echo voice events with requested actions and has vital serialization, stale
event rejection, replay protection, and ambiguous-event checks. We must
preserve those safeguards.

The previously supplied `alexa_tv_voice.yaml` router supports Family,
Media, and Walkout voice rooms but did **not** contain a Bar Sony/Echo
mapping. Automatically linking a new global scene to the legacy router
would therefore NOT constitute a Bar pilot, and could route to an
unrelated production room.

**Phase 1** creates the scenes and emits a diagnostic event on
activation. **Phase 2** will add an explicit, independently verified
Bar Echo mapping and exactly-one-call CHaRM backend adapter to your
already-working router. Until then no CHaRM Alexa scene controls a TV.

## Opt-in setup

1. Deploy the new CHaRM development branch into
   `/config/custom_components/charm/`, and restart Home Assistant.
2. In **Settings → Devices & services → CHaRM → Bar → Configure**,
   enable **Create household Alexa scenes (observe-only pilot)** and
   save. Enable this checkbox in **ONE room only**; the publisher creates
   one *global* scene per favorite across all CHaRM rooms.
   Other rooms contribute favorites without needing their own publisher.
3. Optionally choose **Office Echo Voice event** under
   **Alexa: Echo devices assigned to this TV (voice events)** on the
   Bar room. Save and reopen the options to confirm persistence.
   This does not activate voice routing.
4. Open **Developer Tools → States** and filter for `scene.charm`.
   You should find scenes named `CHaRM Watch ...` from configured
   favorites, plus `CHaRM TV On`, `CHaRM TV Off`,
   `CHaRM Volume Up`, `CHaRM Volume Down`, `CHaRM Pause TV`,
   and `CHaRM Play TV`. Actual entity IDs are assigned by HA
   and may have suffixes if names conflict.
5. In **Developer Tools → Events**, start listening for
   `charm_alexa_intent_observed`. In **Developer Tools → Actions**,
   call `scene.turn_on` targeting a discovered CHaRM scene.
   You should see the observed event with `name`, `kind`,
   `action`, and (for favorites) **room-specific channel hints**.
   No TV should turn on or tune.
6. Once manual HA activation works, optionally expose **a single
   CHaRM test scene** to Alexa under
   **Settings → Voice assistants → Alexa → Expose**, run Alexa
   device discovery, and make a *new, unambiguous test Routine*.
   Do not replace existing working Routines during Phase 1.
   Alexa's Routines UI generally lists exposed HA scenes under
   **Smart Home → Scenes**. You still provide utterance synonyms
   manually; CHaRM cannot create Alexa Routines.
7. Confirm a test phrase produces one `charm_alexa_intent_observed`
   event and **zero device changes**. Reopen the existing routine
   only after Phase 2's source-room adapter is validated.

**Safety note:** Publishing scenes in Home Assistant does **not**
automatically expose them to Alexa/Nabu Casa. Exposure is a separate
user-controlled step. Do not expose all six controls until active
routing has passed the Bar pilot.

## Design and limitations

- One publisher per HA installation: attempts to enable a second
  CHaRM room as publisher are rejected in the configuration flow.
- One global favorite entity per case/whitespace-normalized name;
  its internal hints retain different channel numbers for different
  rooms. **No default room is guessed**.
- Conflicting channels under the *same favorite name within one room*
  are excluded from generated scenes to avoid ambiguous actions.
- New rooms and changed favorites refresh the global catalog,
  including retiring obsolete scenes. Existing HA Entity Registry
  may retain entity ID reservations until manually cleaned.
- Scenes have stable unique IDs based on favorite identity or
  control action, independent of publishing room.
- The six TV controls are diagnostic scenes only for now.
  In Phase 2, Play and Pause must be strictly non-toggle:
  never map them to `play_pause` indiscriminately.
- No scene activation calls `charm.tune`,
  `script.alexa_tv_router`, any HA media player, or any external
  TV command in Phase 1.
- HA source-room correlation and an observed scene intent are
  separate signals until the adapter is completed.

## Planned Phase 2 Bar-only wiring

1. Inspect your **current, live** Alexa YAML before editing (the
   reviewed upload may be outdated).
2. Read the saved **Bar → Office Echo** mapping from the CHaRM
   room options (`event.office_echo_voice_event`). Reject missing,
   consumed, stale, or ambiguous Echo events using existing router logic.
   Do not assume selecting the Echo in the GUI alone changes routing.
3. Route to Bar via a **single CHaRM action**, e.g.:
   `charm.tune: {room: bar, channel: '5.1'}`.
   The channel number comes from the matched room's favorite mapping,
   not a hardcoded household-wide number.
4. Maintain old Family / Media / Walkout behavior, all existing
   Alexa Routines, script names, Nabu Casa exposures and HDMI timing.
5. Add explicit non-toggle `charm.play` and `charm.pause` behavior
   before allowing the six voice control scenes to dispatch.
6. Verify correct-room and exactly-once operation before expanding.

## References

- [Home Assistant scene entity API](https://developers.home-assistant.io/docs/core/entity/scene/)
- [Nabu Casa Alexa exposure](https://support.nabucasa.com/hc/en-us/articles/25619363899677-Configuring-Amazon-Alexa-to-work-with-Home-Assistant)
- [Alexa implementation issue](https://github.com/srhunt-cyber/ha-charm/issues/6)
