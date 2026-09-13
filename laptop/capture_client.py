"""Shared ESP32-CAM still-image capture helpers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import time

import cv2
import numpy as np
import requests


class CaptureError(RuntimeError):
    """Raised when an ESP32-CAM response is not a usable JPEG image."""


@dataclass(frozen=True)
class CaptureResult:
    jpeg: bytes
    frame: np.ndarray
    latency_ms: float
    attempt: int

    @property
    def width(self) -> int:
        return int(self.frame.shape[1])

    @property
    def height(self) -> int:
        return int(self.frame.shape[0])


def normalize_base_url(value: str) -> str:
    """Return a normalized HTTP base URL without the capture path."""
    value = value.strip().rstrip("/")
    if not value:
        raise ValueError("Camera URL cannot be empty.")
    if not value.startswith(("http://", "https://")):
        value = f"http://{value}"
    if value.endswith("/capture"):
        value = value[: -len("/capture")]
    return value.rstrip("/")


def decode_jpeg(payload: bytes) -> np.ndarray:
    """Validate and decode JPEG bytes into an OpenCV image."""
    if len(payload) < 4 or not payload.startswith(b"\xff\xd8") or not payload.endswith(b"\xff\xd9"):
        raise CaptureError("Camera response is not a complete JPEG image.")

    encoded = np.frombuffer(payload, dtype=np.uint8)
    frame = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    if frame is None or frame.size == 0:
        raise CaptureError("OpenCV could not decode the camera response.")
    return frame


def capture_still(
    base_url: str,
    *,
    timeout: float = 10.0,
    retries: int = 2,
    retry_delay: float = 0.5,
    session: requests.Session | None = None,
) -> CaptureResult:
    """Request one valid still image, retrying short-lived failures."""
    if retries < 0:
        raise ValueError("retries cannot be negative")

    capture_url = f"{normalize_base_url(base_url)}/capture"
    http = session or requests.Session()
    last_error: Exception | None = None

    for attempt in range(1, retries + 2):
        started = time.perf_counter()
        try:
            response = http.get(capture_url, timeout=timeout)
            response.raise_for_status()
            frame = decode_jpeg(response.content)
            latency_ms = (time.perf_counter() - started) * 1000
            return CaptureResult(
                jpeg=response.content,
                frame=frame,
                latency_ms=latency_ms,
                attempt=attempt,
            )
        except (requests.RequestException, CaptureError) as exc:
            last_error = exc
            if attempt <= retries:
                time.sleep(retry_delay)

    raise CaptureError(f"Capture failed after {retries + 1} attempts: {last_error}") from last_error


def save_jpeg(result: CaptureResult, destination: Path) -> Path:
    """Save the original camera JPEG bytes and return the resolved path."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(result.jpeg)
    return destination.resolve()

