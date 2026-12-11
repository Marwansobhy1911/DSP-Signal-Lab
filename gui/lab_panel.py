"""Shared controls for correlation and filtering."""

import tkinter as tk
from tkinter import messagebox, ttk
from .plot import SignalPlot
from .sidebar import sidebar_controls


class LabPanel(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=8)
        self.controls = sidebar_controls(self, 284)
        display = ttk.Frame(self)
        display.pack(side="left", fill="both", expand=True)
        self.status = tk.StringVar(self)
        ttk.Label(display, textvariable=self.status, wraplength=480).pack(anchor="w")
        self.plot = SignalPlot(display)
        self.plot.pack(fill="both", expand=True)

    def field(self, title, value="", browse=None):
        ttk.Label(self.controls, text=title).pack(anchor="w")
        row = ttk.Frame(self.controls)
        row.pack(fill="x", pady=(0, 3))
        var = tk.StringVar(self, value=str(value))
        ttk.Entry(row, textvariable=var, width=28).pack(side="left", fill="x", expand=True)
        if browse:
            def choose():
                path = browse()
                if path:
                    var.set(path)
            ttk.Button(row, text="Browse", command=choose).pack(side="left")
        return var

    def button(self, label, action):
        def run():
            try:
                action()
            except (ValueError, OSError, KeyError) as error:
                messagebox.showerror(label, str(error), parent=self)
        ttk.Button(self.controls, text=label, command=run).pack(fill="x", pady=2)

    def verify(self, checks):
        results = checks()
        message = "\n".join(f"{'PASS' if passed else 'FAIL'}  {name}" for name, passed in results)
        messagebox.showinfo("Lab verification", message, parent=self)
