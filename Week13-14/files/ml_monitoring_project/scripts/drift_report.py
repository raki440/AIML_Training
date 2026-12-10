
"""Compare logged prediction inputs with training data.

Numerical features: Kolmogorov-Smirnov test.
Categorical feature (plan): Chi-square test.
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import chi2_contingency, ks_2samp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.train import make_data  # noqa: E402

FEATURES = [
    "tenure_months",
    "monthly_charges",
    "logins_per_week",
    "support_tickets",
]
CATEGORICAL_FEATURES = ["plan"]


def read_features(path) -> pd.DataFrame:
    """Collect features from prediction log lines."""
    rows = []
    for line in Path(path).read_text().splitlines():
        start = line.find("{")
        if start < 0:
            continue
        try:
            entry = json.loads(line[start:])
        except json.JSONDecodeError:
            continue
        if entry.get("event") == "prediction":
            rows.append(entry["features"])
    return pd.DataFrame(rows)


def drift_table(
    live: pd.DataFrame,
    reference: pd.DataFrame,
    alpha: float = 0.01,
) -> pd.DataFrame:
    result = []

    # Numerical feature drift using KS test
    for column in FEATURES:
        _, p_value = ks_2samp(
            reference[column].dropna(),
            live[column].dropna(),
        )
        result.append({
            "feature": column,
            "test": "KS",
            "p_value": round(float(p_value), 4),
            "drift": p_value < alpha,
        })

    # Categorical feature drift using Chi-square test
    for column in CATEGORICAL_FEATURES:
        ref_values = reference[column].dropna().astype(str)
        live_values = live[column].dropna().astype(str)

        combined = pd.DataFrame({
            "source": (
                ["reference"] * len(ref_values)
                + ["live"] * len(live_values)
            ),
            "category": list(ref_values) + list(live_values),
        })

        counts = pd.crosstab(
            combined["source"],
            combined["category"],
        )

        if counts.shape[1] < 2 or counts.shape[0] < 2:
            p_value = 1.0
        else:
            _, p_value, _, _ = chi2_contingency(counts)

        result.append({
            "feature": column,
            "test": "Chi-square",
            "p_value": round(float(p_value), 4),
            "drift": p_value < alpha,
        })

    return pd.DataFrame(result)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True)
    parser.add_argument("--min-samples", type=int, default=50)
    parser.add_argument("--fail-on-drift", action="store_true")
    args = parser.parse_args(argv)

    live = read_features(args.log)

    if len(live) < args.min_samples:
        print(
            f"only {len(live)} predictions in the log "
            f"(need {args.min_samples}); skipping"
        )
        return 2

    reference = make_data(3000)
    table = drift_table(live, reference)

    print(f"{len(live)} predictions compared with training data\n")
    print(table.to_string(index=False))

    return (
        1
        if args.fail_on_drift and table["drift"].any()
        else 0
    )


if __name__ == "__main__":
    raise SystemExit(main())
