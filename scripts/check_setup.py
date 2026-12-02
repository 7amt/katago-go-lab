#!/usr/bin/env python3
"""Check that a local KataGo setup looks ready to launch.

Verifies three things, nothing more:
  1. the katago executable exists (and is a file, not a directory)
  2. the neural-net model file exists and has a plausible extension
  3. the config file exists

Then prints the GTP command line you would use to start KataGo.

Standard library only. This script is part of katago-go-lab, an
unofficial starter lab; KataGo itself lives at
https://github.com/lightvector/KataGo
"""

import argparse
import os
import sys

# Extensions KataGo model files normally ship with.
MODEL_EXTENSIONS = (".bin.gz", ".txt.gz", ".bin", ".txt")


def check_katago(path):
    if not path:
        return False, "no --katago path given"
    if not os.path.isfile(path):
        return False, f"not found: {path}"
    if not os.access(path, os.X_OK):
        # Not fatal on every platform (e.g. Windows .exe handling),
        # but worth flagging on POSIX systems.
        return True, f"found (note: not marked executable): {path}"
    return True, f"found: {path}"


def check_model(path):
    if not path:
        return False, "no --model path given"
    if not os.path.isfile(path):
        return False, f"not found: {path}"
    if not path.endswith(MODEL_EXTENSIONS):
        return False, (
            f"unexpected extension (want .bin.gz / .txt.gz): {path}"
        )
    size_mb = os.path.getsize(path) / (1024 * 1024)
    return True, f"found: {path} ({size_mb:.1f} MB)"


def check_config(path):
    if not path:
        return False, "no --config path given"
    if not os.path.isfile(path):
        return False, f"not found: {path}"
    return True, f"found: {path}"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check a KataGo binary / model / config trio."
    )
    parser.add_argument("--katago", required=True,
                        help="path to the katago executable")
    parser.add_argument("--model", required=True,
                        help="path to the model file (.bin.gz / .txt.gz)")
    parser.add_argument("--config", required=True,
                        help="path to the config file (.cfg)")
    args = parser.parse_args(argv)

    checks = [
        ("katago binary", check_katago(args.katago)),
        ("model file   ", check_model(args.model)),
        ("config file  ", check_config(args.config)),
    ]

    print("KataGo setup checklist")
    print("=" * 46)
    all_ok = True
    for label, (ok, detail) in checks:
        mark = "OK  " if ok else "FAIL"
        print(f"[{mark}] {label}: {detail}")
        all_ok = all_ok and ok
    print("=" * 46)

    if not all_ok:
        print("Some checks FAILED. Fix the paths above and re-run.")
        print("Tip: download a release and a net from the official links")
        print("in this repo's README (KataGo releases / katagotraining.org).")
        return 1

    print("All checks passed. Launch GTP mode with:")
    print()
    print(f"  {args.katago} gtp -config {args.config} -model {args.model}")
    print()
    print("Then connect that command in your GUI (Sabaki / KaTrain /")
    print("LizzieYzy), or type GTP commands such as 'name' and 'version'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
