"""Signal data structures and file I/O operations."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


@dataclass
class Signal:
    """Discrete-time signal representation.
    
    Supports both .values and .samples for accessing sample amplitudes.
    """
    indices: list[int]
    values: list[float] = None  # type: ignore[assignment]
    name: str = "Signal"
    samples: list[float] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.values is None and self.samples is not None:
            self.values = self.samples
        elif self.values is not None and self.samples is None:
            self.samples = self.values
        elif self.values is None and self.samples is None:
            self.values = []
            self.samples = []

        if len(self.indices) != len(self.values):
            raise ValueError("Every signal index must have a matching sample.")
        if len(set(self.indices)) != len(self.indices):
            raise ValueError("Signal indices must be unique.")

        # Sort indices and values in ascending order of index
        pairs = sorted(zip(self.indices, self.values))
        self.indices = [int(i) for i, _ in pairs]
        self.values = [float(v) for _, v in pairs]
        self.samples = self.values

    def to_dict(self) -> dict[int, float]:
        """Return a mapping of index -> sample value."""
        return dict(zip(self.indices, self.values))


def read_signal(path: str | Path) -> Signal:
    """Read a discrete-time signal from a .txt file.
    
    Supports:
    1. Standard 1-line header:
       Line 1: N (number of samples)
       Line 2..: index value
    2. Lab fixture 3-line header:
       Line 1: 0 (signal type)
       Line 2: 0 (periodicity)
       Line 3: N (number of samples)
       Line 4..: index value
    """
    path_obj = Path(path)
    if not path_obj.exists():
        raise FileNotFoundError(f"Signal file not found: {path_obj}")

    lines = path_obj.read_text(encoding="utf-8-sig").splitlines()
    rows = [(number, re.split(r"[\s,]+", line.strip())) for number, line in enumerate(lines, 1) if line.strip()]
    if not rows:
        raise ValueError("The file is empty.")

    start = 1
    count = -1

    # Check 1-line header
    try:
        if len(rows[0][1]) == 1:
            first_val = int(rows[0][1][0])
            if first_val == len(rows) - 1:
                count = first_val
                start = 1
    except (ValueError, IndexError):
        pass

    # Check 3-line header (course fixtures)
    if count < 0:
        try:
            if len(rows) >= 3 and len(rows[2][1]) == 1:
                third_val = int(rows[2][1][0])
                if third_val == len(rows) - 3 or (len(rows) >= 4 and all(len(r[1]) == 1 for r in rows[:3])):
                    count = third_val
                    start = 3
        except (ValueError, IndexError):
            pass

    # Fallback header detection
    if count < 0:
        if len(rows) >= 4 and all(len(r[1]) == 1 for r in rows[:3]):
            try:
                count = int(rows[2][1][0])
                start = 3
            except ValueError:
                raise ValueError("Could not find valid sample count in file header.") from None
        elif len(rows) >= 2 and len(rows[0][1]) == 1:
            try:
                count = int(rows[0][1][0])
                start = 1
            except ValueError:
                raise ValueError("Could not find valid sample count in file header.") from None
        else:
            raise ValueError("Unrecognized file format. Expected sample count on line 1 or line 3.")

    sample_rows = rows[start:]
    if len(sample_rows) != count:
        raise ValueError(f"File declares {count} samples, but contains {len(sample_rows)} sample rows.")

    indices: list[int] = []
    values: list[float] = []
    for line_no, fields in sample_rows:
        if len(fields) != 2:
            raise ValueError(f"Line {line_no}: expected `index value`, got {' '.join(fields)}.")
        try:
            val_idx = float(fields[0])
            if not val_idx.is_integer():
                raise ValueError(f"Index must be an integer, got {fields[0]}.")
            index = int(val_idx)
            val = float(fields[1])
        except ValueError as err:
            raise ValueError(f"Line {line_no}: {err}") from None
        indices.append(index)
        values.append(val)

    return Signal(indices=indices, values=values, name=path_obj.name)


def write_signal(path: str | Path, signal: Signal, header_format: str = "course") -> None:
    """Save signal to file.
    
    header_format='course': writes 3-line header (0, 0, N) compatible with lab test functions.
    header_format='simple': writes 1-line header (N) described in task 1 doc.
    """
    with Path(path).open("w", encoding="utf-8") as file:
        if header_format == "course":
            file.write("0\n0\n")
        file.write(f"{len(signal.indices)}\n")
        for index, value in zip(signal.indices, signal.values):
            val_str = f"{int(value)}" if value.is_integer() else f"{value:g}"
            file.write(f"{index} {val_str}\n")
