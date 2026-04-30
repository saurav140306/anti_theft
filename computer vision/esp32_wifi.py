import socket
import time


class ESP32WiFi:
    """
    Drop-in WiFi replacement for ESP32Serial.
    Identical interface: connect(), send_command(), read_lines(), close().

    The ESP32 must be running the WiFi firmware (anti_theft_wifi.ino)
    and connected to the same network as this machine.

    Set ESP32_WIFI_HOST in config.py to the IP address printed
    by the ESP32 on startup, and USE_WIFI = True.
    """

    def __init__(self, host, port=8888):
        self.host = host
        self.port = port
        self.sock = None
        self.connected = False
        self._buffer = ""

    def connect(self):
        try:
            print(f"Connecting to ESP32 at {self.host}:{self.port}...")
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5)
            self.sock.connect((self.host, self.port))
            # Switch to non-blocking after connection so read_lines() doesn't stall
            self.sock.setblocking(False)
            self.connected = True
            print(f"Connected to ESP32 WiFi at {self.host}:{self.port}")
            return True
        except Exception as e:
            self.connected = False
            print(f"Could not connect to ESP32 WiFi: {e}")
            print("Check that:")
            print("  1. The ESP32 is running the WiFi firmware")
            print("  2. Both devices are on the same network")
            print(f"  3. ESP32_WIFI_HOST in config.py is correct (currently: {self.host})")
            return False

    def send_command(self, command):
        if not self.connected or self.sock is None:
            print(f"ESP32 not connected. Could not send: {command}")
            return False
        try:
            message = command.strip() + "\n"
            self.sock.sendall(message.encode("utf-8"))
            print(f"Sent to ESP32: {command}")
            return True
        except Exception as e:
            print(f"Failed to send command to ESP32: {e}")
            self.connected = False
            return False

    def read_lines(self):
        """
        Returns any complete lines received from the ESP32 since last call.
        Non-blocking — returns empty list immediately if nothing is available.
        """
        lines = []
        if not self.connected or self.sock is None:
            return lines
        try:
            data = self.sock.recv(4096).decode("utf-8", errors="ignore")
            self._buffer += data
            while "\n" in self._buffer:
                line, self._buffer = self._buffer.split("\n", 1)
                line = line.strip()
                if line:
                    lines.append(line)
        except BlockingIOError:
            # No data available right now — totally normal
            pass
        except OSError:
            # Socket closed or connection lost
            pass
        except Exception as e:
            print(f"WiFi read error: {e}")
            self.connected = False
        return lines

    def close(self):
        if self.sock is not None:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None
        self.connected = False
        self._buffer = ""