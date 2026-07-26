import tkinter as tk
from .main_window import MainWindow


class App:
    def __init__(self, preset_name=None, start=False):
        self.root = tk.Tk()
        self.root.title("MIDI Selector")
        self.root.minsize(500, 300)
        self.main_window = MainWindow(self.root)

        if preset_name:
            self.main_window.load_preset_by_name(preset_name)

        if start:
            self.main_window.start_router()

    def run(self):
        self.root.mainloop()
