# Alexa Phase 1 — safe household scene inventory

**Build:** `v0.2.0a2` — opt-in observation only. This phase creates
Alexa-compatible Home Assistant scene entities, **not** an operational
voice-driven TV controller. It does not edit your Alexa Routines, cloud
exposures, automations, `scripts.yaml`, or existing room router.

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
3. Open **Developer Tools → States** and filter for `scene.charm`.
   You should find scenes named `CHaRM Watch ...` from configured
   favorites, plus `CHaRM TV On`, `CHaRM TV Off`,
   `CHaRM Volume Up`, `CHaRM Volume Down`, `CHaRM Pause TV`,
   and `CHaRM Play TV`. Actual entity IDs are assigned by HA
   and may have suffixes if names conflict.
4. In **Developer Tools → Events**, start listening for
   `charm_alexa_intent_observed`. In **Developer Tools → Actions**,
   call `scene.turn_on` targeting a discovered CHaRM scene.
   You should see the observed event with `name`, `kind`,
   `action`, and (for favorites) **room-specific channel hints**.
   No TV should turn on or tune.
5. Once manual HA activation works, optionally expose **a single
   CHaRM test scene** to Alexa under
   **Settings → Voice assistants → Alexa → Expose**, run Alexa
   device discovery, and make a *new, unambiguous test Routine*.
   Do not replace existing working Routines during Phase 1.
   Alexa's Routines UI generally lists exposed HA scenes under
   **Smart Home → Scenes**. You still provide utterance synonyms
   manually; CHaRM cannot create Alexa Routines.
6. Confirm a test phrase produces one `charm_alexa_intent_observed`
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
2. Identify and validate the actual Bar Echo voice-event entity.
   Reject missing, consumed, stale, or ambiguous Echo events using
   existing router logic.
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
