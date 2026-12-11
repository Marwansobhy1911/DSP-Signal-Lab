"""Interactive signal plot canvas supporting continuous, discrete, dual-signal, and XY spectrum displays."""

from __future__ import annotations

import tkinter as tk
from typing import Sequence
from dsp.signal import Signal


class SignalPlot(tk.Canvas):
    """Interactive canvas supporting continuous (line), discrete (stem), dual-signal, and XY plots."""

    def __init__(self, master: tk.Misc, **kwargs: object):
        super().__init__(master, background="#101820", highlightthickness=0, **kwargs)
        self.signal1: Signal | None = None
        self.signal2: Signal | None = None
        self._xy1: tuple[list[float], list[float], str] | None = None
        self._xy2: tuple[list[float], list[float], str] | None = None
        self.color1: str = "#38bdf8"
        self.color2: str = "#fbbf24"
        self.label1: str | None = None
        self.label2: str | None = None
        self.x_axis_label: str = "n"
        self.y_axis_label: str = "x[n]"
        self._integer_x: bool = True
        self.dual_mode: bool = False
        # Mode can be "discrete" (stem), "continuous" (line), or "both"
        self._mode: str = "discrete"
        self.bind("<Configure>", lambda _event: self.draw())
        self.bind("<Motion>", self._on_mouse_move)
        self.hover_text_id: int | None = None

    @property
    def signal(self) -> Signal | None:
        return self.signal1

    @signal.setter
    def signal(self, sig: Signal | None) -> None:
        self.signal1 = sig
        self.signal2 = None
        self._xy1 = None
        self._xy2 = None
        self.dual_mode = False

    @property
    def mode(self) -> str:
        return self._mode

    @mode.setter
    def mode(self, val: str) -> None:
        v = val.lower().strip()
        if v in ("discrete", "stem"):
            self._mode = "discrete"
        elif v in ("continuous", "line"):
            self._mode = "continuous"
        elif v in ("both", "combined"):
            self._mode = "both"
        else:
            self._mode = "discrete"

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.draw()

    def show_signal(
        self,
        signal: Signal,
        mode: str | None = None,
        color: str | None = None,
        label: str | None = None,
    ) -> None:
        """Display a single discrete-time Signal."""
        self.signal1 = signal
        self.signal2 = None
        self._xy1 = None
        self._xy2 = None
        self.dual_mode = False
        self.x_axis_label = "n"
        self.y_axis_label = "x[n]"
        self._integer_x = True
        self.color1 = color or "#38bdf8"
        self.label1 = label
        if mode:
            self.mode = mode
        self.draw()

    def show_dual(
        self,
        signal1: Signal | None,
        signal2: Signal | None,
        mode: str | None = None,
        color1: str | None = None,
        color2: str | None = None,
        label1: str | None = None,
        label2: str | None = None,
    ) -> None:
        """Display two discrete-time signals simultaneously on the same plot."""
        self.signal1 = signal1
        self.signal2 = signal2
        self._xy1 = None
        self._xy2 = None
        self.dual_mode = bool(signal1 and signal2)
        self.x_axis_label = "n"
        self.y_axis_label = "x[n]"
        self._integer_x = True
        if color1:
            self.color1 = color1
        if color2:
            self.color2 = color2
        self.label1 = label1
        self.label2 = label2
        if mode:
            self.mode = mode
        self.draw()

    def show_xy(
        self,
        x_values: Sequence[float],
        y_values: Sequence[float],
        *,
        mode: str | None = None,
        color: str | None = None,
        label: str | None = None,
        x_label: str = "f (Hz)",
        y_label: str = "|X(f)|",
        integer_x: bool = False,
    ) -> None:
        """Display an arbitrary float (x, y) series such as Frequency vs Amplitude or Phase."""
        if len(x_values) != len(y_values):
            raise ValueError("x_values and y_values must have equal length.")
        self.signal1 = None
        self.signal2 = None
        self.dual_mode = False
        pairs = sorted(zip((float(x) for x in x_values), (float(y) for y in y_values)))
        xs = [p[0] for p in pairs]
        ys = [p[1] for p in pairs]
        series_name = label or y_label
        self._xy1 = (xs, ys, series_name)
        self._xy2 = None
        self.x_axis_label = x_label
        self.y_axis_label = y_label
        self._integer_x = integer_x
        self.color1 = color or "#38bdf8"
        self.label1 = series_name
        if mode:
            self.mode = mode
        self.draw()

    def clear(self) -> None:
        self.signal1 = None
        self.signal2 = None
        self._xy1 = None
        self._xy2 = None
        self.dual_mode = False
        self.delete("all")

    def _active_series(self) -> list[tuple[list[float], list[float], str, str, str]]:
        """Collect active plotted series as (xs, ys, primary_color, secondary_color, label)."""
        active: list[tuple[list[float], list[float], str, str, str]] = []
        if self._xy1 and self._xy1[0]:
            xs1, ys1, lbl1 = self._xy1
            active.append((xs1, ys1, self.color1, "#0284c7", self.label1 or lbl1))
            if self._xy2 and self._xy2[0]:
                xs2, ys2, lbl2 = self._xy2
                active.append((xs2, ys2, self.color2, "#d97706", self.label2 or lbl2))
            return active

        if self.dual_mode and self.signal1 and self.signal2:
            lbl1 = self.label1 or self.signal1.name or "Sig 1"
            lbl2 = self.label2 or self.signal2.name or "Sig 2"
            if self.signal1.indices:
                active.append(([float(i) for i in self.signal1.indices], self.signal1.samples, self.color1, "#0284c7", lbl1))
            if self.signal2.indices:
                active.append(([float(i) for i in self.signal2.indices], self.signal2.samples, self.color2, "#d97706", lbl2))
        elif self.signal1 and self.signal1.indices:
            lbl = self.label1 or self.signal1.name or "Signal"
            active.append(([float(i) for i in self.signal1.indices], self.signal1.samples, self.color1, "#0284c7", lbl))
        elif self.signal2 and self.signal2.indices:
            lbl = self.label2 or self.signal2.name or "Signal"
            active.append(([float(i) for i in self.signal2.indices], self.signal2.samples, self.color2, "#d97706", lbl))
        return active

    def draw(self) -> None:
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if width < 105 or height < 95:
            return
        left, right, top, bottom = 68, width - 32, 42, height - 48

        active_series = self._active_series()
        if not active_series or not any(xs for xs, _, _, _, _ in active_series):
            self.create_text(
                width / 2, height / 2,
                text="Generate or load a signal to display plot",
                fill="#9aabb8",
                font=("Segoe UI", 12)
            )
            return

        # Determine global bounds across all active series
        all_xs: list[float] = []
        all_ys: list[float] = []
        for xs, ys, _, _, _ in active_series:
            all_xs.extend(xs)
            all_ys.extend(ys)

        min_x, max_x = min(all_xs), max(all_xs)
        if min_x == max_x:
            min_x -= 1.0
            max_x += 1.0

        low, high = min(0.0, min(all_ys)), max(0.0, max(all_ys))
        if low == high:
            low, high = -1.0, 1.0
        pad = (high - low) * 0.18
        low_bound, high_bound = low - pad, high + pad

        def to_x(val: float) -> float:
            return left + (val - min_x) * (right - left) / (max_x - min_x)

        def to_y(val: float) -> float:
            return bottom - (val - low_bound) * (bottom - top) / (high_bound - low_bound)

        zero_y = to_y(0.0)

        # Draw subtle horizontal grid lines
        grid_steps = 4
        for step in range(grid_steps + 1):
            val = low + step * (high - low) / grid_steps
            gy = to_y(val)
            self.create_line(left, gy, right, gy, fill="#1e2c38", width=1, dash=(2, 4))
            self.create_text(left - 8, gy, text=f"{val:.3g}", fill="#74899b", font=("Segoe UI", 8), anchor="e")

        # Zero axes
        self.create_line(left, zero_y, right, zero_y, fill="#4a5f70", width=1.5)
        if min_x <= 0.0 <= max_x:
            zero_x = to_x(0.0)
            self.create_line(zero_x, top, zero_x, bottom, fill="#3d5060", width=1, dash=(3, 3))
        self.create_line(left, top, left, bottom, fill="#4a5f70", width=1.5)

        # Axis labels
        mode_label = "Continuous" if self._mode == "continuous" else ("Discrete" if self._mode == "discrete" else "Both")
        self.create_text(
            right,
            zero_y - 12 if zero_y > top + 20 else zero_y + 12,
            text=self.x_axis_label,
            fill="#9aabb8",
            font=("Segoe UI", 9, "bold"),
            anchor="e",
        )
        self.create_text(
            left + 8,
            top - 18,
            text=f"{self.y_axis_label}  ({mode_label})",
            fill="#9aabb8",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )

        # On-canvas Legend
        if len(active_series) > 1:
            lx = right - 18
            ly = top - 14
            _, _, col2, _, lbl2 = active_series[1]
            t2 = f"{lbl2[:24]}…" if len(lbl2) > 26 else lbl2
            id2 = self.create_text(lx, ly, text=f"■ {t2}", fill=col2, font=("Segoe UI", 9, "bold"), anchor="e")
            bbox2 = self.bbox(id2)
            shift_x = (bbox2[2] - bbox2[0] + 16) if bbox2 else 120

            _, _, col1, _, lbl1 = active_series[0]
            t1 = f"{lbl1[:24]}…" if len(lbl1) > 26 else lbl1
            self.create_text(lx - shift_x, ly, text=f"■ {t1}", fill=col1, font=("Segoe UI", 9, "bold"), anchor="e")
        elif len(active_series) == 1:
            _, _, col, _, lbl = active_series[0]
            t = f"{lbl[:36]}…" if len(lbl) > 38 else lbl
            self.create_text(right - 10, top - 14, text=f"■ {t}", fill=col, font=("Segoe UI", 9, "bold"), anchor="e")

        # Render series
        for idx_sig, (xs, ys, prim_color, _, _) in enumerate(active_series):
            if not xs:
                continue

            pts = [(to_x(xv), to_y(yv)) for xv, yv in zip(xs, ys)]

            # 1. Continuous representation
            if self._mode in ("continuous", "both") and len(pts) >= 2:
                flat_pts: list[float] = []
                for px, py in pts:
                    flat_pts.extend([px, py])
                dash_pat = None if idx_sig == 0 else (4, 2) if len(active_series) > 1 and self._mode == "continuous" else None
                self.create_line(*flat_pts, fill=prim_color, width=2.5, smooth=False, dash=dash_pat)

            # 2. Discrete representation: Stems and sample markers
            if self._mode in ("discrete", "both"):
                offset_x = -2.0 if (len(active_series) > 1 and idx_sig == 0) else (2.0 if len(active_series) > 1 else 0.0)
                dot_radius = 4.0 if len(active_series) == 1 else 3.5

                for xv, yv in zip(xs, ys):
                    px = to_x(xv) + offset_x
                    py = to_y(yv)
                    self.create_line(px, zero_y, px, py, fill=prim_color, width=2)
                    self.create_oval(
                        px - dot_radius, py - dot_radius,
                        px + dot_radius, py + dot_radius,
                        fill=prim_color, outline="#101820", width=1.5
                    )

            # Extra discrete markers in pure continuous mode
            if self._mode == "continuous":
                for xv, yv in zip(xs, ys):
                    px, py = to_x(xv), to_y(yv)
                    self.create_oval(px - 2.5, py - 2.5, px + 2.5, py + 2.5, fill=prim_color, outline="#101820", width=1)

        # X-axis ticks
        unique_xs = sorted(set(all_xs))
        n_samples = len(unique_xs)
        stride = 1
        if n_samples > 16:
            max_ticks = max(6, (right - left) // 55)
            stride = max(1, (n_samples + max_ticks - 1) // max_ticks)

        for idx_count, xv in enumerate(unique_xs):
            if idx_count % stride == 0 or xv == 0.0:
                px = to_x(xv)
                self.create_line(px, bottom, px, bottom + 4, fill="#4a5f70", width=1)
                tick_txt = str(int(xv)) if (self._integer_x and float(xv).is_integer()) else f"{xv:g}"
                self.create_text(px, bottom + 16, text=tick_txt, fill="#c9d5dd", font=("Segoe UI", 8))

    def _on_mouse_move(self, event: tk.Event) -> None:
        active_series = self._active_series()
        if not active_series:
            return

        width, height = self.winfo_width(), self.winfo_height()
        left, right, top, _ = 68, width - 32, 42, height - 48

        all_xs = [xv for xs, _, _, _, _ in active_series for xv in xs]
        if not all_xs:
            return

        min_x, max_x = min(all_xs), max(all_xs)
        if min_x == max_x:
            min_x -= 1.0
            max_x += 1.0

        closest_x = None
        closest_dist = float("inf")
        for xv in set(all_xs):
            px = left + (xv - min_x) * (right - left) / (max_x - min_x)
            dist = abs(px - event.x)
            if dist < closest_dist and dist < 28:
                closest_dist = dist
                closest_x = xv

        if self.hover_text_id:
            self.delete(self.hover_text_id)
            self.hover_text_id = None

        if closest_x is not None:
            x_key = "f" if self.x_axis_label.lower().startswith("f") else "n"
            x_str = str(int(closest_x)) if (self._integer_x and float(closest_x).is_integer()) else f"{closest_x:.4g}"
            unit = " Hz" if x_key == "f" else ""
            parts = [f"{x_key}={x_str}{unit}"]
            for xs, ys, _, _, lbl in active_series:
                for sx, sy in zip(xs, ys):
                    if abs(sx - closest_x) < 1e-12:
                        parts.append(f"{lbl}={sy:.4g}")
                        break
            text = "  |  ".join(parts)
            px = left + (closest_x - min_x) * (right - left) / (max_x - min_x)
            tx = max(left + 60, min(right - 60, px))
            self.hover_text_id = self.create_text(
                tx, top - 14,
                text=text,
                fill="#34d399",
                font=("Segoe UI", 9, "bold")
            )
