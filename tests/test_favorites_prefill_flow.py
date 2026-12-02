"""Test favorites prefill in actual config-flow methods without HA runtime.

Extracting methods into an AST-backed module lets us exercise initial form
rendering and options defaults in CI without a full Home Assistant install.
"""
from __future__ import annotations

import ast
import asyncio
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "charm"


def _source_functions():
    tree = ast.parse((ROOT / "config_flow.py").read_text())
    function_names = (
        "_inherited_favorites", "_favorite_choices", "_apply_quick_favorite",
        "_household_entry", "_validate_household", "_flatten_household_form", "_flatten_room_form",
    )
    functions = [
        next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
        for name in function_names
    ]
    cls_new = next(
        n for n in tree.body if isinstance(n, ast.ClassDef)
        and n.name == "CharmConfigFlow"
    )
    cls_opts = next(
        n for n in tree.body if isinstance(n, ast.ClassDef)
        and n.name == "CharmOptionsFlow"
    )
    flow = next(
        n for n in cls_new.body
        if isinstance(n, ast.AsyncFunctionDef) and n.name == "async_step_room"
    )
    household = next(
        n for n in cls_new.body
        if isinstance(n, ast.AsyncFunctionDef) and n.name == "async_step_household"
    )
    options = next(
        n for n in cls_opts.body
        if isinstance(n, ast.AsyncFunctionDef) and n.name == "async_step_init"
    )
    favs = ROOT / "favorites.py"
    spec = spec_from_file_location("charm_favs_gui_prefill", favs)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    scope = {
        "household_favorite_superset": module.household_favorite_superset,
        "add_quick_favorite": module.add_quick_favorite,
        "parse_favorites": module.parse_favorites,
        "COMMON_CHANNEL_NAMES": ("ABC", "CBS", "NBC", "ESPN"),
        "QUICK_FAVORITE_NAME": "quick_favorite_name",
        "QUICK_FAVORITE_NUMBER": "quick_favorite_number",
        "CONF_FAVORITES": "favorites",
        "CONF_NAME": "name",
        "CONF_STREAMER_MEDIA": "streamer_media",
        "CONF_ALEXA_SCENES": "alexa_scenes",
        "CONF_ALEXA_ECHO_EVENTS": "alexa_echo_events",
        "CONF_TV_ENTITY": "tv_entity",
        "CONF_AUDIO_ENTITY": "audio_entity",
        "CONF_ANDROID_ADB_MEDIA": "android_adb_media",
        "CONF_TV_SOURCE": "tv_source",
        "CONF_CHANNELS_IP": "channels_ip",
        "CONF_CHANNELS_APP": "channels_app",
        "CONF_DEFAULT_CHANNEL": "default_channel",
        "CONF_HOUSEHOLD_FAVORITES": "household_favorites",
        "CONF_INTERFACE_MODE": "interface_mode",
        "INTERFACE_AUTO": "auto",
        "INTERFACE_MODES": ("auto", "single", "nested"),
        "CONF_ROOM_ORDER": "room_order",
        "CONF_ENTRY_TYPE": "entry_type",
        "ENTRY_HOUSEHOLD": "household",
        "household_defaults": lambda: {
            "interface_mode": "auto", "household_favorites": "",
            "room_order": "", "alexa_scenes": False,
        },
        "room_order_ids": lambda value: tuple(str(value).splitlines()),
        "_schema_household": lambda defaults, *args: (defaults, {}),
        "ROOM_FORM_SECTIONS": {"room_identity":["name","room_icon"],"physical_tv":["tv_entity","power_mode","unavailable_is_off","tv_source","tv_wake_via_streamer_cec"],"streaming_device":["streamer_type","streamer_media","streamer_remote","remote_profile"],"android_control":["android_adb_media","adb_navigation"],"audio_equipment":["audio_entity"],"channels_client":["channels_ip","channels_app","channels_scheme","hdmi_settle_seconds","apple_post_tune_guard_seconds","default_channel"],"room_voice":["alexa_scenes","alexa_live_enabled","alexa_echo_events"],"room_favorites":["favorites_mode","favorites"]},
        "_validate_adb_room": lambda *args: {},
        "_resolve_streamer": lambda hass, values, existing=None: values,
        "HOUSEHOLD_FORM_SECTIONS": {
            "display_preferences": ("interface_mode", "room_order"),
            "shared_favorites": ("household_favorites",),
            "voice_control": ("alexa_scenes",),
        },

        "CONF_FAVORITES_MODE": "favorites_mode",
        "FAVORITES_INHERIT": "inherit",
        "FAVORITES_CUSTOM": "custom",
        "is_household_entry": lambda entry: entry.data.get("entry_type") == "household",
        "slugify": lambda s: s.lower().replace(" ", "_"),
        "_validate": lambda data: {},
        "_validate_alexa_room_assignments": lambda *args: {},
        "DOMAIN": "charm",
        "_schema": lambda defaults, **kwargs: (defaults, kwargs),
    }
    mini = ast.Module(
        body=[
            ast.ImportFrom(
                module="__future__", names=[ast.alias(name="annotations")], level=0
            ), *functions, flow, household, options,
        ], type_ignores=[],
    )
    exec(compile(ast.fix_missing_locations(mini), str(ROOT / "config_flow.py"), "exec"), scope)
    # Existing tests exercise the TV form, not the new top-level menu.
    scope["async_step_user"] = scope["async_step_room"]
    return scope


