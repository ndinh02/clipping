#!/usr/bin/env python3
"""Offline repository harness for lane wiring and the core clip decision tests.

Run from the repository root:

  .venv/bin/python tools/workflow_harness.py --check   # topology/routing checks only
  .venv/bin/python tools/workflow_harness.py --tests   # offline unit scripts only
  .venv/bin/python tools/workflow_harness.py --all     # both (recommended before enabling a lane)

It intentionally makes no network calls, opens no browser, and does not require
publisher credentials.  Extended media tests remain individual commands because
they need a local video fixture and ffmpeg/model support.
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIPELINE = os.path.join(ROOT, "pipeline")
PYTHON = sys.executable
OFFLINE_TESTS = [
    "pipeline/test_clip_decisions.py",
    "pipeline/test_missionscan.py",
    "pipeline/test_casual_shorts.py",
    "pipeline/test_igline.py",
    "pipeline/test_rights.py",
    "pipeline/test_cutscene_reactions.py",
    "pipeline/test_formats.py",
]


def fail(errors, message):
    errors.append(message)
    print(f"FAIL {message}")


def check_topology():
    """Validate the contracts that make a lane visible to the shared engine."""
    sys.path.insert(0, PIPELINE)
    import lanes
    import publish
    import publish_ig

    errors, manifests = [], lanes.all_lanes()
    if not manifests:
        fail(errors, "no lane manifests found")
        return errors

    services = {}
    for name, manifest in manifests.items():
        for service, spec in manifest.get("services", {}).items():
            script = spec.get("script", "")
            if not script or not os.path.isfile(os.path.join(ROOT, script)):
                fail(errors, f"{name}/{service}: missing service script {script!r}")
            owner = services.setdefault(service, name)
            if owner != name:
                fail(errors, f"service {service!r} belongs to both {owner!r} and {name!r}")
        for log in manifest.get("clip_logs", []):
            absolute = os.path.join(ROOT, log)
            if absolute not in publish.LOGS:
                fail(errors, f"{name}: clip log is not visible to publish.py: {log}")

    defaults = lanes.default_lanes()
    if not defaults:
        fail(errors, "no default lane is enabled")
    else:
        print("PASS default lanes: " + ", ".join(defaults))

    # This is the shared platform-routing contract.  The regression test exercises
    # overflow(); this direct check makes the marker semantics explicit in --check.
    marker_probe = os.path.join(ROOT, ".harness-route-probe.mp4")
    marker = os.path.splitext(marker_probe)[0] + ".tiktok_only"
    try:
        with open(marker, "w", encoding="utf-8") as fh:
            fh.write("{}\n")
        if not publish.tiktok_only({"file": marker_probe}):
            fail(errors, "TikTok-only marker is not excluded from YouTube")
        if not publish_ig.tiktok_only(marker_probe):
            fail(errors, "TikTok-only marker is not excluded from Instagram")
        else:
            print("PASS TikTok-only marker excludes YouTube and Instagram")
        if not publish.awaiting_lane_routing({"file": os.path.join(ROOT, "output", "casual", "pending.mp4")}):
            fail(errors, "unrouted casual clip is visible to YouTube")
        else:
            print("PASS unrouted casual clip is held before review/publish")
    finally:
        try:
            os.remove(marker)
        except OSError:
            pass
    return errors


def run_offline_tests():
    errors = []
    for relative in OFFLINE_TESTS:
        print(f"\n== {relative}")
        result = subprocess.run([PYTHON, relative], cwd=ROOT)
        if result.returncode:
            errors.append(f"{relative} exited {result.returncode}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="lane manifests and publisher routing only")
    group.add_argument("--tests", action="store_true", help="offline unit scripts only")
    group.add_argument("--all", action="store_true", help="topology checks plus offline unit scripts (default)")
    args = parser.parse_args()

    errors = []
    if args.all or (not args.check and not args.tests):
        errors += check_topology()
        errors += run_offline_tests()
    elif args.check:
        errors += check_topology()
    else:
        errors += run_offline_tests()
    if errors:
        print("\nHARNESS FAILED")
        for error in errors:
            print("- " + error)
        raise SystemExit(1)
    print("\nHARNESS PASS")


if __name__ == "__main__":
    main()
