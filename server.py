
import socket
import threading
import multiprocessing
from worker import worker_loop
from result_manager import ResultStore
import time
from constants import HOST, DEVICE_PORT,NUM_WORKERS, WORK_FACTOR,QUEUE_MAX
import queue
from alert_manager import AlertManager,check_alerts
from monitor_link import MonitorLink

from processing import process_ecg
from protocol import (
    send_message,
    recv_message,
    validate_ecg_record
)
tasks = multiprocessing.Queue(maxsize=QUEUE_MAX)
result_q = multiprocessing.Queue()
results = ResultStore()
alerts = AlertManager()
monitor_link = MonitorLink()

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
            record_id = msg["record_id"]
            device_id = msg["device_id"]
            patient_id = msg["patient_id"]

            print(
                f"Received ECG record from device {device_id}, "
                f"patient {patient_id}"
            )

            task = (msg["device_id"],msg["patient_id"], msg["record_id"], msg["samples"],
                    msg["sampling_rate"], time.perf_counter())
        
            try:
                tasks.put_nowait(task)
            except queue.Full:
                print(f"Task queue is full. Dropping task from {addr}")
                send_message(conn, {
                    "status": "error",
                    "message": "Server is busy. Please try again later."
                })
                return     
            send_message(conn, {
                "status": "ok",
                "message": "ECG record received successfully."
            })

        except (ConnectionError, OSError, ValueError, EOFError) as e:
            print(f"Communication error with {addr}: {e}")



def collect_results():
    while True:
        result = result_q.get()              # sleeps until a worker sends a result
        if result is None:                   # stop signal
            break

        result["latency"] = time.perf_counter() - result.pop("t_in")
        results.add(result)
        print(f"Processed record {result['record_id']} from device {result['device_id']}, "
              f"latency: {result['latency']}")
        monitor_link.send({"type": "ECG_RESULT", **result})

        for reason in check_alerts(result):
            alerts.push({"type": "ALERT", "device_id": result["device_id"],
                         "record_id": result["record_id"], "reason": reason})

def alerts_dispatcher():
    while True:
        alert = alerts.get()
        if alert is None:
            break
        print(f"!!ALERT: {alert['type']} for device {alert['device_id']}, "
              f"record {alert['record_id']}, reason: {alert['reason']}")



def main():
    workers = [multiprocessing.Process(target=worker_loop, args=(tasks, result_q))
               for _ in range(NUM_WORKERS)]    
    monitor_link.start()
    for w in workers:
        w.start()

    t_alerts = threading.Thread(target=alerts_dispatcher)
    t_collector = threading.Thread(target=collect_results)
    
    t_collector.start()
    t_alerts.start()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:

        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        s.bind((HOST, DEVICE_PORT))
        s.listen()
        s.settimeout(0.5)
        print(f"Device server listening on {HOST}:{DEVICE_PORT}")

        try:
            while True:
                try:    
                    conn, addr = s.accept()

                    print(f"Connected by {addr}")
                    threading.Thread(target=handle_device_client, args=(conn, addr)).start()
                    #handle_device_client(conn, addr)
                except socket.timeout:
                    continue
        except KeyboardInterrupt:
            print("\nShutting down device server.")
    tasks.put(None)
    
    t_collector.join()
    t_alerts.join()

    for w in workers:
        w.join()   
    result_q.put(None)     
    alerts.close()
    t_alerts.join()

    monitor_link.close()

if __name__ == "__main__":
    main()
