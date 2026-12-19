"""Recreate the tables and supplementary figures without a trace or a new run."""
import subprocess
import sys

from official import verified_run


def analyze(name, directory, *args):
    subprocess.run([sys.executable, f"scripts/{name}.py", "--out", f"outputs/analysis/{directory}",
                    *args], check=True)


with verified_run() as root:
    analyze("analyze_accuracy", "accuracy", "--run-dir", root)
    analyze("analyze_benchmark", "benchmark", "--run-dir", root, "--accuracy-summary",
            "outputs/analysis/accuracy/summary_by_config.csv")
    analyze("supplementary_analysis", "supplementary", "--run-dir", root, "--diagnostic",
            root / "diagnostics/merge_error_diagnostic.csv")
    analyze("shift_interval_analysis", "shift_interval", "--run-dir", root, "--official", root)
    analyze("block_boundary_analysis", "block_boundary", "--run-dir", root)
    analyze("query_phase_analysis", "phase", "--phase-dir", root / "phase", "--reference",
            root / "sensitivity/queries_M*.csv.gz", root / "challenging/queries_M*.csv.gz")
    analyze("analyze_trace", "trace", "--runs", root / "trace/runs", "--stats",
            root / "trace/segments.csv", "--logs", root / "trace/job_logs")
