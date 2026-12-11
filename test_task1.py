"""Test runner for Task 1: verifies all operations against the provided Lab 1 fixtures."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from main import read_signal, add_signals, subtract_signals, multiply_signal, shift_signal, fold_signal

def run_tests():
    test_dir = Path(__file__).resolve().parent / "Lab1" / "Task 1 testcases and testing functions"
    if not test_dir.exists():
        print(f"Error: Fixtures directory not found: {test_dir}")
        sys.exit(1)

    def read_expected_fixture(path: Path) -> tuple[list[int], list[float]]:
        lines = [l.strip() for l in path.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
        # Skip 3 header lines (0, 0, N)
        indices, samples = [], []
        for line in lines[3:]:
            parts = line.split()
            if len(parts) == 2:
                indices.append(int(parts[0]))
                samples.append(float(parts[1]))
        return indices, samples

    print("=" * 65)
    print("        DSP Task 1 - Automated Verification Test Suite         ")
    print("=" * 65)

    try:
        s1 = read_signal(test_dir / "Signal1.txt")
        s2 = read_signal(test_dir / "Signal2.txt")
        print(f"Loaded Signal1: {len(s1.indices)} samples, range [{s1.indices[0]} .. {s1.indices[-1]}]")
        print(f"Loaded Signal2: {len(s2.indices)} samples, range [{s2.indices[0]} .. {s2.indices[-1]}]")
    except Exception as exc:
        print(f"Failed to load input signals: {exc}")
        sys.exit(1)

    tests = [
        ("1. Addition (Signal1 + Signal2)", add_signals([s1, s2]), test_dir / "add.txt"),
        ("2. Subtraction (Signal1 - Signal2)", subtract_signals(s1, s2), test_dir / "subtract.txt"),
        ("3. Multiplication by 5", multiply_signal(s1, 5), test_dir / "mul5.txt"),
        ("4. Advance by 3 steps (x[n+3])", shift_signal(s1, 3, advance=True), test_dir / "advance3.txt"),
        ("5. Delay by 3 steps (x[n-3])", shift_signal(s1, 3, advance=False), test_dir / "delay3.txt"),
        ("6. Folding around 0 (x[-n])", fold_signal(s1), test_dir / "folding.txt"),
    ]

    all_passed = True
    print("\nRunning operations against expected fixture outputs:\n")

    for test_name, result_signal, exp_path in tests:
        exp_indices, exp_samples = read_expected_fixture(exp_path)
        
        len_ok = len(result_signal.indices) == len(exp_indices) and len(result_signal.samples) == len(exp_samples)
        idx_ok = (result_signal.indices == exp_indices)
        val_ok = len_ok and all(abs(a - b) < 0.01 for a, b in zip(result_signal.samples, exp_samples))
        
        passed = len_ok and idx_ok and val_ok

        status = "PASSED [OK]" if passed else "FAILED [X]"
        print(f"  {test_name:<38} : {status}")

        if not passed:
            all_passed = False
            print(f"    Expected indices: {exp_indices}")
            print(f"    Result indices:   {result_signal.indices}")
            print(f"    Expected samples: {exp_samples}")
            print(f"    Result samples:   {result_signal.samples}")

    print("\n" + "=" * 65)
    if all_passed:
        print("RESULT: ALL 6 TEST CASES PASSED SUCCESSFULLY (100% MATCH)!")
    else:
        print("RESULT: SOME TESTS FAILED.")
    print("=" * 65)

    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(run_tests())
