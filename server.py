
import socket
import threading
from constants import HOST, DEVICE_PORT
from protocol import (
    send_message,
    recv_message,
    validate_ecg_record
)


def handle_device_client(conn, addr):
    with conn:
        try:
            msg = recv_message(conn)

            if msg is None:
                print(f"Connection closed by {addr}")
                return

            error = validate_ecg_record(msg)

            if error is not None:
                print(f"Invalid ECG record from {addr}: {error}")

                send_message(conn, {
                    "status": "error",
                    "message": error
                })
                return

            device_id = msg["device_id"]
            patient_id = msg["patient_id"]

            print(
                f"Received ECG record from device {device_id}, "
                f"patient {patient_id}"
            )

            send_message(conn, {
                "status": "ok",
                "message": "ECG record received successfully."
            })

        except (ConnectionError, OSError, ValueError, EOFError) as e:
            print(f"Communication error with {addr}: {e}")


def main():

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:

        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        s.bind((HOST, DEVICE_PORT))
        s.listen()

        print(f"Device server listening on {HOST}:{DEVICE_PORT}")

        try:
            while True:

                conn, addr = s.accept()

                print(f"Connected by {addr}")
                threading.Thread(target=handle_device_client, args=(conn, addr)).start()
                 #handle_device_client(conn, addr)

        except KeyboardInterrupt:
            print("\nShutting down device server.")


if __name__ == "__main__":
    main()
