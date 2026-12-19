"""
Run the whole analysis on the real data, in order:

1. src.build_features           dataset files and the 30 m feature grid
2. src.spatial_autocorrelation  Global Moran's I and LISA
3. src.train_models             4 models, tuning, spatial block CV
4. src.explain                  SHAP
5. src.value_map                30 m value map and price index

Usage:
    python -m src.run_all            # full run (about 5 to 15 minutes)
    python -m src.run_all --quick    # fewer tuning trials, for a fast check
"""
from __future__ import annotations

import argparse
import sys
import time


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--skip-features", action="store_true", help="keep the existing data/processed files")
    args = ap.parse_args()

    from . import build_features, explain, spatial_autocorrelation, train_models, value_map
    steps = []
    if not args.skip_features:
        steps.append(("Feature pipeline", build_features.main, []))
    steps += [
        ("Moran's I and LISA", spatial_autocorrelation.main, []),
        ("Model training", train_models.main, ["--quick"] if args.quick else []),
        ("SHAP", explain.main, []),
        ("Value map", value_map.main, []),
    ]
    for title, fn, argv in steps:
        print(f"\n=== {title} ===", flush=True)
        t0 = time.time()
        sys.argv = [sys.argv[0]] + argv
        fn()
        print(f"--- {title} done in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
