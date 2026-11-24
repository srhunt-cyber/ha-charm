# Alexa Phase 2 — opt-in CHaRM voice control (v0.2.0a6)

**Status:** development alpha, Bar Sony is the first intended live hardware pilot.
Do not use to migrate existing Family/Media/Walkout/Guest Apple TV Routines yet.

## What is being migrated

Reference: the November 21, 2026 whole-house TV package
(`whole_house_tv_GUEST_UPDATED.yaml`), which supersedes the older
45-second `alexa_tv_voice.yaml` router snapshot.

The prior router was known to work in the user's home approximately 95%
of the time. CHaRM preserves its **attribution algorithm**, rather than
recreating its YA​ML scripts or installing competing exposed script IDs:

- One Alexa Routine runs one household CHaRM scene.
- A scene carries a favorite/control intent, but NOT a source Echo room.
- CHaRM observes the registered Alexa Devices `event.*_voice_event` states.
- Five-second pre-request lookback, eight-second total request deadline,
  one-second polling and one-second recheck of a candidate Echo.
- Exactly one fresh, non-consumed Echo may be accepted. Conflicting Echoes,
  unassigned Echoes, stale requests and duplicate voice events fail closed.
- One household-wide serial queue, with a maximum of ten pending requests;
  queued requests that wait eight seconds are discarded.
- Each accepted event's signature is persisted under a separate CHaRM
  storage key before one room-specific device action is attempted.
- CHaRM's backend handles Channels live tuning, device command vocabularies
  and room-specific HDMI/pause recovery settings.

**No production YAML, Alexa Routines, Nabu Casa entity exposures, cloud.yaml
or `input_text.alexa_tv_last_consumed_voice_event` is modified.**
CHaRM scenes remain separate from legacy exposed `script.alexa_tv_*` IDs.

## What CHaRM generates

- One household scene per **configured CHaRM favorite** (such as
  `CHaRM Watch CBS 2`), with each room's channel number kept separately.
- Six existing stable control scenes: TV On, TV Off, Volume Up,
  Volume Down, Pause TV and Play TV.
- Fifteen more scenes to reach command parity with the existing voice
  scripts: Mute, Channels Guide, Channel Up/Down, Skip Back/Forward,
  Home, Back, four arrows, Select, Netflix and Prime Video.
- TV On uses the **room's last successfully tuned live channel**, now
  persisted across Home Assistant restarts, else the room's default channel.
- Explicit Play and Pause never use a single toggling `play_pause` command.

Favorites are defined in the room UI. CHaRM does not hard-code CBS 2.1
globally, or assume the same channel number across every provider/room.

## First real Bar-only test

1. Install the `feat/initial-integration-foundation` development branch,
   restart Home Assistant, and verify CHaRM reports v0.2.0a6.
2. Under **Settings → Devices & services → CHaRM → Bar → Configure**,
   retain `event.office_echo_voice_event` in **Alexa Echo voice events**.
   Keep **Create household Alexa scenes** selected in Bar only.
3. **Enable Alexa: Enable live voice control for this TV** for **Bar only**.
   Leave that switch OFF for all other CHaRM rooms.
4. Use the already-created distinctive Alexa Routine
   (“Alexa, start charm bar test”) with `CHaRM Watch CBS 2`, spoken into
   **Office Echo**. The intended destination is **Bar Sony** and its
   configured live CBS 2.1 favorite. Do not replace the working original
   CBS Routine or reuse its spoken phrases.
5. In Home Assistant Developer Tools → Events, listen for
   `charm_alexa_route_result`. A healthy trace for this pilot is
   `dispatching` followed by `routed`, with `room: bar` and
   `echo: event.office_echo_voice_event`. A `command_failed` event
   includes the error text. `no_echo` or `ambiguous_echo` indicates
   attribution failed without controlling a TV.
6. If needed, disable the Bar **live voice control** checkbox. The
   scenes revert to observe-only while your existing Alexa scripts/routines
   are still in place.

A new scene can be exposed manually through Home Assistant Cloud Alexa,
or with a cloud.yaml `scene.charm_*` include glob. As in the previous
alpha, Alexa Routines and their spoken synonyms are user-managed.

## Safety limits / items not yet equivalent on every room

- This build has **unit and mock tests**, not end-to-end Alexa hardware
  validation. The previously successful Sony direct Channels API tune does
  not establish full Phase 2 routing success.
- The legacy Apple TV packages had room-specific **12-second power-off
  confirmation**, Tune worker cancellation, stop-before-play retries, and
  explicit state verification. CHaRM has its own bounded Channels and
  HDMI/CEC mechanisms, but the behavior is not automatically identical
  on Family/Media/Walkout/Guest. Hardware parity is a release gate.
- CHaRM's Apple TV exact channel remains unverifiable from HA; playback
  can be confirmed, but the final numeric channel cannot.
- Do not activate an Alexa live scene manually while other Echo requests
  are occurring: the native scene action carries no Echo ID, and
  attribution is only by temporal correlation.
- This phase does **not** replace or intercept the original
  `script.alexa_tv_router`. It creates a separate CHaRM-owned router
  exclusively for the new `scene.charm_*` Routine actions. Never attach
  the same Alexa Routine to both the old and new actions.

Original source reference: `docs/ALEXA_PHASE1.md` for the observe-only
scene publisher, and GitHub issue #6 for migration constraints.

## Diagnosing a `no_echo` after a successful Alexa Routine (v0.2.0a6)

If Alexa runs a scene but the TV does nothing and the HA log says
`CHaRM voice no_echo`, the live/scene options were recognized and CHaRM
attempted attribution. **No TV action was issued.** This is independent of
Channels startup or TV/HDMI timing.

The warning now includes `diagnostics` containing:
- `mapped_echoes`: the Echo event entities configured across CHaRM rooms
- `registered_voice_entities`: Alexa Devices voice event entities actually
  present in Home Assistant's entity registry
- `observed_echo_states`: recent timestamp values and a
  `relative_to_scene_seconds` offset, along with a rejection reason
  such as `before_lookback_window`, `missing_or_invalid_timestamp`,
  `missing_registry_entry`, `wrong_registry_platform`, or
  `already_consumed`

**How to test:** Speak a distinctive phrase into **Office Echo**.
An Alexa app Play button is not necessarily a voice interaction and cannot
reliably attribute a scene to that Echo. In Developer Tools → States,
inspect `event.office_echo_voice_event` before and after speaking.
The state timestamp should advance. If the event is stale by over five
seconds before the CHaRM scene, the underlying Alexa history update or
Routine latency may exceed the safe attribution window. Do not increase
the window blindly; an unrelated Echo command could be misrouted.

The official Home Assistant Alexa Devices documentation notes that
`Failed to refresh communications settings` warnings often result from
Amazon rate limiting and can usually be ignored; they alone do not
establish voice-history failure.

