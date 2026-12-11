"""Compatibility imports for the lab panels."""

from .task7_panel import Task7Panel as CorrelationPanel
from .task8_panel import Task8Panel as FirPanel
from .lab_panel import LabPanel

__all__ = ["CorrelationPanel", "FirPanel", "LabPanel"]
