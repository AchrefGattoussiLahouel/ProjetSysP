
import sys
import os

import numpy as np
import pandas as pd
import wfdb
import matplotlib.pyplot as plt

from scipy.signal import find_peaks
from dotenv import load_dotenv




load_dotenv()

DATAFILE_PATH_RECORDS = os.getenv(
    "DATAFILE_PATH_RECORDS",
    "data/ptbxl"
)




def load_lead_ii(filename_lr):

    record_path = os.path.join(DATAFILE_PATH_RECORDS, filename_lr)

    record = wfdb.read_record(record_path)

    if "II" not in record.sig_name:
        raise ValueError("Lead II is not available in this recording.")

    lead_index = record.sig_name.index("II")

    signal = record.p_signal[:, lead_index]

    return signal, record.fs


# analysis function to detect R peaks and compute heart rate and RR interval standard deviation.

def analyse(signal, fs):

    if len(signal) == 0:
        raise ValueError("The ECG signal is empty.")

    if fs <= 0:
        raise ValueError("Sampling frequency must be positive.")

    if not np.all(np.isfinite(signal)):
        raise ValueError("The ECG signal contains invalid values.")

    x = signal - signal.mean()

    peaks, _ = find_peaks(
        x,
        distance=int(0.3 * fs),
        prominence=0.5 * x.std()
    )

    hr = None
    rr_std = None

    if len(peaks) >= 3:

        rr = np.diff(peaks) / fs

        hr = 60.0 / rr.mean()

        rr_std = rr.std()

    return x, peaks, hr, rr_std


# Main function to load selected patients, analyze their ECG recordings, and plot the results.
def main():

    chosen = pd.read_csv("selected_patients.csv")

    if chosen.empty:
        raise ValueError("No ECG recordings were selected.")

    # Display results for all selected recordings.

    print(f"{'device':10} {'annotations':22} {'peaks':>5} {'HR':>8} {'RR std':>8}")

    for _, row in chosen.iterrows():

        signal, fs = load_lead_ii(row["filename_lr"])

        x, peaks, hr, rr_std = analyse(signal, fs)

        hr_text = f"{hr:8.1f}" if hr is not None else "     n/a"
        std_text = f"{rr_std:8.3f}" if rr_std is not None else "     n/a"

        print(
            f"{row['device_id']:10} "
            f"{str(row['scp_codes'])[:22]:22} "
            f"{len(peaks):5} "
            f"{hr_text} "
            f"{std_text}"
        )

    # Select the recording to visualize.

    index = int(sys.argv[1]) if len(sys.argv) > 1 else 0

    if not 0 <= index < len(chosen):
        raise ValueError(
            f"Invalid index. Choose between 0 and {len(chosen) - 1}."
        )

    row = chosen.iloc[index]

    signal, fs = load_lead_ii(row["filename_lr"])

    x, peaks, hr, rr_std = analyse(signal, fs)

    # Create the time axis.

    t = np.arange(len(x)) / fs

    # Plot the ECG.

    fig, ax = plt.subplots(figsize=(14, 5))

    ax.plot(t, x, linewidth=1, label="ECG Lead II")

    ax.scatter(
        t[peaks],
        x[peaks],
        color="red",
        s=35,
        label="Detected R peaks",
        zorder=3
    )

    ax.set_title(
        f"{row['device_id']} | ECG {row['ecg_id']} | "
        f"Heart rate: {hr:.1f} bpm" if hr is not None
        else f"{row['device_id']} | ECG {row['ecg_id']} | Heart rate unavailable"
    )

    ax.set_xlabel("Time (seconds)")
    ax.set_ylabel("Amplitude (mV, centered)")

    ax.set_xlim(0, len(x) / fs)

    ax.grid(True, alpha=0.3)
    ax.legend()

    plt.tight_layout()

    plt.savefig(f"ecg_{index}.png", dpi=150)

    plt.show()

    plt.close()


if __name__ == "__main__":
    main()
