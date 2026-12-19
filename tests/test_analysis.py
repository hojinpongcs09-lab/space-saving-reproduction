"""Regression tests for uint64 CSV identity, pairing and incomplete inputs."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from measurements import read_measurements, require_unique
from analyze_accuracy import paired
from analyze_benchmark import per_packet_check


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "data.csv"

    def test_seed_roundtrip(self):
        seeds = ["2026", "15111065706836454121", "15111065706836454122", str(2**64 - 1)]
        frames = []
        for seed in seeds:
            self.file.write_text(f"seed,count\n{seed},1\n")
            frames.append(read_measurements(self.file))
        data = pd.concat(frames)
        data.groupby("seed", sort=False).sum().to_csv(self.file)
        restored = read_measurements(self.file)
        self.assertEqual(restored.seed.tolist(), seeds)
        self.assertEqual(len(restored.merge(data, on="seed", validate="one_to_one")), len(seeds))

    def test_invalid_inputs(self):
        with self.assertRaises(FileNotFoundError):
            read_measurements(self.file)
        for line in ["", "1.51e19", "-4", "18446744073709551616"]:
            self.file.write_text(f"seed\n{line}\n")
            with self.assertRaises(ValueError):
                read_measurements(self.file)
        self.file.write_text("seed\n1\n1\n")
        with self.assertRaises(ValueError):
            require_unique(read_measurements(self.file), ["seed"])

    def test_unpaired(self):
        row = dict(scenario="static", experiment="sensitivity", workload_params="legacy",
                   events=128, alphabet=10, window=16, topk=2, alpha=1, total_counters=8,
                   query_interval=8, repeat=0, seed="2026", tie_recall=1, aligned_tie_recall=1,
                   nonaligned_tie_recall=1, topk_set_valid_rate=1, method_label="Periodic-Reset")
        for field in ["seed", "window", "query_interval", "workload_params", "total_counters", "repeat"]:
            other = dict(row, method_label="Naive B=2")
            other[field] = "2027" if isinstance(row[field], str) else 32
            with self.assertRaisesRegex(ValueError, "unpaired"):
                paired(pd.DataFrame([row, other]), lambda v: v.startswith("Naive"), lambda _: "Periodic-Reset", "test")

    def test_benchmark_seed(self):
        row = dict(scenario="static", alpha=1, repeat=0, total_counters=8, method="Block2",
                   round=1, packets=100, checksum="123", seed="15111065706836454121")
        data = pd.DataFrame([dict(row, timer_mode="batch"),
                             dict(row, timer_mode="per-packet", seed="15111065706836454122")])
        self.assertFalse(per_packet_check(data)["ok"])

    def test_empty_comparison(self):
        self.file.write_text("scenario,seed\n")
        result = subprocess.run([sys.executable, "scripts/compare_windowed_csv.py", self.file, self.file],
                                capture_output=True)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
