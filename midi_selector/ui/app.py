import os
import tkinter as tk
from PIL import Image, ImageTk
from .main_window import MainWindow


class App:
    def __init__(self, preset_name=None):
        self.root = tk.Tk()
        self.root.title("MIDI Selector")
        self.root.minsize(500, 300)

        icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "icon.png")
        if os.path.exists(icon_path):
            img = ImageTk.PhotoImage(Image.open(icon_path))
            self.root.iconphoto(True, img)

        self.main_window = MainWindow(self.root)

        if preset_name:
            self.main_window.load_preset_by_name(preset_name)

    def run(self):
        self.root.mainloop()
