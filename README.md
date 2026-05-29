# TI Radar Kit

This folder contains only the TI radar streaming pieces needed to share the
current setup with others. It has two options:

1. Streaming with realtime heatmap visualization in a local matplotlib window.
2. Raw data collection without any visualization or extra processing.

The kit assumes a TI AWR1843 plus DCA1000-style UDP capture setup. The radar
must be configured before running either Python entry point.

## Folder Layout

```text
ti_radar_kit/
  START.bat
  requirements.txt
  config/
    DataCaptureDemo_1843Muscle.lua
  python/
    streaming.py
    radar_params.py
    radar_processing.py
    heatmap_viewer.py
    collect_data.py
```

## Setup

Install Python dependencies:

```bat
python -m pip install -r requirements.txt
```

Run `config\DataCaptureDemo_1843Muscle.lua` in TI mmWave Studio to configure
the radar and DCA1000. The Python scripts do not send this Lua config to the
hardware; they only receive the UDP radar stream after the radar is already
configured and started.

The default network settings are:

```text
host/static IP: 192.168.33.30
radar/DCA1000 IP: 192.168.33.180
config port: 4096
data port: 4098
```

These values must stay consistent with `config\DataCaptureDemo_1843Muscle.lua`,
`python\radar_params.py`, and `python\streaming.py`.

## Option 1: Realtime Heatmap

Use the launcher:

```bat
START.bat heatmap
```

Or run the Python entry point directly:

```bat
python python\heatmap_viewer.py
```

The viewer opens a local heatmap window and updates it from live UDP frames.
Useful arguments:

```bat
python python\heatmap_viewer.py --dist-limit 2.0 --display-fps 30
python python\heatmap_viewer.py --static-ip 192.168.33.30 --adc-ip 192.168.33.180
```

## Option 2: Data Collection Only

Use the launcher:

```bat
START.bat collect
```

Or run the Python entry point directly:

```bat
python python\collect_data.py
```

By default, recordings are written to:

```text
recordings/session_YYYYMMDD_HHMMSS/radar.bin
recordings/session_YYYYMMDD_HHMMSS/radar_timestamps.csv
```

Useful arguments:

```bat
python python\collect_data.py --duration 30
python python\collect_data.py --max-frames 1000
python python\collect_data.py --out-dir recordings --session test_run
```

`radar.bin` contains concatenated raw int16 IQ frames. The timestamp CSV stores
`frame_num,timestamp_unix` for each written frame.
