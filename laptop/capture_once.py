"""Capture and optionally display one ESP32-CAM JPEG."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import sys

import cv2

from capture_client import CaptureError, capture_still, save_jpeg


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture one JPEG from an ESP32-CAM.")
    parser.add_argument("--url", required=True, help="Camera base URL, for example http://192.168.1.105")
    parser.add_argument("--timeout", type=float, default=10.0, help="HTTP timeout in seconds (default: 10)")
    parser.add_argument("--retries", type=int, default=2, help="Retries after the first attempt (default: 2)")
    parser.add_argument("--show", action="store_true", help="Open an image preview window")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "data" / "captures",
        help="Directory for saved images",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    try:
        result = capture_still(args.url, timeout=args.timeout, retries=args.retries)
        output = save_jpeg(result, args.output_dir / f"capture_{timestamp}.jpg")
    except (CaptureError, ValueError) as exc:
        print(f"Capture failed: {exc}", file=sys.stderr)
        return 1

    print(f"Saved: {output}")
    print(
        f"Image: {result.width}x{result.height}, {len(result.jpeg)} bytes, "
        f"{result.latency_ms:.0f} ms, HTTP attempt {result.attempt}"
    )

    if args.show:
        cv2.imshow("EdgeCart ESP32-CAM capture - press any key to close", result.frame)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

