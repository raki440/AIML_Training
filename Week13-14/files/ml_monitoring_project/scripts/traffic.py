"""Send prediction requests to the API (some invalid, optionally with drifted inputs).

Run:  python scripts/traffic.py --url http://localhost:8080 --n 200
      python scripts/traffic.py --url http://localhost:8080 --n 200 --login-shift -3   # drift
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.train import make_data  # noqa: E402  (same distribution as training)


def customers(n: int, seed: int, login_shift: int) -> list[dict]:
    df = make_data(n, seed=seed).drop(columns="churn")
    df["monthly_charges"] = df["monthly_charges"].fillna(70.0)
    if login_shift:
        rng = np.random.default_rng(seed + 1)
        df["logins_per_week"] = rng.poisson(max(5 + login_shift, 0.1), len(df))
    return df.to_dict(orient="records")


def post(url: str, body: dict) -> int:
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except urllib.error.URLError as error:
        raise SystemExit(f"cannot reach {url}: {error.reason}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8080")
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--login-shift", type=int, default=0, help="shift mean logins/week (drift)")
    parser.add_argument("--bad-rate", type=float, default=0.05, help="share of invalid requests")
    parser.add_argument("--pause", type=float, default=0.02, help="seconds between requests")
    args = parser.parse_args(argv)

    rng = np.random.default_rng(args.seed)
    codes: dict[int, int] = {}
    for customer in customers(args.n, args.seed, args.login_shift):
        if rng.random() < args.bad_rate:
            customer = {**customer, "plan": "gold"}  # invalid on purpose: expect 422
        version = "v2" if rng.random() < 0.5 else "v1"
        code = post(f"{args.url}/{version}/predict", customer)
        codes[code] = codes.get(code, 0) + 1
        time.sleep(args.pause)
    print("status codes:", dict(sorted(codes.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
