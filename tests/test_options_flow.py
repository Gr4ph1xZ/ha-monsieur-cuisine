"""Einstellungsfenster: KI-Auswahl speichern, ohne andere Optionen zu verlieren."""
import ast
import asyncio
import types
from pathlib import Path
from typing import Any

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"


class OptionsFlow:
    def async_create_entry(self, *, data):
        return {"type": "create_entry", "data": data}

    def async_show_form(self, **kw):
        return {"type": "form", **kw}


class Optional(str):
    def __new__(cls, key, description=None):
        self = super().__new__(cls, key)
        self.description = description
        return self


def _load(path, name, ns):
    tree = ast.parse((COMPONENT / path).read_text(encoding="utf-8"))
    tree.body = [n for n in tree.body if getattr(n, "name", "") == name]
    exec(compile(tree, path, "exec"), ns)
    return ns[name]


Flow = _load("config_flow.py", "McOptionsFlow", {
    "OptionsFlow": OptionsFlow, "ConfigFlowResult": dict, "Any": Any, "CONF_AI_TASK": "ai_task", "CONF_TWO_VERSIONS": "two_versions", "CONF_VIDEO_HELPER": "video_helper", "CONF_KEEP_VIDEO": "keep_video", "CONF_STT": "stt_entity", "CONF_VISION": "vision_ai", "CONF_SHOPPING": "shopping_list",
    "CONF_MEALS": "meal_calendar", "CONF_PANTRY": "pantry_list", "CONF_FRIDGE_CAMERA": "fridge_camera", "CONF_MACHINE_PLUG": "machine_plug", "CONF_MACHINE_METER": "machine_power",
    "vol": types.SimpleNamespace(Schema=lambda s: s, Optional=Optional),
    "selector": types.SimpleNamespace(BooleanSelector=lambda: "bool", TextSelector=lambda: "text", EntitySelector=lambda c: c, EntitySelectorConfig=lambda **k: k),
})
ai_entities = _load("__init__.py", "_ai_entities",
                    {"HomeAssistant": object, "DOMAIN": "monsieur_cuisine", "CONF_AI_TASK": "ai_task"})


def _flow(options):
    flow = Flow()
    flow.config_entry = types.SimpleNamespace(options=options)
    return flow


def _hass(options):
    entries = [types.SimpleNamespace(options=options)]
    return types.SimpleNamespace(config_entries=types.SimpleNamespace(async_entries=lambda d: entries))


def test_form_shows_current_choice_but_no_cookie():
    form = asyncio.run(_flow({"cookidoo_cookie": "geheim", "ai_task": ["ai_task.a"]}).async_step_init())
    field, *others = form["data_schema"]
    assert others == ["two_versions", "video_helper", "keep_video", "stt_entity", "vision_ai", "shopping_list",
                      "meal_calendar", "pantry_list", "fridge_camera", "machine_plug", "machine_power"]
    assert field == "ai_task" and field.description == {"suggested_value": ["ai_task.a"]}
    assert "geheim" not in repr(form)


def test_saving_keeps_cookie():
    flow = _flow({"cookidoo_cookie": "geheim"})
    result = asyncio.run(flow.async_step_init({"ai_task": ["ai_task.b", "ai_task.a"]}))
    assert result["data"] == {"cookidoo_cookie": "geheim", "ai_task": ["ai_task.b", "ai_task.a"], "two_versions": False, "keep_video": False, "video_helper": "", "stt_entity": "", "vision_ai": "", "shopping_list": "",
                              "meal_calendar": "", "pantry_list": "", "fridge_camera": "", "machine_plug": "", "machine_power": ""}


def test_clearing_turns_ai_off():
    result = asyncio.run(_flow({"cookidoo_cookie": "x", "ai_task": ["ai_task.a"]}).async_step_init({}))
    assert result["data"] == {"cookidoo_cookie": "x", "ai_task": [], "two_versions": False, "keep_video": False, "video_helper": "", "stt_entity": "", "vision_ai": "", "shopping_list": "",
                              "meal_calendar": "", "pantry_list": "", "fridge_camera": "", "machine_plug": "", "machine_power": ""}


def test_call_overrides_options():
    hass = _hass({"ai_task": ["ai_task.a"]})
    assert ai_entities(hass, None) == ["ai_task.a"]
    assert ai_entities(hass, ["ai_task.b"]) == ["ai_task.b"]
    assert ai_entities(hass, []) == []
    assert ai_entities(_hass({}), None) == []
