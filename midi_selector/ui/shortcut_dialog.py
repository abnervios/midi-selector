import tkinter as tk
from tkinter import ttk

from midi_selector.core.shortcut import Shortcut, OutputSlot


class ShortcutDialog(tk.Toplevel):
    def __init__(self, parent, shortcut: Shortcut = None, on_save=None,
                 existing_keys=None, input_names=None, router=None):
        super().__init__(parent)
        self.result = None
        self.on_save = on_save
        self.existing_keys = existing_keys or set()
        self.input_names = input_names or ["MIDI-input"]
        self.router = router

        if shortcut:
            self.shortcut = shortcut.copy()
            self.editing = True
        else:
            self.shortcut = Shortcut(key="", label="")
            self.editing = False

        self.title("Editar Atajo" if self.editing else "Nuevo Atajo")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        main = ttk.Frame(self, padding=12)
        main.pack(fill='both', expand=True)

        row = 0
        ttk.Label(main, text="Tecla:").grid(row=row, column=0, sticky='w', padx=4, pady=4)
        self.key_var = tk.StringVar(value=self.shortcut.key)
        self.key_entry = ttk.Entry(main, textvariable=self.key_var, width=6)
        self.key_entry.grid(row=row, column=1, sticky='w', padx=4, pady=4)

        row = 1
        ttk.Label(main, text="Etiqueta:").grid(row=row, column=0, sticky='w', padx=4, pady=4)
        self.label_var = tk.StringVar(value=self.shortcut.label)
        self.label_entry = ttk.Entry(main, textvariable=self.label_var, width=20)
        self.label_entry.grid(row=row, column=1, sticky='w', padx=4, pady=4)

        row = 2
        out_frame = ttk.LabelFrame(main, text="Salidas", padding=6)
        out_frame.grid(row=row, column=0, columnspan=2, sticky='ew', pady=(8, 0))

        self.outputs_frame = ttk.Frame(out_frame)
        self.outputs_frame.pack(fill='x')

        self.output_widgets: list[dict] = []
        for slot in self.shortcut.outputs:
            self._add_output_row(slot)

        btn_row = ttk.Frame(out_frame)
        btn_row.pack(fill='x', pady=(6, 0))
        ttk.Button(btn_row, text="+ Agregar salida", command=self._add_output_row).pack()

        row = 3
        btn_frame = ttk.Frame(main)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=(12, 0))
        ttk.Button(btn_frame, text="Guardar", command=self._save).pack(side='left', padx=4)
        ttk.Button(btn_frame, text="Cancelar", command=self.destroy).pack(side='left', padx=4)

        self.key_entry.focus_set()
        self.wait_window()

    def _add_output_row(self, slot: OutputSlot = None):
        if slot is None:
            slot = OutputSlot(name="", note_low=0, note_high=127)

        idx = len(self.output_widgets)
        row_frame = ttk.Frame(self.outputs_frame)
        row_frame.pack(fill='x', pady=2)

        name_var = tk.StringVar(value=slot.name)
        default_input = slot.input_name if slot.input_name in self.input_names else self.input_names[0]
        input_var = tk.StringVar(value=default_input)
        low_var = tk.IntVar(value=slot.note_low)
        high_var = tk.IntVar(value=slot.note_high)
        transp_var = tk.IntVar(value=slot.transpose)
        active_var = tk.BooleanVar(value=slot.active)

        ttk.Label(row_frame, text="Nombre:", width=6).pack(side='left')
        name_entry = ttk.Entry(row_frame, textvariable=name_var, width=8)
        name_entry.pack(side='left', padx=2)

        ttk.Label(row_frame, text="Entrada:").pack(side='left')
        input_combo = ttk.Combobox(row_frame, textvariable=input_var,
                                   values=self.input_names, width=10, state='readonly')
        input_combo.pack(side='left', padx=2)

        ttk.Label(row_frame, text="From:").pack(side='left')
        low_spin = ttk.Spinbox(row_frame, from_=0, to=127, textvariable=low_var, width=4)
        low_spin.pack(side='left', padx=1)

        ttk.Button(row_frame, text="🎵", width=3,
                   command=lambda: self._learn(input_var.get(), low_var)).pack(side='left')

        ttk.Label(row_frame, text="To:").pack(side='left')
        high_spin = ttk.Spinbox(row_frame, from_=0, to=127, textvariable=high_var, width=4)
        high_spin.pack(side='left', padx=1)

        ttk.Button(row_frame, text="🎵", width=3,
                   command=lambda: self._learn(input_var.get(), high_var)).pack(side='left')

        ttk.Label(row_frame, text="T:").pack(side='left')
        transp_spin = ttk.Spinbox(row_frame, from_=-24, to=24, textvariable=transp_var, width=4)
        transp_spin.pack(side='left', padx=1)

        active_cb = ttk.Checkbutton(row_frame, variable=active_var)
        active_cb.pack(side='left', padx=2)

        def remove():
            row_frame.destroy()
            self.output_widgets.pop(idx)
            self.shortcut.remove_output(idx)

        ttk.Button(row_frame, text="✕", width=2, command=remove).pack(side='left', padx=1)

        self.output_widgets.append({
            'frame': row_frame,
            'input_var': input_var,
            'name_var': name_var,
            'low_var': low_var,
            'high_var': high_var,
            'transp_var': transp_var,
            'active_var': active_var,
        })

    def _learn(self, input_name, target_var):
        if not self.router:
            return
        msg_text = f"Toca una nota en tu controlador\n(entrada: {input_name})"
        popup = tk.Toplevel(self)
        popup.title("Learn")
        popup.resizable(False, False)
        popup.transient(self)
        popup.grab_set()
        ttk.Label(popup, text=msg_text, padding=20).pack()
        popup.after(5000, popup.destroy)

        def on_note(note):
            try:
                popup.destroy()
            except Exception:
                pass
            target_var.set(note)

        self.router.set_learn(on_note)

    def _save(self):
        key = self.key_var.get().strip()
        label = self.label_var.get().strip()

        if not key:
            return
        if not label:
            label = key

        others = self.existing_keys - {self.shortcut.key if self.editing else ''}
        if key in others:
            return

        self.shortcut.key = key
        self.shortcut.label = label

        self.shortcut.outputs.clear()
        for w in self.output_widgets:
            self.shortcut.add_output(OutputSlot(
                name=w['name_var'].get().strip(),
                input_name=w['input_var'].get(),
                note_low=w['low_var'].get(),
                note_high=w['high_var'].get(),
                transpose=w['transp_var'].get(),
                active=w['active_var'].get(),
            ))

        if self.on_save:
            self.on_save(self.shortcut)
        self.destroy()
