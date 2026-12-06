
import pickle
import struct

REQUIRED_FIELDS = (
    "type",
    "device_id",
    "patient_id",
    "record_id",
    "sampling_rate",
    "samples"
)

MAX_MESSAGE_SIZE = 10 * 1024 * 1024  # 10 MB


def send_message(sock, obj):
    # Serialize the Python object
    data = pickle.dumps(obj)

    # Create a 4-byte header containing the message size
    header = struct.pack("!I", len(data))

    # Send the header and the message
    sock.sendall(header + data)


def recv_exactly(sock, size):
    data = bytearray()

    while len(data) < size:
        chunk = sock.recv(size - len(data))

        if not chunk:
            if len(data) == 0:
                return None

            raise ConnectionError("Incomplete message received")

        data.extend(chunk)

    return bytes(data)


def recv_message(sock):
    # Receive the 4-byte header
    header = recv_exactly(sock, 4)

    if header is None:
        return None

    message_size = struct.unpack("!I", header)[0]

    if message_size > MAX_MESSAGE_SIZE:
        raise ValueError("Message is too large")

    # Receive the complete message
    data = recv_exactly(sock, message_size)

    if data is None:
        raise ConnectionError("Connection closed before message was received")

    return pickle.loads(data)


def validate_ecg_record(msg):

    if not isinstance(msg, dict):
        return "message is not a dictionary"

    for field in REQUIRED_FIELDS:
        if field not in msg:
            return f"missing field: {field}"

    if msg["type"] != "ECG_RECORD":
        return f"unknown message type: {msg['type']}"

    if not isinstance(msg["samples"], list) or not msg["samples"]:
        return "samples must be a non-empty list"

    return None
