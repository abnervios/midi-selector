import mido
import threading
from pynput import keyboard

from .shortcut import Shortcut
from .cc_route import CCRoute
from .input_port import InputPort


class Router:
    def __init__(self):
        self.input_ports: dict[str, InputPort] = {}
        self.shortcuts: dict[str, Shortcut] = {}
        self.cc_routes: list[CCRoute] = []
        self.active_shortcut: Shortcut | None = None
        self.active_notes: set[int] = set()
        self.sustain_pressed = False
        self.running = False
        self.keyboard_enabled = True
        self.learn_callback = None

        self.keyboard_listener: keyboard.Listener | None = None

    # -- Presets --

    def clear(self):
        for ip in list(self.input_ports.values()):
            if ip.midi_port:
                ip.midi_port.close()
        self.input_ports.clear()
        self.shortcuts.clear()
        self.cc_routes.clear()
        self.active_shortcut = None
        self.active_notes.clear()
        self.sustain_pressed = False

    # -- Input ports (always-on) --

    def add_input_port(self, port: InputPort):
        self.input_ports[port.name] = port
        port_name = f"MIDI-{port.name}"
        port.midi_port = mido.open_input(port_name, virtual=True)
        print(f"🎹 Entrada: '{port_name}'")
        t = threading.Thread(target=self._midi_input_loop,
                             args=(port.name,), daemon=True)
        t.start()
        # Update existing cc_routes combo values in next GUI refresh

    def remove_input_port(self, name: str):
        if name not in self.input_ports:
            return
        port = self.input_ports.pop(name)
        if port.midi_port:
            port.midi_port.close()

    def rename_input_port(self, old_name: str, new_name: str):
        if old_name not in self.input_ports or new_name in self.input_ports:
            return
        port = self.input_ports.pop(old_name)
        if port.midi_port:
            port.midi_port.close()
        port.name = new_name
        port_name = f"MIDI-{new_name}"
        port.midi_port = mido.open_input(port_name, virtual=True)
        self.input_ports[new_name] = port
        for sc in self.shortcuts.values():
            for out in sc.outputs:
                if out.input_name == old_name:
                    out.input_name = new_name
        for cr in self.cc_routes:
            if cr.input_name == old_name:
                cr.input_name = new_name

    # -- Shortcuts --

    def add_shortcut(self, shortcut: Shortcut):
        self.shortcuts[shortcut.key] = shortcut

    def remove_shortcut(self, key: str):
        if key not in self.shortcuts:
            return
        if self.running:
            for slot in self.shortcuts[key].outputs:
                if slot.midi_port:
                    slot.midi_port.close()
        del self.shortcuts[key]
        if self.active_shortcut and self.active_shortcut.key == key:
            self.active_shortcut = None
            if self.shortcuts:
                first_key = min(self.shortcuts.keys())
                self.active_shortcut = self.shortcuts[first_key]

    def update_shortcut(self, key: str, new_shortcut: Shortcut):
        if key != new_shortcut.key:
            self.remove_shortcut(key)
        self.add_shortcut(new_shortcut)
        if self.active_shortcut and self.active_shortcut.key == new_shortcut.key:
            self.active_shortcut = new_shortcut

    # -- CC Routes --

    def add_cc_route(self, route: CCRoute):
        self.cc_routes.append(route)

    def remove_cc_route(self, index: int):
        if 0 <= index < len(self.cc_routes):
            route = self.cc_routes[index]
            if self.running and route.midi_port:
                route.midi_port.close()
            self.cc_routes.pop(index)

    # -- Learn mode --

    def set_learn(self, callback):
        self.learn_callback = callback

    # -- Switching --

    def switch_shortcut(self, key: str):
        if key not in self.shortcuts:
            return
        if self.active_shortcut and self.active_shortcut.key == key:
            return
        print(f"\n🔀 Cambiando a: [{key}] {self.shortcuts[key].label}")
        self._send_all_notes_off()
        self.active_shortcut = self.shortcuts[key]

    def _send_all_notes_off(self):
        for port in self._get_all_output_ports():
            for note in list(self.active_notes):
                try:
                    port.send(mido.Message('note_off', note=note, velocity=0))
                except Exception:
                    pass
        self.active_notes.clear()

    # -- Port management --

    def _get_all_output_ports(self):
        ports = []
        for shortcut in self.shortcuts.values():
            for slot in shortcut.outputs:
                if slot.midi_port:
                    ports.append(slot.midi_port)
        for route in self.cc_routes:
            if route.midi_port:
                ports.append(route.midi_port)
        return ports

    def _create_output_ports(self):
        for shortcut in self.shortcuts.values():
            for slot in shortcut.outputs:
                port_name = f"MIDI-{slot.name}"
                slot.midi_port = mido.open_output(port_name, virtual=True)
                print(f"  {shortcut.label}: '{port_name}'  {slot.range_str}  transp:{slot.transpose}")

        for route in self.cc_routes:
            port_name = f"MIDI-{route.port_name}"
            route.midi_port = mido.open_output(port_name, virtual=True)
            print(f"  CC{route.cc_number} → '{port_name}' ({route.label})  entrada:'{route.input_name}'")

        if self.shortcuts:
            first_key = min(self.shortcuts.keys())
            self.active_shortcut = self.shortcuts[first_key]
            print(f"\n🔴 Atajo inicial: [{first_key}] {self.shortcuts[first_key].label}")

        print("\n🔌 Conecta en QjackCtl/Carla:")
        for ip in self.input_ports.values():
            print(f"  MIDI-{ip.name} → Tu controlador")
        for shortcut in self.shortcuts.values():
            for slot in shortcut.outputs:
                print(f"  MIDI-{slot.name} → Plugin ({shortcut.label})")
        for route in self.cc_routes:
            print(f"  MIDI-{route.port_name} → FX ({route.label})")

    def _close_output_ports(self):
        for shortcut in self.shortcuts.values():
            for slot in shortcut.outputs:
                if slot.midi_port:
                    slot.midi_port.close()
                    slot.midi_port = None
        for route in self.cc_routes:
            if route.midi_port:
                route.midi_port.close()
                route.midi_port = None

    # -- MIDI processing (always running per input) --

    def _midi_input_loop(self, input_name: str):
        port = self.input_ports[input_name].midi_port
        try:
            for msg in port:
                if msg.type == 'clock':
                    continue

                if self.learn_callback and msg.type == 'note_on' and msg.velocity > 0:
                    cb = self.learn_callback
                    self.learn_callback = None
                    cb(msg.note)
                    continue

                if not self.running or not self.active_shortcut:
                    continue

                self._process_message(msg, input_name)

        except Exception:
            pass

    def _process_message(self, msg, source_name: str):
        if not self.active_shortcut:
            return

        if msg.type == 'control_change' and msg.control == 64:
            self.sustain_pressed = (msg.value >= 64)
            for port in self._get_all_output_ports():
                port.send(msg)
            return

        if msg.type == 'control_change':
            for route in self.cc_routes:
                if route.cc_number == msg.control:
                    if not route.input_name or route.input_name == source_name:
                        if route.midi_port:
                            route.midi_port.send(msg)
                        return

        is_note_on = (msg.type == 'note_on' and msg.velocity > 0)
        is_note_off = (msg.type == 'note_off') or (msg.type == 'note_on' and msg.velocity == 0)

        if is_note_on or is_note_off:
            for slot in self.active_shortcut.active_outputs:
                if slot.input_name != source_name:
                    continue
                if slot.note_low <= msg.note <= slot.note_high:
                    transposed = msg.note + slot.transpose
                    if 0 <= transposed <= 127:
                        slot.midi_port.send(msg.copy(note=transposed))
                        if is_note_on:
                            self.active_notes.add(transposed)
                        else:
                            self.active_notes.discard(transposed)
            return

        for slot in self.active_shortcut.active_outputs:
            if slot.input_name == source_name:
                slot.midi_port.send(msg)

    # -- Keyboard --

    def _on_key_press(self, key):
        if not self.keyboard_enabled:
            return
        try:
            key_char = getattr(key, 'char', None)
            if key_char and key_char in self.shortcuts:
                self.switch_shortcut(key_char)
        except Exception:
            pass

    # -- Lifecycle --

    def start(self):
        if self.running:
            return

        self._create_output_ports()

        self.keyboard_listener = keyboard.Listener(on_press=self._on_key_press)
        self.keyboard_listener.start()

        self.running = True

        keys = ", ".join(f"[{k}] {s.label}" for k, s in self.shortcuts.items())
        print(f"\n🚀 MIDI Selector iniciado — Atajos: {keys}")

    def shutdown(self):
        print("\n🛑 Cerrando...")
        self.running = False
        self._send_all_notes_off()

        if self.keyboard_listener:
            self.keyboard_listener.stop()
            self.keyboard_listener = None

        self._close_output_ports()
        self.active_shortcut = None
        self.sustain_pressed = False
        print("✅ Salidas liberadas — entradas siguen activas")
