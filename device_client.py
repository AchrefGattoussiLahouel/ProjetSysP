
import socket
import time

from constants import HOST, DEVICE_PORT
from protocol import send_message, recv_message


def send_ecg_record(device_id, patient_id, record_id, signal, fs):
    """
    Connect to the server, send one ECG recording,
    receive its response, and close the connection.
    """

    message = {
        "type": "ECG_RECORD",
        "device_id": device_id,
        "patient_id": patient_id,
        "record_id": record_id,
        "sampling_rate": fs,
        "lead": "II",
        "samples": signal.tolist()
    }

    with socket.create_connection((HOST, DEVICE_PORT)) as sock:

        send_message(sock, message)

        reply = recv_message(sock)

    return reply


def run_device(device_id, patient_id, record_id, signal, fs):
  

    start = time.perf_counter()

    try:
        reply = send_ecg_record(
            device_id,
            patient_id,
            record_id,
            signal,
            fs
        )

        elapsed = (time.perf_counter() - start) * 1000

        print(f"[{device_id}] Response: {reply}")
        print(f"[{device_id}] Round-trip time: {elapsed:.2f} ms")

    except (OSError, ConnectionError, ValueError) as error:
        print(f"[{device_id}] Communication error: {error}")


if __name__ == "__main__":

    from Load_record import load_selected_patients

    patients = load_selected_patients()

    if not patients:
        print("No ECG recordings available.")
    else:
        device_id,signal,fs, patient_id, record_id = patients[0]
        print(f"Sending ECG record from device {device_id}, patient {patient_id}, record {record_id}, sampling rate {fs} Hz, number of samples {len(signal)}")

        run_device(
            device_id,
            patient_id,
            record_id,
            signal,
            fs
        )
