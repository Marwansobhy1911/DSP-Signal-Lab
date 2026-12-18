"""Shared controls for correlation and filtering."""

import inspect
from pathlib import Path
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

    def show_calculation_code(self):
        """Display the actual implementation and its current location."""
        window = tk.Toplevel(self)
        window.title("Calculation code")
        window.geometry("850x520")
        window.columnconfigure(0, weight=1)
        window.rowconfigure(2, weight=1)
        picker = ttk.Combobox(window, values=list(self.calculations), state="readonly")
        picker.grid(row=0, column=0, sticky="ew", padx=10, pady=8)
        location = ttk.Label(window)
        location.grid(row=1, column=0, sticky="w", padx=10, pady=4)
        source = tk.Text(window, wrap="none", font=("Consolas", 11), padx=10, pady=8)
        source.grid(row=2, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(window, command=source.yview)
        vertical.grid(row=2, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(window, orient="horizontal", command=source.xview)
        horizontal.grid(row=3, column=0, sticky="ew")
        source.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)

        def display(event=None):
            function = self.calculations[picker.get()]
            path = Path(inspect.getfile(function))
            lines, start = inspect.getsourcelines(function)
            location.configure(text=f"{path.parent.name}/{path.name}   line {start}   {function.__name__}")
            source.configure(state="normal")
            source.delete("1.0", "end")
            source.insert("1.0", "".join(lines))
            source.configure(state="disabled")
            source.yview_moveto(0)
            source.xview_moveto(0)

        picker.bind("<<ComboboxSelected>>", display)
        picker.current(0)
        display()
