import tkinter as tk
from tkinter import ttk, messagebox

from midi_selector.core.router import Router
from midi_selector.core.shortcut import Shortcut, OutputSlot
from midi_selector.core.cc_route import CCRoute
from midi_selector.core.input_port import InputPort
from midi_selector.core.note_utils import note_to_name
from midi_selector.core import preset as preset_mod
from .shortcut_dialog import ShortcutDialog
from .cc_route_dialog import CCRouteDialog
from .input_dialog import InputDialog


class MainWindow:
    def __init__(self, root):
        self.root = root
        self.router = Router()
        preset_mod.auto_load(self.router)
        self._build_ui()
        self._refresh_all()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # -- Public methods for CLI --

    def load_preset_by_name(self, name: str):
        try:
            preset_mod.load_preset(name, self.router)
        except FileNotFoundError as e:
            print(f"⚠️ {e}")
            return
        self._refresh_all()

    def start_router(self):
        self._do_start()

    def stop_router(self):
        if self.router.running:
            self._do_stop()

    # -- UI building --

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill='both', expand=True)

        canvas = tk.Canvas(main, borderwidth=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(main, orient="vertical", command=canvas.yview)
        self._scrollable = ttk.Frame(canvas)

        def _on_scrollable_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        self._scrollable.bind("<Configure>", _on_scrollable_configure)

        def _on_canvas_configure(event):
            canvas.itemconfig(_canvas_window_id, width=event.width)
        canvas.bind("<Configure>", _on_canvas_configure)
        _canvas_window_id = canvas.create_window(
            (0, 0), window=self._scrollable, anchor="nw"
        )
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel, add='+')
        canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"), add='+')
        canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units"), add='+')

        sf = self._scrollable

        # Inputs
        self.in_container = ttk.LabelFrame(sf, text="Inputs", padding=6)
        self.in_container.pack(fill='x', pady=(0, 6))
        in_header = ttk.Frame(self.in_container)
        in_header.pack(fill='x')
        ttk.Button(in_header, text="+ Add Input", command=self._add_input).pack(side='right')
        self.in_list = ttk.Frame(self.in_container)
        self.in_list.pack(fill='x', pady=(4, 0))

        # CC Routes
        self.cc_container = ttk.LabelFrame(sf, text="CC Routes (globales)", padding=6)
        self.cc_container.pack(fill='x', pady=(0, 6))
        cc_header = ttk.Frame(self.cc_container)
        cc_header.pack(fill='x')
        ttk.Button(cc_header, text="+ Add CC", command=self._add_cc_route).pack(side='right')
        self.cc_list = ttk.Frame(self.cc_container)
        self.cc_list.pack(fill='x', pady=(4, 0))

        # Shortcuts
        self.sc_container = ttk.LabelFrame(sf, text="Atajos", padding=6)
        self.sc_container.pack(fill='x', pady=(0, 0))
        sc_header = ttk.Frame(self.sc_container)
        sc_header.pack(fill='x')
        ttk.Button(sc_header, text="+ Add Atajo", command=self._add_shortcut).pack(side='right')
        self.sc_list = ttk.Frame(self.sc_container)
        self.sc_list.pack(fill='x', pady=(4, 0))

        # Controls
        ctrl_frame = ttk.Frame(main)
        ctrl_frame.pack(fill='x', pady=(10, 0))
        ttk.Button(ctrl_frame, text="💾 Save Preset", command=self._save_preset).pack(side='left', padx=2)
        ttk.Button(ctrl_frame, text="📂 Load Preset", command=self._load_preset).pack(side='left', padx=2)
        self.start_btn = ttk.Button(ctrl_frame, text="▶  START", command=self._toggle_start)
        self.start_btn.pack(side='right')

    def _refresh_all(self):
        self._refresh_inputs()
        self._refresh_cc_routes()
        self._refresh_shortcuts()
        self._update_input_names()

    def _update_input_names(self):
        self._input_names = list(self.router.input_ports.keys()) or ["MIDI-input"]

    # -- Inputs --

    def _refresh_inputs(self):
        for w in self.in_list.winfo_children():
            w.destroy()
        if not self.router.input_ports:
            ttk.Label(self.in_list, text="(sin entradas)", foreground="gray").pack(anchor='w')
        else:
            for name in sorted(self.router.input_ports.keys()):
                ip = self.router.input_ports[name]
                row = ttk.Frame(self.in_list)
                row.pack(fill='x', pady=1)
                prefix = "●" if ip.midi_port else "○"
                ttk.Label(row, text=f"{prefix} {name}",
                          font=("", 9, "bold")).pack(side='left')
                if self.router.running:
                    ttk.Label(row, text="●", foreground="green").pack(side='right', padx=4)
                else:
                    ttk.Button(row, text="Editar", width=5,
                               command=lambda n=name: self._edit_input(n)).pack(side='right', padx=2)
                    if len(self.router.input_ports) > 1:
                        ttk.Button(row, text="✕", width=3,
                                   command=lambda n=name: self._remove_input(n)).pack(side='right')

    def _add_input(self):
        if self.router.running:
            return

        def on_save(name):
            if name in self.router.input_ports:
                return
            self.router.add_input_port(InputPort(name))
            self._refresh_all()
        InputDialog(self.root, on_save=on_save)

    def _edit_input(self, old_name):
        if self.router.running:
            return

        def on_save(new_name):
            if new_name != old_name and new_name in self.router.input_ports:
                return
            self.router.rename_input_port(old_name, new_name)
            self._refresh_all()
        InputDialog(self.root, name=old_name, on_save=on_save)

    def _remove_input(self, name):
        if self.router.running or len(self.router.input_ports) <= 1:
            return
        self.router.remove_input_port(name)
        self._refresh_all()

    # -- CC Routes --

    def _refresh_cc_routes(self):
        for w in self.cc_list.winfo_children():
            w.destroy()
        if not self.router.cc_routes:
            ttk.Label(self.cc_list, text="(sin rutas CC)", foreground="gray").pack(anchor='w')
        else:
            for idx, route in enumerate(self.router.cc_routes):
                row = ttk.Frame(self.cc_list)
                row.pack(fill='x', pady=1)
                inp = route.input_name if route.input_name else "(todas)"
                ttk.Label(row,
                          text=f"CC {route.cc_number:>3} → MIDI-{route.port_name}  [{inp}]").pack(side='left')
                ttk.Label(row, text=f"({route.label})", foreground="gray").pack(side='left', padx=6)
                if self.router.running:
                    status = "●" if route.midi_port else "○"
                    ttk.Label(row, text=status,
                              foreground="green" if route.midi_port else "red").pack(side='right', padx=4)
                ttk.Button(row, text="✕", width=3,
                           command=lambda i=idx: self._remove_cc_route(i)).pack(side='right')

    def _add_cc_route(self):
        if self.router.running:
            return

        def on_save(route):
            self.router.add_cc_route(route)
            self._refresh_cc_routes()
        CCRouteDialog(self.root, on_save=on_save, input_names=self._input_names)

    def _remove_cc_route(self, index):
        if self.router.running:
            return
        self.router.remove_cc_route(index)
        self._refresh_cc_routes()

    # -- Shortcuts --

    def _refresh_shortcuts(self):
        for w in self.sc_list.winfo_children():
            w.destroy()
        if not self.router.shortcuts:
            ttk.Label(self.sc_list, text="(sin atajos)", foreground="gray").pack(anchor='w')
            return

        active_key = self.router.active_shortcut.key if self.router.active_shortcut else None
        for key in sorted(self.router.shortcuts.keys()):
            sc = self.router.shortcuts[key]
            is_active = (key == active_key)
            card = ttk.Frame(self.sc_list, relief='solid', borderwidth=1)
            card.pack(fill='x', pady=3)
            header = ttk.Frame(card)
            header.pack(fill='x', padx=6, pady=4)
            prefix = "▶" if is_active else " "
            ttk.Label(header, text=f"{prefix} [{sc.key}] {sc.label}",
                      font=("", 10, "bold" if is_active else "normal")).pack(side='left')
            btn_frame = ttk.Frame(header)
            btn_frame.pack(side='right')
            ttk.Button(btn_frame, text="Editar", width=6,
                       command=lambda s=sc: self._edit_shortcut(s)).pack(side='left', padx=2)
            ttk.Button(btn_frame, text="✕", width=3,
                       command=lambda k=key: self._remove_shortcut(k)).pack(side='left')
            for slot in sc.outputs:
                range_str = f"{note_to_name(slot.note_low)}-{note_to_name(slot.note_high)}"
                active_str = "☑" if slot.active else "☐"
                transp_str = f"transp:{slot.transpose}" if slot.transpose else ""
                info = f"   {active_str} MIDI-{slot.name}  [{slot.input_name}]  {range_str}  {transp_str}"
                ttk.Label(card, text=info, font=("", 9)).pack(anchor='w', padx=16)

    def _add_shortcut(self):
        if self.router.running:
            return

        def on_save(sc):
            self.router.add_shortcut(sc)
            self._refresh_shortcuts()
        ShortcutDialog(self.root, on_save=on_save,
                       existing_keys=set(self.router.shortcuts.keys()),
                       input_names=self._input_names, router=self.router)

    def _edit_shortcut(self, sc):
        if self.router.running:
            return

        def on_save(new_sc):
            self.router.update_shortcut(sc.key, new_sc)
            self._refresh_shortcuts()
        ShortcutDialog(self.root, shortcut=sc, on_save=on_save,
                       existing_keys=set(self.router.shortcuts.keys()),
                       input_names=self._input_names, router=self.router)

    def _remove_shortcut(self, key):
        if self.router.running:
            return
        self.router.remove_shortcut(key)
        self._refresh_shortcuts()

    # -- Presets --

    def _save_preset(self):
        if self.router.running:
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Guardar Preset")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=12)
        frame.pack()
        ttk.Label(frame, text="Nombre del preset:").grid(row=0, column=0, padx=4, pady=4)
        name_var = tk.StringVar()
        entry = ttk.Entry(frame, textvariable=name_var, width=20)
        entry.grid(row=0, column=1, padx=4, pady=4)
        entry.focus_set()

        def save():
            name = name_var.get().strip()
            if not name:
                return
            path = preset_mod.save_preset(name, self.router)
            dialog.destroy()
            messagebox.showinfo("Guardado", f"Preset guardado:\n{path}")
        ttk.Button(frame, text="Guardar", command=save).grid(row=1, column=0, columnspan=2, pady=8)

    def _load_preset(self):
        if self.router.running:
            return
        presets = preset_mod.list_presets()
        if not presets:
            messagebox.showinfo("Cargar Preset", "No hay presets guardados.")
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Cargar Preset")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=12)
        frame.pack()
        ttk.Label(frame, text="Selecciona un preset:").pack(pady=4)
        listbox = tk.Listbox(frame, height=min(len(presets), 12), width=30)
        for p in presets:
            listbox.insert('end', p)
        listbox.pack(pady=4)
        listbox.focus_set()

        def load():
            sel = listbox.curselection()
            if not sel:
                return
            name = listbox.get(sel[0])
            preset_mod.load_preset(name, self.router)
            dialog.destroy()
            self._refresh_all()

        def remove():
            sel = listbox.curselection()
            if not sel:
                return
            name = listbox.get(sel[0])
            import os
            os.remove(preset_mod._preset_path(name))
            dialog.destroy()
            self._load_preset()

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=8)
        ttk.Button(btn_frame, text="Cargar", command=load).pack(side='left', padx=4)
        ttk.Button(btn_frame, text="Eliminar", command=remove).pack(side='left', padx=4)
        ttk.Button(btn_frame, text="Cancelar", command=dialog.destroy).pack(side='left', padx=4)

    # -- Start / Stop --

    def _do_start(self):
        if not self.router.shortcuts:
            messagebox.showwarning("Iniciar", "Agrega al menos un atajo antes de iniciar.")
            return
        self.router.start()
        self.start_btn.config(text="■  STOP")
        self._refresh_all()

    def _do_stop(self):
        self.router.shutdown()
        self.start_btn.config(text="▶  START")
        self._refresh_all()

    def _toggle_start(self):
        if self.router.running:
            self._do_stop()
        else:
            self._do_start()

    def _on_close(self):
        # Full cleanup on exit
        for ip in self.router.input_ports.values():
            if ip.midi_port:
                ip.midi_port.close()
        if self.router.running:
            self.router.shutdown()
        self.root.destroy()
