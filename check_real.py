from Load_record import load_selected_patients
from processing import process_ecg

patients = load_selected_patients()

print(f"{'device':10} {'status':14} {'peaks':>5} {'HR':>6} {'RR std':>7} {'RR cv':>6} {'ms':>6}")
for i, (device_id, signal, fs) in enumerate(patients):
    r = process_ecg(i + 1, signal, fs)
    hr = f"{r['heart_rate']:.1f}" if r["heart_rate"] else "n/a"
    std = f"{r['rr_std']:.3f}" if r["rr_std"] else "n/a"
    cv = f"{r['rr_cv']:.3f}" if r["rr_cv"] else "n/a"
    ms = r["processing_time"] * 1000
    print(f"{device_id:10} {r['status']:14} {r['n_peaks']:5} {hr:>6} {std:>7} {cv:>6} {ms:6.1f}")