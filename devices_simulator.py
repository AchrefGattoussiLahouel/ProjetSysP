import threading
from device_client import run_device
from Load_record import load_selected_patients

def main():
    patients = load_selected_patients()

    if not patients:
        print("No ECG recordings available.")
        return

    threads = []
    for device_id, signal, fs, patient_id, record_id in patients:
        print(f"Sending ECG record from device {device_id}, patient {patient_id}, record {record_id}, sampling rate {fs} Hz, number of samples {len(signal)}")
        thread = threading.Thread(target=run_device, args=(device_id, patient_id, record_id, signal, fs))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()
    print("All devices have finished.")

if __name__ == "__main__":
    main()
