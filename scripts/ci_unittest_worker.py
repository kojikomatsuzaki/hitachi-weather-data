#!/usr/bin/env python3
"""Run selected unittest suites in a subprocess; block direct Python sockets.

This is a guard against accidental network use, not an OS-level sandbox.
Reviewed targets and the runner's permission boundary are still required.
"""
import argparse
import json
import socket
import sys
import unittest
from pathlib import Path


def reject_network(*args, **kwargs):
    raise OSError("CI unit tests must not use external networking")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    # Mock-based tests can still substitute their own transport.
    socket.socket.connect = reject_network
    socket.socket.connect_ex = reject_network
    socket.create_connection = reject_network
    socket.getaddrinfo = reject_network
    sys.path.insert(0, str(args.target / "scripts"))
    suite = unittest.TestSuite()
    for file in args.files:
        loader = unittest.TestLoader()
        selected = loader.discover(str(args.target / "tests"), pattern=file)
        if selected.countTestCases() == 0:
            raise RuntimeError(f"No tests collected for {file}")
        suite.addTests(selected)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {
        "total": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "expected_failures": len(result.expectedFailures),
        "unexpected_successes": len(result.unexpectedSuccesses),
    }
    report["passed"] = report["total"] - sum(report[key] for key in (
        "failures", "errors", "skipped", "expected_failures", "unexpected_successes"
    ))
    args.result.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if report["total"] > 0 and report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
