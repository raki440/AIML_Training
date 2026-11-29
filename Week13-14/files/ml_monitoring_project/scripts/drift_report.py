"""Compare logged prediction inputs with the training distribution (KS test per feature).

Run:  docker compose logs api --no-log-prefix > api.log
      python scripts/drift_report.py --log api.log
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import ks_2samp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.train import make_data  # noqa: E402

FEATURES = ["tenure_months", "monthly_charges", "logins_per_week", "support_tickets"]


def read_features(path) -> pd.DataFrame:
    """Collect the features of every 'prediction' log line; other lines are ignored."""
    rows = []
    for line in Path(path).read_text().splitlines():
        start = line.find("{")  # tolerate a 'container |' prefix
        if start < 0:
            continue
        try:
            entry = json.loads(line[start:])
        except json.JSONDecodeError:
            continue
        if entry.get("event") == "prediction":
            rows.append(entry["features"])
    return pd.DataFrame(rows)


def drift_table(live: pd.DataFrame, reference: pd.DataFrame, alpha: float = 0.01) -> pd.DataFrame:
    result = []
    for column in FEATURES:
        _, p_value = ks_2samp(reference[column].dropna(), live[column].dropna())
        result.append(
            {"feature": column, "p_value": round(float(p_value), 4), "drift": p_value < alpha}
        )
    return pd.DataFrame(result)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True)
    parser.add_argument("--min-samples", type=int, default=50)
    parser.add_argument("--fail-on-drift", action="store_true")
    args = parser.parse_args(argv)

    live = read_features(args.log)
    if len(live) < args.min_samples:
        print(f"only {len(live)} predictions in the log (need {args.min_samples}); skipping")
        return 2
    table = drift_table(live, make_data(3000))
    print(f"{len(live)} predictions compared with the training data\n")
    print(table.to_string(index=False))
    return 1 if args.fail_on_drift and table["drift"].any() else 0


if __name__ == "__main__":
    raise SystemExit(main())
