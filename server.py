
import socket
import threading
from result_manager import ResultStore
import time
from constants import HOST, DEVICE_PORT,NUM_WORKERS, WORK_FACTOR,QUEUE_MAX
import queue
from concurrent.futures import ProcessPoolExecutor
from alert_manager import AlertManager,check_alerts
from processing import process_ecg
from functools import partial
from protocol import (
    send_message,
    recv_message,
    validate_ecg_record
)
tasks = queue.Queue(maxsize=QUEUE_MAX)
results = ResultStore()
alerts = AlertManager()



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

def dispatch_tasks(executor):
    while True:
        task=tasks.get()
        if task is None:
            break
        device_id,patient_id, record_id, samples, fs, t_in = task
        future = executor.submit(process_ecg, record_id, samples, fs)
        result=future.add_done_callback(partial(on_done, device_id, patient_id, record_id, t_in))
            

def on_done(device_id, patient_id, record_id, t_in, future):
    try:
        result = future.result()
    except Exception as e:
        print(f"[{device_id}] record {record_id} FAILED: {e}")
        return
    latency = (time.perf_counter() - t_in) * 1000
    print(f"[{device_id}] record {record_id}: {result['status']}, "
          f"HR={result['heart_rate']}, latency={latency:.0f} ms")
    result["device_id"] = device_id
    result["patient_id"] = patient_id
    results.add(result)
    print(results.snapshot())

    for reason in check_alerts(result):
        alerts.push({"type": "ALERT", "device_id": device_id,
                     "record_id": record_id, "reason": reason})


def alerts_dispatcher():
    while True:
        alert = alerts.get()
        if alert is None:
            break
        print(f"!!ALERT: {alert['type']} for device {alert['device_id']}, "
              f"record {alert['record_id']}, reason: {alert['reason']}")



def main():
    executor=ProcessPoolExecutor(max_workers=NUM_WORKERS)
    t_alerts = threading.Thread(target=alerts_dispatcher)
    t_dispatcher = threading.Thread(target=dispatch_tasks,args=(executor,))
    
    t_dispatcher.start()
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
    
    t_dispatcher.join()

    executor.shutdown(wait=True)
    
    alerts.close()
    t_alerts.join()
    
if __name__ == "__main__":
    main()
