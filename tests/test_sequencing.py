"""Unit tests for the bpy-free ordering core. Run: python3 -m pytest tests/
(or python3 tests/test_sequencing.py)."""
import os
import sys

import importlib.util

_path = os.path.join(os.path.dirname(__file__), "..", "addon",
                     "assembly_order_check", "order_core.py")
_spec = importlib.util.spec_from_file_location("order_core", _path)
order_core = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(order_core)

OrderError = order_core.OrderError
auto_order = order_core.auto_order
topological_sort = order_core.topological_sort
validate_order = order_core.validate_order


def test_validate_order_rejects_duplicates():
    try:
        validate_order([{"name": "a", "order": 0}, {"name": "b", "order": 0}])
    except OrderError:
        return
    raise AssertionError("expected OrderError")


def test_auto_order_base_first():
    parts = [{"name": "top", "min_z": 1.0}, {"name": "base", "min_z": 0.0},
             {"name": "mid", "min_z": 0.5}]
    assert auto_order(parts) == ["base", "mid", "top"]


def test_topological_sort_respects_deps():
    order = topological_sort(["lid", "base", "screwplate"],
                             {"lid": ["screwplate"], "screwplate": ["base"]})
    assert order == ["base", "screwplate", "lid"]


def test_topological_sort_detects_cycle():
    try:
        topological_sort(["a", "b"], {"a": ["b"], "b": ["a"]})
    except OrderError:
        return
    raise AssertionError("expected OrderError")


def test_topological_sort_unknown_dep():
    try:
        topological_sort(["a"], {"a": ["ghost"]})
    except OrderError:
        return
    raise AssertionError("expected OrderError")


if __name__ == "__main__":
    for name, fn in sorted(list(globals().items())):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("all tests passed")