class Form:
    def __init__(self, entries):
        self.entries = entries
        self.hass = SimpleNamespace(
            config_entries=SimpleNamespace(
                async_entries=lambda domain: self.entries
            )
        )

    async def async_set_unique_id(self, room_id):
        self.unique_id = room_id

    def _abort_if_unique_id_configured(self):
        return None

    def async_create_entry(self, *, data, title=None):
        return {"title": title, "data": data}

    def async_abort(self, *, reason):
        return {"type": "abort", "reason": reason}

    def _async_current_entries(self):
        return self.entries

    def async_show_form(self, *, step_id, data_schema, errors=None):
        return {
            "step": step_id,
            "defaults": data_schema[0],
            "errors": errors,
        }


def _entry(entry_id, favorites, options=None):
    return SimpleNamespace(
        entry_id=entry_id,
        data={"favorites": favorites},
        options=options or {},
    )


def test_new_room_favorites_prefill_from_all_existing_room_options():
    scope = _source_functions()
    flow = Form([
        _entry("bar", "CBS|2.1\nNBC|5.1"),
        _entry("kitchen", "None|999", options={
            "favorites": "Food Network|6102\nABC|7.1",
        }),
        _entry("media", "CBS|2.1\nWGN|9.1"),
    ])
    data = asyncio.run(scope["async_step_user"](flow))
    assert data["step"] == "room"
    assert data["defaults"]["favorites"] == (
        "CBS|2.1\nNBC|5.1\nFood Network|6102\nABC|7.1\nWGN|9.1"
    )


def test_existing_empty_room_prefills_from_others_excluding_itself():
    scope = _source_functions()
    other = _entry("bar", "CBS|2.1\nESPN|9068")
    family = _entry("family", "")
    form = Form([other, family])
    form.config_entry = family
    form.hass = SimpleNamespace(
        config_entries=SimpleNamespace(async_entries=lambda domain: form.entries)
    )
    data = asyncio.run(scope["async_step_init"](form))
    assert data["defaults"]["favorites"] == "CBS|2.1\nESPN|9068"


def test_explicitly_cleared_favorites_are_not_autofilled_back_in():
    scope = _source_functions()
    family = _entry("family", "ABC|7.1", options={"favorites": ""})
    form = Form([_entry("bar", "CBS|2.1"), family])
    form.config_entry = family
    form.hass = SimpleNamespace(
        config_entries=SimpleNamespace(async_entries=lambda domain: form.entries)
    )
    data = asyncio.run(scope["async_step_init"](form))
    assert data["defaults"]["favorites"] == ""


def test_existing_custom_favorites_are_not_overwritten():
    scope = _source_functions()
    family = _entry("family", "Only Family|6088")
    form = Form([_entry("bar", "CBS|2.1"), family])
    form.config_entry = family
    form.hass = SimpleNamespace(
        config_entries=SimpleNamespace(async_entries=lambda domain: form.entries)
    )
    data = asyncio.run(scope["async_step_init"](form))
    assert data["defaults"]["favorites"] == "Only Family|6088"



def test_new_room_quick_selector_custom_name_is_persisted_only_as_favorite():
    scope = _source_functions()
    form = Form([_entry("bar", "CBS|2.1")])
    data = asyncio.run(scope["async_step_user"](form, {
        "name": "Family Room",
        "streamer_media": "media_player.family",
        "favorites": "PBS|11.1",
        "quick_favorite_name": "Custom Local News",
        "quick_favorite_number": "50.1",
    }))
    assert data["title"] == "Family Room"
    assert data["data"]["favorites"] == "PBS|11.1\nCustom Local News|50.1"
    assert "quick_favorite_name" not in data["data"]
    assert "quick_favorite_number" not in data["data"]


def test_invalid_quick_pair_is_not_saved_or_merged_into_existing_favorites():
    scope = _source_functions()
    form = Form([])
    data = asyncio.run(scope["async_step_user"](form, {
        "name": "Family Room",
        "streamer_media": "media_player.family",
        "favorites": "PBS|11.1",
        "quick_favorite_name": "Custom News",
    }))
    assert data["step"] == "room"
    assert data["errors"] == {"base": "invalid_quick_favorite"}
    assert data["defaults"]["favorites"] == "PBS|11.1"


