class CCRoute:
    def __init__(self, cc_number: int, port_name: str, label: str = "",
                 input_name: str = ""):
        self.cc_number = max(0, min(cc_number, 127))
        self.port_name = port_name
        self.label = label if label else f"CC{cc_number}"
        self.input_name = input_name
        self.midi_port = None
