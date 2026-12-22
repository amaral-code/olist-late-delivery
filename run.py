"""One command for the whole project: python run.py

Downloads the data, builds and tests the warehouse, runs the analysis, writes the dashboard and the Power BI files.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = [sys.executable, "-X", "utf8"]
STEPS = [
    ("download", [*PYTHON, "-m", "extract.kaggle"], ROOT),
    ("dbt build", [*PYTHON, "-m", "dbt.cli.main", "build", "--profiles-dir", ".", "--quiet"], ROOT / "warehouse"),
    ("analysis", [*PYTHON, "-m", "analysis.run"], ROOT),
    ("dashboard", [*PYTHON, "-m", "dashboard.build"], ROOT),
    ("Power BI", [*PYTHON, "-m", "powerbi.build"], ROOT),
]

if __name__ == "__main__":
    for name, command, folder in STEPS:
        print(f"== {name}", flush=True)
        subprocess.run(command, cwd=folder, check=True)
