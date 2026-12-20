"""Run tests without pytest: python3 run_tests.py"""
import tests.test_fogshield as t

fns = [getattr(t, n) for n in dir(t) if n.startswith("test_")]
for fn in fns:
    fn()
    print("PASS", fn.__name__)
print(f"{len(fns)}/{len(fns)} tests pass")
