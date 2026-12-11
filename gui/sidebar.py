"""A scrollable viewport for task controls on smaller displays."""

import tkinter as tk
from tkinter import ttk


def sidebar_controls(parent, width, gap=12):
    container = ttk.Frame(parent)
    container.pack(side="left", fill="y", padx=(0, gap))
    canvas = tk.Canvas(container, width=width, height=1, highlightthickness=0)
    scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
    scrollbar.pack(side="right", fill="y")
    canvas.configure(yscrollcommand=scrollbar.set, background=ttk.Style(parent).lookup("TFrame", "background"))
    canvas.pack(side="left", fill="both", expand=True)
    controls = ttk.Frame(canvas)
    item = canvas.create_window(0, 0, window=controls, anchor="nw")
    controls.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox(item)))
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(item, width=event.width))
    return controls
