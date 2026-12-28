#!/usr/bin/env python3
"""Run a JSON experiment manifest and write machine-readable results."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from experiment_runner import load_manifest, run_manifest, write_results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    manifest = load_manifest(args.manifest)
    results = run_manifest(manifest)
    write_results(results, args.output)
    print(f"wrote {args.output} ({len(results['runs'])} runs)")


if __name__ == "__main__":
    main()
