from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from radar_params import get_frame_config


@dataclass
class FrameConfig:
    numTxAntennas: int
    numRxAntennas: int
    numLoopsPerFrame: int
    numADCSamples: int
    numAngleBins: int

    @classmethod
    def from_params(cls) -> "FrameConfig":
        fc = get_frame_config()
        return cls(
            numTxAntennas=fc["numTxAntennas"],
            numRxAntennas=fc["numRxAntennas"],
            numLoopsPerFrame=fc["numLoopsPerFrame"],
            numADCSamples=fc["numADCSamples"],
            numAngleBins=fc["numAngleBins"],
        )


def bin_to_iq(bin_frame: np.ndarray) -> np.ndarray:
    """Pack interleaved int16 ADC samples into complex I+jQ samples."""
    iq = np.zeros(len(bin_frame) // 2, dtype=np.complex128)
    iq[0::2] = bin_frame[0::4] + 1j * bin_frame[2::4]
    iq[1::2] = bin_frame[1::4] + 1j * bin_frame[3::4]
    return iq


def reshape_frame(frame: np.ndarray, cfg: FrameConfig) -> np.ndarray:
    """Convert frame layout from (loops, tx, rx, samples) to (tx, rx, loops, samples)."""
    return np.reshape(
        frame,
        (cfg.numLoopsPerFrame, cfg.numTxAntennas, cfg.numRxAntennas, -1),
    ).transpose(1, 2, 0, 3)


def range_azimuth_fft(raw_data: np.ndarray, range_fft: int, azim_fft: int) -> np.ndarray:
    img = np.fft.fft(raw_data, n=range_fft, axis=0)
    img = np.fft.fft(img, n=azim_fft, axis=1)
    return np.fft.fftshift(img, axes=1)


def log_slice(img: np.ndarray, range_res: float, dist_limit: float) -> np.ndarray:
    range_limit = int(np.ceil(dist_limit / range_res))
    return 10.0 * np.log10(np.abs(img[:range_limit, :]) + 1e-12)


def compute_heatmap(
    raw_frame: np.ndarray,
    cfg: FrameConfig,
    radar_params: dict,
    dist_limit: float,
) -> np.ndarray:
    """Return a range/azimuth heatmap in dB for one raw ADC frame."""
    iq = bin_to_iq(raw_frame)
    reshaped = reshape_frame(iq, cfg)
    sub = (
        reshaped[0:2, :, 0, :]
        .transpose(2, 0, 1)
        .reshape(cfg.numADCSamples, -1)
    )
    img = range_azimuth_fft(
        sub,
        radar_params["RANGE_FFT"],
        radar_params["AZIM_FFT"],
    )
    return log_slice(img, radar_params["rangeResolution"], dist_limit)
