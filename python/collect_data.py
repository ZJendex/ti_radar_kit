from __future__ import annotations

import argparse
import csv
from datetime import datetime
from pathlib import Path
import time
from typing import Optional

from streaming import adcCapThread


def start_adc_capture(args: argparse.Namespace) -> adcCapThread:
    adc = adcCapThread(
        1,
        "radarCapture",
        static_ip=args.static_ip,
        adc_ip=args.adc_ip,
        data_port=args.data_port,
        config_port=args.config_port,
        bufferSize=args.buffer_size,
    )
    adc.daemon = True
    adc.start()
    return adc


def stop_adc_capture(adc: Optional[adcCapThread]) -> None:
    if adc is None:
        return
    adc.whileSign = False
    for sock_name in ("data_socket", "config_socket"):
        try:
            getattr(adc, sock_name).close()
        except Exception:
            pass
    if adc.is_alive():
        adc.join(timeout=0.5)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect raw TI radar IQ frames without visualization."
    )
    parser.add_argument("--static-ip", default="192.168.33.30")
    parser.add_argument("--adc-ip", default="192.168.33.180")
    parser.add_argument("--data-port", type=int, default=4098)
    parser.add_argument("--config-port", type=int, default=4096)
    parser.add_argument("--buffer-size", type=int, default=1500)
    parser.add_argument("--out-dir", default="recordings")
    parser.add_argument("--session", default=None)
    parser.add_argument("--duration", type=float, default=None, help="Seconds to record")
    parser.add_argument("--max-frames", type=int, default=None)
    return parser.parse_args()


def session_dir(args: argparse.Namespace) -> Path:
    name = args.session or datetime.now().strftime("session_%Y%m%d_%H%M%S")
    return Path(args.out_dir) / name


def main() -> int:
    args = parse_args()
    out_dir = session_dir(args)
    out_dir.mkdir(parents=True, exist_ok=True)

    radar_bin = out_dir / "radar.bin"
    timestamps_csv = out_dir / "radar_timestamps.csv"
    print(f"Recording to {out_dir.resolve()}")
    print("Press Ctrl+C to stop.")

    adc: Optional[adcCapThread] = None
    frames_written = 0
    start_time = time.time()

    try:
        adc = start_adc_capture(args)
        with radar_bin.open("wb") as raw_file, timestamps_csv.open(
            "w", newline=""
        ) as ts_file:
            writer = csv.writer(ts_file)
            writer.writerow(["frame_num", "timestamp_unix"])

            while True:
                if args.duration is not None and time.time() - start_time >= args.duration:
                    break
                if args.max_frames is not None and frames_written >= args.max_frames:
                    break

                raw_frame, frame_num, lost = adc.getFrame()
                if isinstance(raw_frame, str):
                    if not adc.is_alive():
                        print("Radar capture stopped.")
                        break
                    time.sleep(0.0005)
                    continue

                now = time.time()
                raw_file.write(raw_frame.tobytes())
                writer.writerow([int(frame_num), f"{now:.6f}"])
                frames_written += 1
                if lost:
                    print(f"Warning: packet loss reported near frame {int(frame_num)}")

    except KeyboardInterrupt:
        print("Stopping recording.")
    finally:
        stop_adc_capture(adc)

    print(f"Frames written: {frames_written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
