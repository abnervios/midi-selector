import tkinter as tk
from tkinter import ttk

from midi_selector.core.input_port import InputPort


class InputDialog(tk.Toplevel):
    def __init__(self, parent, name: str = "", on_save=None):
        super().__init__(parent)
        self.on_save = on_save

        self.title("Editar entrada" if name else "Nueva entrada")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill='both', expand=True)

        ttk.Label(frame, text="Nombre:").grid(row=0, column=0, sticky='w', padx=4, pady=4)
        self.name_var = tk.StringVar(value=name)
        self.name_entry = ttk.Entry(frame, textvariable=self.name_var, width=20)
        self.name_entry.grid(row=0, column=1, sticky='w', padx=4, pady=4)
        self.name_entry.focus_set()

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=1, column=0, columnspan=2, pady=(12, 0))
        ttk.Button(btn_frame, text="Guardar", command=self._save).pack(side='left', padx=4)
        ttk.Button(btn_frame, text="Cancelar", command=self.destroy).pack(side='left', padx=4)

        self.wait_window()

    def _save(self):
        name = self.name_var.get().strip()
        if not name:
            return
        if self.on_save:
            self.on_save(name)
        self.destroy()
