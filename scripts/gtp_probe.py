#!/usr/bin/env python3
"""Tiny GTP smoke test for a KataGo executable.

Starts `katago gtp` as a subprocess, sends a few harmless read-only
GTP commands (protocol_version, name, version, list_commands), prints
whatever comes back, and then quits cleanly.

If the binary is missing or fails to start, this prints a clear error
instead of a traceback.

Standard library only.
"""

import argparse
import os
import subprocess
import sys

PROBE_COMMANDS = ["protocol_version", "name", "version", "list_commands"]


def read_reply(proc, timeout=10):
    """Read one GTP reply: lines until a blank line.

    GTP replies start with '=' (success) or '?' (failure) and end with
    an empty line. We read line by line via the process stdout.
    """
    lines = []
    # A simple approach: rely on the process being line-buffered and
    # read until the blank-line terminator. The caller enforces an
    # overall timeout by killing the process if it hangs on quit.
    while True:
        line = proc.stdout.readline()
        if line == "":
            break  # EOF
        line = line.rstrip("\n")
        if line == "":
            break  # end of this reply
        lines.append(line)
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Probe a katago executable over GTP."
    )
    parser.add_argument("--katago", required=True,
                        help="path to the katago executable")
    parser.add_argument("--config", default=None,
                        help="optional config file for gtp mode")
    parser.add_argument("--model", default=None,
                        help="optional model file for gtp mode")
    parser.add_argument("--timeout", type=int, default=30,
                        help="seconds to wait for the process to exit "
                             "after 'quit' (default: 30)")
    args = parser.parse_args(argv)

    if not os.path.isfile(args.katago):
        print(f"ERROR: katago binary not found: {args.katago}")
        print("Download a release build first — see the README for the")
        print("official link (github.com/lightvector/KataGo/releases).")
        return 1

    cmd = [args.katago, "gtp"]
    if args.config:
        cmd += ["-config", args.config]
    if args.model:
        cmd += ["-model", args.model]

    print("Launching:", " ".join(cmd))
    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
    except OSError as exc:
        print(f"ERROR: could not start katago: {exc}")
        return 1

    try:
        for command in PROBE_COMMANDS:
            print(f"\n>>> {command}")
            proc.stdin.write(command + "\n")
            proc.stdin.flush()
            for line in read_reply(proc):
                print(line)
        proc.stdin.write("quit\n")
        proc.stdin.flush()
        proc.stdin.close()
        try:
            proc.wait(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            print("\nWARNING: katago did not exit in time; killing it.")
            proc.kill()
            proc.wait()
            return 1
    except (BrokenPipeError, OSError) as exc:
        print(f"ERROR: communication with katago failed: {exc}")
        proc.kill()
        return 1

    print(f"\nkatago exited with code {proc.returncode}.")
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
