"""Repeatable offline geometry and CSV throughput checks with Windows counters."""

import ctypes
import json
import platform
import random
import sys
import tempfile
from ctypes import wintypes
from pathlib import Path
from time import perf_counter, process_time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_acceptance_pilot import irregular
from spatial_rules import Scope, Ward
from storage import read_csv, write_csv


class Memory(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in ("peak", "working", "quota_peak_paged", "quota_paged",
                                           "quota_peak_nonpaged", "quota_nonpaged", "pagefile", "peak_pagefile")]


class IO(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in ("read_ops", "write_ops", "other_ops", "read_bytes",
                                                       "write_bytes", "other_bytes")]


def counters():
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    process = wintypes.HANDLE(kernel.GetCurrentProcess())
    memory, ios = Memory(), IO()
    memory.size = ctypes.sizeof(memory)
    if (not ctypes.windll.psapi.GetProcessMemoryInfo(process, ctypes.byref(memory), memory.size)
            or not kernel.GetProcessIoCounters(process, ctypes.byref(ios))):
        raise OSError("Windows resource counters are unavailable.")
    return memory.peak, ios


def main():
    seed, center = 71516, (86.93, 25.25)
    poly = irregular(center, 4032)
    samples = []
    for count in (1000, 10000, 25000):
        rng = random.Random(seed)
        scope = Scope("01", Ward("01", "fixture", poly))
        before = counters()[1]
        wall, cpu = perf_counter(), process_time()
        rows = []
        for key in range(count):
            x, y = (center[0]+rng.uniform(-0.017, 0.017), center[1]+rng.uniform(-0.017, 0.017))
            rows.append({"id": str(key), "topology": scope.point(x, y)["topology"]})
        with tempfile.TemporaryDirectory(prefix="g-qa-") as temp:
            output = Path(temp) / "result.csv"
            write_csv(output, ("id", "topology"), rows)
            assert rows == read_csv(output, ("id", "topology"))
            storage = output.stat().st_size
        wall, cpu = perf_counter() - wall, process_time() - cpu
        peak, after = counters()
        samples.append({"points": count, "scope_vertices": 4032, "wall_s": round(wall, 4), "cpu_s": round(cpu, 4),
                        "points_per_s": round(count/wall), "process_peak_working_set_bytes": peak,
                        "process_read_bytes": after.read_bytes-before.read_bytes,
                        "process_write_bytes": after.write_bytes-before.write_bytes, "csv_bytes": storage})
    print(json.dumps({"synthetic": True, "python": platform.python_version(), "machine": platform.machine(),
                      "network_requests": 0, "spend": 0, "seed": seed, "measurements": samples}, sort_keys=True))


if __name__ == "__main__":
    main()
