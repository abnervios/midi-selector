from .note_utils import note_to_name


class OutputSlot:
    def __init__(self, name: str, input_name: str = "MIDI-input",
                 note_low: int = 0, note_high: int = 127,
                 transpose: int = 0, active: bool = True):
        self.name = name
        self.input_name = input_name
        self.note_low = max(0, min(note_low, 127))
        self.note_high = max(0, min(note_high, 127))
        self.transpose = transpose
        self.active = active
        self.midi_port = None

    @property
    def range_str(self) -> str:
        return f"{note_to_name(self.note_low)}-{note_to_name(self.note_high)}"

    def copy(self):
        return OutputSlot(self.name, self.input_name, self.note_low,
                          self.note_high, self.transpose, self.active)


class Shortcut:
    def __init__(self, key: str, label: str = None):
        self.key = key
        self.label = label if label else key
        self.outputs: list[OutputSlot] = []

    def add_output(self, output: OutputSlot):
        self.outputs.append(output)

    def remove_output(self, index: int):
        if 0 <= index < len(self.outputs):
            self.outputs.pop(index)

    @property
    def active_outputs(self):
        return [o for o in self.outputs if o.active]

    def copy(self):
        s = Shortcut(self.key, self.label)
        s.outputs = [o.copy() for o in self.outputs]
        return s
