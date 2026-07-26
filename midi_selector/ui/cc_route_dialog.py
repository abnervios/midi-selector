import tkinter as tk
from tkinter import ttk

from midi_selector.core.cc_route import CCRoute


class CCRouteDialog(tk.Toplevel):
    def __init__(self, parent, route: CCRoute = None, on_save=None,
                 input_names=None):
        super().__init__(parent)
        self.result = None
        self.on_save = on_save
        self.input_names = input_names or ["(todas las entradas)"]

        self.title("Ruta CC" if not route else "Editar Ruta CC")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill='both', expand=True)

        ttk.Label(frame, text="Nº CC:").grid(row=0, column=0, sticky='w', padx=4, pady=4)
        self.cc_var = tk.IntVar(value=route.cc_number if route else 0)
        self.cc_spin = ttk.Spinbox(frame, from_=0, to=127, textvariable=self.cc_var, width=6)
        self.cc_spin.grid(row=0, column=1, sticky='w', padx=4, pady=4)

        ttk.Label(frame, text="Nombre puerto:").grid(row=1, column=0, sticky='w', padx=4, pady=4)
        self.port_entry = ttk.Entry(frame, width=20)
        self.port_entry.insert(0, route.port_name if route else "")
        self.port_entry.grid(row=1, column=1, sticky='w', padx=4, pady=4)

        ttk.Label(frame, text="Etiqueta:").grid(row=2, column=0, sticky='w', padx=4, pady=4)
        self.label_entry = ttk.Entry(frame, width=20)
        self.label_entry.insert(0, route.label if route else "")
        self.label_entry.grid(row=2, column=1, sticky='w', padx=4, pady=4)

        ttk.Label(frame, text="Entrada:").grid(row=3, column=0, sticky='w', padx=4, pady=4)
        choices = self.input_names + ["(todas las entradas)"]
        self.input_var = tk.StringVar(
            value=route.input_name if route and route.input_name else "(todas las entradas)")
        self.input_combo = ttk.Combobox(frame, textvariable=self.input_var,
                                         values=choices, width=18, state='readonly')
        self.input_combo.grid(row=3, column=1, sticky='w', padx=4, pady=4)

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=(12, 0))

        ttk.Button(btn_frame, text="Guardar", command=self._save).pack(side='left', padx=4)
        ttk.Button(btn_frame, text="Cancelar", command=self.destroy).pack(side='left', padx=4)

        self.cc_spin.focus_set()
        self.wait_window()

    def _save(self):
        try:
            cc = int(self.cc_var.get())
        except ValueError:
            return
        port = self.port_entry.get().strip()
        label = self.label_entry.get().strip()
        if not port:
            return
        input_name = self.input_var.get()
        if input_name == "(todas las entradas)":
            input_name = ""
        route = CCRoute(cc, port, label, input_name)
        if self.on_save:
            self.on_save(route)
        self.destroy()
