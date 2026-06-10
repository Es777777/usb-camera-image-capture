#!/usr/bin/env python3
"""Capture a USB camera video stream and save frames as image files.

This script is intentionally standalone so it can run on Windows and Ubuntu:

    python capture_usb_camera.py
    python capture_usb_camera.py --camera 0 --width 1280 --height 720 --fps 30
    python capture_usb_camera.py --camera /dev/video0 --output frames --preview
"""

from __future__ import annotations

import argparse
import platform
import signal
import sys
import time
from pathlib import Path

import cv2


STOP_REQUESTED = False


def _handle_stop(_signum, _frame) -> None:
    global STOP_REQUESTED
    STOP_REQUESTED = True


def parse_camera(value: str) -> int | str:
    try:
        return int(value)
    except ValueError:
        return value


def backend_candidates(preferred: str | None) -> list[tuple[str, int]]:
    backends = {
        "any": cv2.CAP_ANY,
        "dshow": getattr(cv2, "CAP_DSHOW", cv2.CAP_ANY),
        "msmf": getattr(cv2, "CAP_MSMF", cv2.CAP_ANY),
        "v4l2": getattr(cv2, "CAP_V4L2", cv2.CAP_ANY),
    }
    if preferred:
        key = preferred.lower()
        if key not in backends:
            raise ValueError(f"Unknown backend: {preferred}")
        return [(key, backends[key])]

    system = platform.system().lower()
    if system == "linux":
        return [("v4l2", backends["v4l2"]), ("any", backends["any"])]
    if system == "windows":
        return [("dshow", backends["dshow"]), ("any", backends["any"]), ("msmf", backends["msmf"])]
    return [("any", backends["any"])]


def open_camera(camera: int | str, preferred_backend: str | None):
    last_error = None
    for name, backend in backend_candidates(preferred_backend):
        cap = cv2.VideoCapture(camera, backend)
        if cap.isOpened():
            print(f"Opened camera {camera!r} with backend {name}")
            return cap, name
        cap.release()
        last_error = name
    raise RuntimeError(f"Unable to open camera {camera!r}; last backend tried: {last_error}")


def configure_camera(cap, width: int | None, height: int | None, fps: float | None, fourcc: str | None) -> None:
    if fourcc:
        if len(fourcc) != 4:
            raise ValueError("--fourcc must be exactly 4 characters, for example MJPG or YUYV")
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*fourcc))
    if width:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(width))
    if height:
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(height))
    if fps:
        cap.set(cv2.CAP_PROP_FPS, float(fps))


def actual_camera_info(cap) -> str:
    width = int(round(cap.get(cv2.CAP_PROP_FRAME_WIDTH)))
    height = int(round(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    fps = cap.get(cv2.CAP_PROP_FPS)
    return f"{width}x{height} @ {fps:.2f} fps"


def actual_camera_mode(cap) -> tuple[int, int, float]:
    width = int(round(cap.get(cv2.CAP_PROP_FRAME_WIDTH)))
    height = int(round(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    return width, height, fps


def validate_requested_mode(cap, width: int | None, height: int | None, fps: float | None) -> None:
    actual_width, actual_height, actual_fps = actual_camera_mode(cap)
    problems = []
    if width and actual_width != width:
        problems.append(f"width requested {width}, actual {actual_width}")
    if height and actual_height != height:
        problems.append(f"height requested {height}, actual {actual_height}")
    if fps and actual_fps > 0.0 and abs(actual_fps - fps) > 1.0:
        problems.append(f"fps requested {fps:g}, actual {actual_fps:.2f}")
    if problems:
        raise RuntimeError("Camera did not accept requested mode: " + "; ".join(problems))


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Save a USB camera stream directly as image frames.",
    )
    parser.add_argument("--camera", default="0", help="Camera index or device path, e.g. 0 or /dev/video0.")
    parser.add_argument("--backend", choices=["any", "dshow", "msmf", "v4l2"], help="Optional OpenCV backend.")
    parser.add_argument("--output", default="frames", help="Output folder for saved images.")
    parser.add_argument("--prefix", default="frame", help="Output filename prefix.")
    parser.add_argument("--ext", default="jpg", choices=["jpg", "png", "bmp"], help="Image format.")
    parser.add_argument("--jpg-quality", type=int, default=95, help="JPEG quality, 1-100.")
    parser.add_argument("--png-compression", type=int, default=3, help="PNG compression, 0-9.")
    parser.add_argument("--width", type=int, help="Requested frame width.")
    parser.add_argument("--height", type=int, help="Requested frame height.")
    parser.add_argument("--fps", type=float, help="Requested camera FPS.")
    parser.add_argument("--fourcc", help="Requested camera pixel format, e.g. MJPG or YUYV.")
    parser.add_argument("--strict-mode", action="store_true", help="Exit if the camera does not accept requested width/height/fps.")
    parser.add_argument("--interval", type=float, default=0.0, help="Seconds between saved frames. 0 saves every frame.")
    parser.add_argument("--max-frames", type=int, default=0, help="Stop after this many saved frames. 0 means unlimited.")
    parser.add_argument("--warmup", type=int, default=5, help="Frames to discard before saving.")
    parser.add_argument("--preview", action="store_true", help="Show a preview window. Press q to stop.")
    return parser


def image_write_params(ext: str, jpg_quality: int, png_compression: int) -> list[int]:
    if ext == "jpg":
        return [cv2.IMWRITE_JPEG_QUALITY, max(1, min(100, jpg_quality))]
    if ext == "png":
        return [cv2.IMWRITE_PNG_COMPRESSION, max(0, min(9, png_compression))]
    return []


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    signal.signal(signal.SIGINT, _handle_stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_stop)

    camera = parse_camera(args.camera)
    cap, backend_name = open_camera(camera, args.backend)
    try:
        configure_camera(cap, args.width, args.height, args.fps, args.fourcc)
        print(f"Actual camera mode: {actual_camera_info(cap)}")
        if args.strict_mode:
            validate_requested_mode(cap, args.width, args.height, args.fps)
        print(f"Saving images to: {output_dir.resolve()}")
        print("Press Ctrl+C to stop." + (" Press q in preview to stop." if args.preview else ""))

        for _ in range(max(0, args.warmup)):
            cap.read()

        saved = 0
        read_count = 0
        last_saved_at = 0.0
        params = image_write_params(args.ext, args.jpg_quality, args.png_compression)

        while not STOP_REQUESTED:
            ok, frame = cap.read()
            if not ok or frame is None:
                print("Failed to read frame from camera.", file=sys.stderr)
                return 2

            read_count += 1
            now = time.monotonic()
            should_save = args.interval <= 0.0 or (now - last_saved_at) >= args.interval
            if should_save:
                saved += 1
                last_saved_at = now
                path = output_dir / f"{args.prefix}_{saved:06d}.{args.ext}"
                if not cv2.imwrite(str(path), frame, params):
                    print(f"Failed to write image: {path}", file=sys.stderr)
                    return 3

                if saved == 1 or saved % 50 == 0:
                    print(f"Saved {saved} images; latest: {path.name}")

                if args.max_frames and saved >= args.max_frames:
                    break

            if args.preview:
                cv2.imshow(f"USB Camera Capture ({backend_name})", frame)
                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), ord("Q"), 27):
                    break

        print(f"Done. Read {read_count} frames, saved {saved} images.")
        return 0
    finally:
        cap.release()
        if args.preview:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    raise SystemExit(main())
