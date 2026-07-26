import json
import os

from .shortcut import Shortcut, OutputSlot
from .cc_route import CCRoute
from .input_port import InputPort

PRESETS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "presets")


def _preset_path(name: str) -> str:
    if not name.endswith(".json"):
        name += ".json"
    return os.path.join(PRESETS_DIR, name)


def save_preset(name: str, router) -> str:
    data = {
        "version": 1,
        "input_ports": [{"name": ip.name} for ip in router.input_ports.values()],
        "cc_routes": [
            {
                "cc_number": r.cc_number,
                "port_name": r.port_name,
                "label": r.label,
                "input_name": r.input_name,
            }
            for r in router.cc_routes
        ],
        "shortcuts": [
            {
                "key": s.key,
                "label": s.label,
                "outputs": [
                    {
                        "name": o.name,
                        "input_name": o.input_name,
                        "note_low": o.note_low,
                        "note_high": o.note_high,
                        "transpose": o.transpose,
                        "active": o.active,
                    }
                    for o in s.outputs
                ],
            }
            for s in router.shortcuts.values()
        ],
    }
    path = _preset_path(name)
    os.makedirs(PRESETS_DIR, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return path


def load_preset(name: str, router) -> str:
    path = _preset_path(name)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Preset '{name}' no encontrado en {path}")
    with open(path) as f:
        data = json.load(f)

    router.clear()

    for ip in data.get("input_ports", []):
        router.add_input_port(InputPort(ip["name"]))

    for cr in data.get("cc_routes", []):
        router.add_cc_route(
            CCRoute(cr["cc_number"], cr["port_name"],
                    cr.get("label", ""), cr.get("input_name", ""))
        )

    for sd in data.get("shortcuts", []):
        sc = Shortcut(sd["key"], sd.get("label", sd["key"]))
        for od in sd.get("outputs", []):
            sc.add_output(
                OutputSlot(
                    name=od.get("name", ""),
                    input_name=od.get("input_name", ""),
                    note_low=od.get("note_low", 0),
                    note_high=od.get("note_high", 127),
                    transpose=od.get("transpose", 0),
                    active=od.get("active", True),
                )
            )
        router.add_shortcut(sc)

    return path


def list_presets() -> list[str]:
    os.makedirs(PRESETS_DIR, exist_ok=True)
    files = []
    for f in sorted(os.listdir(PRESETS_DIR)):
        if f.endswith(".json"):
            files.append(f[:-5])
    return files


def auto_load(router):
    path = os.path.join(PRESETS_DIR, "default.json")
    if os.path.exists(path):
        load_preset("default", router)
