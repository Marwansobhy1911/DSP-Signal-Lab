from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.signal_io import read_signal
from core import operations as ops


def same(r, e):
    return r.indices == e.indices and all(abs(x - y) < 0.01 for x, y in zip(r.values, e.values))


class test:
    def __init__(self, r, e):
        self.r = r
        self.e = e


# load data
a = read_signal(BASE_DIR / "test_1" / "Signal1.txt")
b = read_signal(BASE_DIR / "test_1" / "Signal2.txt")

# 1. Subtraction
r = ops.subtract(a, b)
e = read_signal(BASE_DIR / "test_1" / "subtract.txt")
sub = test(r, e)
print("-" * 50)
print("1. Subtraction (a - b)")
print("result  :", sub.r.indices, sub.r.values)
print("expected:", sub.e.indices, sub.e.values)
print("STATUS  :", "MATCH" if same(sub.r, sub.e) else "DIFFERENT")

# 2. Multiplication
r = ops.multiply(a, 5)
e = read_signal(BASE_DIR / "test_1" / "mul5.txt")
mul5 = test(r, e)
print("-" * 50)
print("2. Multiplication (a * 5)")
print("result  :", mul5.r.indices, mul5.r.values)
print("expected:", mul5.e.indices, mul5.e.values)
print("STATUS  :", "MATCH" if same(mul5.r, mul5.e) else "DIFFERENT")

# 3. Addition
r = ops.add([a, b])
e = read_signal(BASE_DIR / "test_1" / "add.txt")
add_test = test(r, e)
print("-" * 50)
print("3. Addition (a + b)")
print("result  :", add_test.r.indices, add_test.r.values)
print("expected:", add_test.e.indices, add_test.e.values)
print("STATUS  :", "MATCH" if same(add_test.r, add_test.e) else "DIFFERENT")

# 4. Advance
r = ops.advance(a, 3)
e = read_signal(BASE_DIR / "test_1" / "advance3.txt")
advance_test = test(r, e)
print("-" * 50)
print("4. Advance (x[n+3])")
print("result  :", advance_test.r.indices, advance_test.r.values)
print("expected:", advance_test.e.indices, advance_test.e.values)
print("STATUS  :", "MATCH" if same(advance_test.r, advance_test.e) else "DIFFERENT")

# 5. Delay
r = ops.delay(a, 3)
e = read_signal(BASE_DIR / "test_1" / "delay3.txt")
delay_test = test(r, e)
print("-" * 50)
print("5. Delay (x[n-3])")
print("result  :", delay_test.r.indices, delay_test.r.values)
print("expected:", delay_test.e.indices, delay_test.e.values)
print("STATUS  :", "MATCH" if same(delay_test.r, delay_test.e) else "DIFFERENT")

# 6. Folding
r = ops.fold(a)
e = read_signal(BASE_DIR / "test_1" / "folding.txt")
folding_test = test(r, e)
print("-" * 50)
print("6. Folding (x[-n])")
print("result  :", folding_test.r.indices, folding_test.r.values)
print("expected:", folding_test.e.indices, folding_test.e.values)
print("STATUS  :", "MATCH" if same(folding_test.r, folding_test.e) else "DIFFERENT")
print("-" * 50)
