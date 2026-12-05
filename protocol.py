import pickle

REQUIRED_FIELDS = (
    "type", "device_id", "patient_id", "record_id",
    "sampling_rate", "samples"
)


def send_message(f, obj):
    pickle.dump(obj, f)
    f.flush()


def recv_message(f):
    try:
        return pickle.load(f)
    except EOFError:
        return None


def validate_ecg_record(msg):
    if not isinstance(msg, dict):
        return "message is not a dictionary"

    for field in REQUIRED_FIELDS:
        if field not in msg:
            return f"missing field: {field}"

    if msg["type"] != "ECG_RECORD":
        return f"unknown type: {msg['type']}"

    if not isinstance(msg["samples"], list) or len(msg["samples"]) == 0:
        return "samples must be a non-empty list"

    return None