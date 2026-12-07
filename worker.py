from constants import WORK_FACTOR
from processing import process_ecg


def worker_loop(task_q, result_q):
    while True:
        task = task_q.get()                  # sleeps until a task exists
        if task is None:                     # stop signal
            break
        device_id, patient_id, record_id, samples, fs, t_in = task

        try:
            result = process_ecg(record_id, samples, fs, WORK_FACTOR)
        except Exception:
            result = {"record_id": record_id, "status": "failed",
                      "heart_rate": None, "rr_cv": None, "processing_time": None}

        # attach what the worker was given, so the server knows who this is
        result["device_id"] = device_id
        result["patient_id"] = patient_id
        result["t_in"] = t_in
        result_q.put(result)