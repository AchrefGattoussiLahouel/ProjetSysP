import time
import numpy as np
from scipy.signal import butter, sosfiltfilt, find_peaks

MIN_SECONDS = 2          # a recording shorter than this is rejected
FLAT_STD = 1e-3          # below this standard deviation the signal is "flat"
BAND = (0.5, 40.0)       # band-pass range in Hz


def bandpass(x, fs):
    sos = butter(2, BAND, btype="bandpass", fs=fs, output="sos")
    return sosfiltfilt(sos, x)


def process_ecg(record_id, signal, fs, work_factor=1):
    """Analyse one single-lead ECG. Never raises on bad data, always returns a dict."""
    t0 = time.perf_counter()
    result = {
        "record_id": record_id,
        "status": None,
        "heart_rate": None,
        "rr_mean": None,
        "rr_std": None,
        "rr_cv": None,
        "n_peaks": 0,
        "processing_time": None,
    }

    def finish(status):
        result["status"] = status
        result["processing_time"] = time.perf_counter() - t0
        return result

    # 1. validation
    try:
        x = np.asarray(signal, dtype=float)
    except (TypeError, ValueError):
        return finish("invalid_signal")
    if fs <= 2 * BAND[1] or x.ndim != 1 or len(x) < MIN_SECONDS * fs:
        return finish("invalid_signal")
    if not np.isfinite(x).all():
        return finish("invalid_signal")

    # 2. quality check
    if x.std() < FLAT_STD:
        return finish("poor_quality")

    # 3. preprocessing (work_factor > 1 is artificial extra load for benchmarks)
    x = x - x.mean()
    for _ in range(max(1, work_factor)):
        y = bandpass(x, fs)

    # 4. R-peaks
    peaks, _ = find_peaks(y, distance=int(0.3 * fs), prominence=0.5 * y.std())
    result["n_peaks"] = int(len(peaks))
    if len(peaks) < 3:
        return finish("no_rpeaks")

    # 5. RR intervals, heart rate, irregularity
    rr = np.diff(peaks) / fs
    result["rr_mean"] = float(rr.mean())
    result["rr_std"] = float(rr.std())
    result["rr_cv"] = float(rr.std() / rr.mean())
    result["heart_rate"] = float(60.0 / rr.mean())
    return finish("processed")