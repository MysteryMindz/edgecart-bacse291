"""Run a repeatable ESP32-CAM still-image reliability test."""

from __future__ import annotations

import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
import statistics
import sys
import time

import requests

from capture_client import CaptureError, capture_still, normalize_base_url, save_jpeg


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Measure ESP32-CAM JPEG capture reliability.")
    parser.add_argument("--url", required=True, help="Camera base URL, for example http://192.168.1.105")
    parser.add_argument("--count", type=int, default=20, help="Number of captures (default: 20)")
    parser.add_argument("--interval", type=float, default=1.0, help="Seconds between captures (default: 1)")
    parser.add_argument("--timeout", type=float, default=10.0, help="HTTP timeout in seconds (default: 10)")
    parser.add_argument("--retries", type=int, default=2, help="Retries per capture (default: 2)")
    parser.add_argument(
        "--min-success-rate",
        type=float,
        default=1.0,
        help="Required success fraction from 0 to 1 (default: 1.0)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "data" / "reliability",
        help="Parent directory for test runs",
    )
    return parser.parse_args()


def percentile_95(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(0.95 * len(ordered) + 0.999999) - 1))
    return ordered[index]


def main() -> int:
    args = parse_args()
    if args.count <= 0:
        print("--count must be greater than zero", file=sys.stderr)
        return 2
    if args.interval < 0 or not 0 <= args.min_success_rate <= 1:
        print("--interval must be non-negative and --min-success-rate must be between 0 and 1", file=sys.stderr)
        return 2

    try:
        base_url = normalize_base_url(args.url)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = args.output_dir / run_id
    image_dir = run_dir / "images"
    run_dir.mkdir(parents=True, exist_ok=False)

    rows: list[dict[str, object]] = []
    latencies: list[float] = []
    http = requests.Session()

    print(f"Testing {base_url}/capture")
    print(f"Saving results to {run_dir.resolve()}")

    for index in range(1, args.count + 1):
        captured_at = datetime.now().astimezone().isoformat(timespec="milliseconds")
        try:
            result = capture_still(
                base_url,
                timeout=args.timeout,
                retries=args.retries,
                session=http,
            )
            filename = f"capture_{index:03d}.jpg"
            saved = save_jpeg(result, image_dir / filename)
            latencies.append(result.latency_ms)
            rows.append(
                {
                    "index": index,
                    "captured_at": captured_at,
                    "success": True,
                    "latency_ms": round(result.latency_ms, 2),
                    "http_attempts": result.attempt,
                    "width": result.width,
                    "height": result.height,
                    "bytes": len(result.jpeg),
                    "file": str(saved),
                    "error": "",
                }
            )
            print(
                f"[{index:02d}/{args.count}] OK  {result.width}x{result.height}  "
                f"{result.latency_ms:.0f} ms  attempt {result.attempt}"
            )
        except (CaptureError, ValueError) as exc:
            rows.append(
                {
                    "index": index,
                    "captured_at": captured_at,
                    "success": False,
                    "latency_ms": "",
                    "http_attempts": args.retries + 1,
                    "width": "",
                    "height": "",
                    "bytes": "",
                    "file": "",
                    "error": str(exc),
                }
            )
            print(f"[{index:02d}/{args.count}] FAIL {exc}")

        if index < args.count and args.interval:
            time.sleep(args.interval)

    csv_path = run_dir / "captures.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    successes = sum(bool(row["success"]) for row in rows)
    success_rate = successes / args.count
    summary = {
        "camera_url": base_url,
        "started_run_id": run_id,
        "requested_captures": args.count,
        "successful_captures": successes,
        "failed_captures": args.count - successes,
        "success_rate": round(success_rate, 4),
        "required_success_rate": args.min_success_rate,
        "average_latency_ms": round(statistics.fmean(latencies), 2) if latencies else None,
        "p95_latency_ms": round(percentile_95(latencies), 2) if latencies else None,
        "pass": success_rate >= args.min_success_rate,
    }
    summary_path = run_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    status = "PASS" if summary["pass"] else "FAIL"
    print(f"\n{status}: {successes}/{args.count} captures ({success_rate:.0%})")
    if latencies:
        print(f"Average latency: {summary['average_latency_ms']} ms; p95: {summary['p95_latency_ms']} ms")
    print(f"Report: {summary_path.resolve()}")

    return 0 if summary["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

