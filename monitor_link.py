import socket
import threading
from constants import HOST, MONITOR_PORT
from protocol import send_message


class MonitorLink:
    def __init__(self):
        self.lock = threading.Lock()
        self.conn = None                 # the one connected monitor, or None
        self.running = True

    def start(self):
        self.srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind((HOST, MONITOR_PORT))
        try:
            self.srv.listen()
            self.srv.settimeout(0.5)
            threading.Thread(target=self._accept_loop, daemon=True).start()
        except KeyboardInterrupt:
            print("\nShutting down monitor link.")
            self.close()

    def _accept_loop(self):
        while self.running:
            try:
                conn, _ = self.srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            with self.lock:
                if self.conn is not None:
                    self.conn.close()    # a new monitor replaces the old one
                self.conn = conn
            print("Monitor connected.")

    def send(self, obj):
        with self.lock:
            if self.conn is None:
                return                   # nobody is watching, drop it
            try:
                send_message(self.conn, obj)
            except OSError:
                self.conn.close()        # the monitor left
                self.conn = None

    def close(self):
        self.running = False
        self.srv.close()
        with self.lock:
            if self.conn is not None:
                self.conn.close()
                self.conn = None