def test_edit_room_quick_add_preserves_existing_favorites_and_no_helper_keys():
    scope = _source_functions()
    family = _entry("family", "CBS|2.1")
    family.data["streamer_media"] = "media_player.family"
    form = Form([family])
    form.config_entry = family
    data = asyncio.run(scope["async_step_init"](form, {
        "streamer_media": "media_player.family",
        "favorites": "CBS|2.1",
        "quick_favorite_name": "ESPN",
        "quick_favorite_number": "9068",
    }))
    assert data["data"]["favorites"] == "CBS|2.1\nESPN|9068"
    assert "quick_favorite_name" not in data["data"]
    assert "quick_favorite_number" not in data["data"]



def test_household_creation_seeds_union_and_prior_scene_publisher():
    scope = _source_functions()
    form = Form([
        _entry("kitchen", "CBS|2.1"),
        _entry("bar", "ABC|7.1", options={"alexa_scenes": True}),
    ])
    form.entries[0].data["name"] = "Kitchen"
    form.entries[1].data["name"] = "Bar"
    data = asyncio.run(scope["async_step_household"](form))
    assert data["step"] == "household"
    assert data["defaults"]["household_favorites"] == "CBS|2.1\nABC|7.1"
    assert data["defaults"]["alexa_scenes"] is True
    assert data["defaults"]["interface_mode"] == "auto"
    assert scope["_validate_household"]({
        "interface_mode": "nested", "household_favorites": "CBS|2.1",
    }) == {}


def test_household_entry_is_unique_and_saved_independently():
    scope = _source_functions()
    form = Form([])
    data = asyncio.run(scope["async_step_household"](form, {
        "interface_mode": "nested",
        "household_favorites": "CBS|2.1",
        "alexa_scenes": True,
        "room_order": "kitchen\nfamily_room",
    }))
    assert data["title"] == "CHaRM Household"
    assert data["data"]["entry_type"] == "household"
    assert data["data"]["room_order"] == "kitchen\nfamily_room"
    form.entries.append(_entry("household", "", options={}))
    form.entries[-1].data["entry_type"] = "household"
    assert asyncio.run(scope["async_step_household"](form)) == {
        "type": "abort", "reason": "household_already_configured",
    }


def test_new_room_inherits_shared_favorites_without_copying():
    scope = _source_functions()
    household = _entry("household", "")
    household.data["entry_type"] = "household"
    form = Form([household, _entry("bar", "CBS|2.1")])
    data = asyncio.run(scope["async_step_room"](form))
    assert data["step"] == "room"
    assert data["defaults"] == {"favorites_mode": "inherit"}


def test_old_room_without_mode_remains_custom_after_household_creation():
    scope = _source_functions()
    family = _entry("family", "CBS|2.1")
    household = _entry("household", "")
    household.data["entry_type"] = "household"
    form = Form([family, household])
    form.config_entry = family
    data = asyncio.run(scope["async_step_init"](form))
    assert data["defaults"]["favorites_mode"] == "custom"
    assert data["defaults"]["favorites"] == "CBS|2.1"



def test_household_sectioned_form_flattens_without_changing_storage():
    scope = _source_functions()
    groups = {
        "display_preferences": {
            "interface_mode": "nested",
            "room_order": "kitchen\nfamily_room",
        },
        "shared_favorites": {"household_favorites": "CBS|2.1"},
        "voice_control": {"alexa_scenes": True},
    }
    flat = scope["_flatten_household_form"](groups)
    assert flat == {
        "interface_mode": "nested", "room_order": "kitchen\nfamily_room",
        "household_favorites": "CBS|2.1", "alexa_scenes": True,
    }
    assert scope["_validate_household"](flat) == {}
    form = Form([])
    created = asyncio.run(scope["async_step_household"](form, groups))
    assert created["title"] == "CHaRM Household"
    assert created["data"] == {"entry_type": "household", **flat}
    # Legacy flat submissions and existing options remain compatible.
    assert scope["_flatten_household_form"](flat) == flat


def test_household_sections_reject_unknown_or_malformed_fields():
    scope = _source_functions()
    for value in (
        {"display_preferences": "nested"},
        {"voice_control": {"room_order": "kitchen"}},
        {"shared_favorites": ["CBS|2.1"]},
    ):
        try:
            scope["_flatten_household_form"](value)
        except ValueError:
            pass
        else:
            raise AssertionError(f"malformed section accepted: {value!r}")


def test_household_form_section_keys_have_translations():
    import json
    root = Path(__file__).resolve().parents[1] / "custom_components/charm"
    translation = json.loads((root / "translations/en.json").read_text())
    strings = json.loads((root / "strings.json").read_text())
    for group, fields in _source_functions()["HOUSEHOLD_FORM_SECTIONS"].items():
        for block in (translation, strings):
            for node in (
                block["config"]["step"]["household"],
                block["options"]["step"]["init"],
            ):
                section = node["sections"][group]
                assert section["name"] and section["description"]
                assert set(fields).issubset(section["data"])
                assert set(fields).issubset(section["data_description"])
