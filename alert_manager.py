import threading
from constants import HR_LOW, HR_HIGH, RR_CV_ALERT


def check_alerts(result):
    """Return a list of alert reasons. These are screening flags, not diagnoses."""
    if result["status"] != "processed":
        return [f"status: {result['status']}"]

    reasons = []
    hr = result["heart_rate"]
    if hr < HR_LOW:
        reasons.append(f"heart rate low ({hr:.0f} bpm)")
    elif hr > HR_HIGH:
        reasons.append(f"heart rate high ({hr:.0f} bpm)")
    if result["rr_cv"] > RR_CV_ALERT:
        reasons.append("irregular rhythm")
    return reasons


class AlertManager:
    def __init__(self):
        self.cond = threading.Condition()
        self.alerts = []
        self.closed = False

    def push(self, alert):
        with self.cond:

            self.alerts.append(alert)
            self.cond.notify()           # wake the sleeping consumer

    def get(self):
        with self.cond:
            while not self.alerts and not self.closed:
                self.cond.wait()         # sleep, no CPU used
            if self.alerts:
                return self.alerts.pop(0)
            return None                  # closed and nothing left

    def close(self):
        with self.cond:
            self.closed = True
            self.cond.notify_all()