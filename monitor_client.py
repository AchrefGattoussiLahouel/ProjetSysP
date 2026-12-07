import socket
from constants import HOST, MONITOR_PORT
from protocol import recv_message


def main():
    with socket.create_connection((HOST, MONITOR_PORT)) as s:
        print("Monitor connected. Waiting for data...\n")
        while True:
            msg = recv_message(s)
            if msg is None:
                print("Server closed the connection.")
                break

            if msg["type"] == "ECG_RESULT":
                hr = f"{msg['heart_rate']:.1f}" if msg["heart_rate"] else "n/a"
                pt = f"{msg['processing_time'] * 1000:.1f}" if msg["processing_time"] else "n/a"
                print(f"{msg['record_id']:6} {msg['device_id']:10} {msg['status']:14} "
                      f"{hr:>6} {pt:>8} ")
            elif msg["type"] == "ALERT":
                print(f"   !! ALERT {msg['device_id']}: {msg['reason']}")


if __name__ == "__main__":
    try:
        main()
    except ConnectionRefusedError:
        print("Cannot connect: is the server running?")
    except KeyboardInterrupt:
        print("\nMonitor stopped.")