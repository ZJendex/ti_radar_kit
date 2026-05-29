from __future__ import annotations

import argparse
import time
from typing import Optional

import matplotlib.pyplot as plt
import numpy as np

from radar_params import get_radar_params
from radar_processing import FrameConfig, compute_heatmap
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
        description="Stream TI radar frames and display a realtime heatmap window."
    )
    parser.add_argument("--static-ip", default="192.168.33.30")
    parser.add_argument("--adc-ip", default="192.168.33.180")
    parser.add_argument("--data-port", type=int, default=4098)
    parser.add_argument("--config-port", type=int, default=4096)
    parser.add_argument("--buffer-size", type=int, default=1500)
    parser.add_argument("--dist-limit", type=float, default=2.0)
    parser.add_argument("--display-fps", type=float, default=30.0)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    radar_params = get_radar_params()
    cfg = FrameConfig.from_params()
    display_interval = 1.0 / max(args.display_fps, 1.0)

    adc: Optional[adcCapThread] = None
    im = None
    cbar = None
    frame_count = 0
    first_frame_time = time.time()
    last_display = 0.0

    try:
        adc = start_adc_capture(args)

        plt.ion()
        fig, ax = plt.subplots(num="TI Radar Heatmap")
        ax.set_xlabel("Azimuth bin")
        ax.set_ylabel("Range bin")

        while plt.fignum_exists(fig.number):
            raw_frame, frame_num, lost = adc.getFrame()
            if isinstance(raw_frame, str):
                if not adc.is_alive():
                    print("Radar capture stopped. Close the window to exit.")
                    plt.pause(0.1)
                    continue
                time.sleep(0.0005)
                continue

            now = time.time()
            if now - last_display < display_interval:
                continue
            last_display = now
            frame_count += 1

            heatmap = compute_heatmap(raw_frame, cfg, radar_params, args.dist_limit)
            vmin = float(np.percentile(heatmap, 5))
            vmax = float(np.percentile(heatmap, 99))
            if vmax <= vmin:
                vmax = vmin + 1.0

            if im is None:
                im = ax.imshow(
                    heatmap,
                    aspect="auto",
                    origin="lower",
                    cmap="viridis",
                    vmin=vmin,
                    vmax=vmax,
                )
                cbar = fig.colorbar(im, ax=ax)
                cbar.set_label("Power (dB)")
            else:
                im.set_data(heatmap)
                im.set_clim(vmin, vmax)

            fps = frame_count / max(1e-9, now - first_frame_time)
            status = "lost packet" if lost else "running"
            ax.set_title(f"Frame {int(frame_num)} | {fps:.1f} fps | {status}")
            fig.canvas.draw_idle()
            plt.pause(0.001)

    except KeyboardInterrupt:
        pass
    finally:
        stop_adc_capture(adc)
        plt.ioff()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
