import numpy as np


# Antenna configuration. TX order is tx0, tx2, tx1 facing the board.
NUM_TX = 3
NUM_RX = 4

# Frequency and timing parameters.
START_FREQ = 77  # GHz
ADC_START_TIME = 6  # us
FREQ_SLOPE = 63.343  # MHz/us
ADC_SAMPLES = 512
SAMPLE_RATE = 9121  # kSPS
RAMP_END_TIME = 63.14  # us

# Frame configuration.
LOOPS_PER_FRAME = 1
FRAME_RATE = 1000  # Hz
NUM_ANGLE_BINS = 16

C = 3e8  # speed of light, m/s


def get_radar_params(print_summary=True):
    """Return consolidated radar parameters for processing."""
    radarParams = {}

    radarParams["startFreqConst"] = START_FREQ * 1e9
    radarParams["chirpSlope"] = FREQ_SLOPE * 1e12
    radarParams["chirpRampEndTime"] = RAMP_END_TIME * 1e-6
    radarParams["adcStartTimeConst"] = ADC_START_TIME * 1e-6
    radarParams["numADCSample"] = ADC_SAMPLES
    radarParams["adcSampleRate"] = SAMPLE_RATE * 1e3
    radarParams["AZIM_FFT"] = NUM_ANGLE_BINS
    radarParams["fs"] = FRAME_RATE
    radarParams["c"] = C

    radarParams["numTx"] = NUM_TX
    radarParams["numRx"] = NUM_RX
    radarParams["loopsPerFrame"] = LOOPS_PER_FRAME

    radarParams["chirpRampTime"] = (
        radarParams["numADCSample"] / radarParams["adcSampleRate"]
    )
    radarParams["Fc"] = radarParams["startFreqConst"] + (
        radarParams["adcStartTimeConst"] + radarParams["chirpRampTime"] / 2
    ) * radarParams["chirpSlope"]
    radarParams["B"] = radarParams["chirpSlope"] * radarParams["chirpRampTime"]
    radarParams["rangeResolution"] = radarParams["c"] / (2 * radarParams["B"])
    radarParams["RANGE_FFT"] = radarParams["numADCSample"]
    radarParams["MAX_RANGE"] = (
        radarParams["RANGE_FFT"] * radarParams["rangeResolution"]
    )
    radarParams["lambda"] = radarParams["c"] / radarParams["Fc"]

    sine_theta = -2 * np.linspace(-0.5, 0.5, radarParams["AZIM_FFT"])
    cos_theta = np.sqrt(1 - sine_theta**2)
    range_axis = np.linspace(0, radarParams["MAX_RANGE"], radarParams["RANGE_FFT"])

    range_mat, sine_theta_mat = np.meshgrid(range_axis, sine_theta, indexing="ij")
    _, cos_theta_mat = np.meshgrid(range_axis, cos_theta, indexing="ij")
    radarParams["x_axis"] = range_mat * cos_theta_mat
    radarParams["y_axis"] = range_mat * sine_theta_mat

    if print_summary:
        print("---------------------")
        print(f"rangeResolution = {radarParams['rangeResolution'] * 100:.3f} cm")
        print(f"MAX_RANGE = {radarParams['MAX_RANGE']:.3f} m")
        print(f"Bandwidth = {radarParams['B'] / 1e9:.3f} GHz")
        print(f"Fc = {radarParams['Fc'] / 1e9:.3f} GHz")
        print(f"Frame rate = {radarParams['fs']:.3f} Hz")
        print(f"Num TX = {radarParams['numTx']}")
        print(f"Num RX = {radarParams['numRx']}")
        print("---------------------")

    return radarParams


def get_frame_config():
    """Return frame shape parameters used by the capture and FFT pipeline."""
    return {
        "numTxAntennas": NUM_TX,
        "numRxAntennas": NUM_RX,
        "numLoopsPerFrame": LOOPS_PER_FRAME,
        "numADCSamples": ADC_SAMPLES,
        "numAngleBins": NUM_ANGLE_BINS,
        "numChirpsPerFrame": NUM_TX * LOOPS_PER_FRAME,
        "numRangeBins": ADC_SAMPLES,
        "numDopplerBins": LOOPS_PER_FRAME,
    }


__all__ = [
    "NUM_TX",
    "NUM_RX",
    "LOOPS_PER_FRAME",
    "ADC_SAMPLES",
    "NUM_ANGLE_BINS",
    "START_FREQ",
    "FREQ_SLOPE",
    "RAMP_END_TIME",
    "ADC_START_TIME",
    "SAMPLE_RATE",
    "FRAME_RATE",
    "get_radar_params",
    "get_frame_config",
]
