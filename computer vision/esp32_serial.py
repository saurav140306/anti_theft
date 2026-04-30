import time
import serial
from serial.tools import list_ports


class ESP32Serial:
    def __init__(self, port="COM11", baud_rate=115200):
        self.port = port
        self.baud_rate = baud_rate
        self.ser = None
        self.connected = False

    def list_available_ports(self):
        ports = list(list_ports.comports())

        if not ports:
            print("No serial ports found.")
            return []

        print("Available serial ports:")
        for port in ports:
            print(f"  {port.device} - {port.description}")

        return ports

    def connect(self):
        self.list_available_ports()

        try:
            print(f"Trying to connect to ESP32 on {self.port}...")
            self.ser = serial.Serial(self.port, self.baud_rate, timeout=0.1)
            time.sleep(2)

            self.connected = True
            print(f"Connected to ESP32 on {self.port}")
            return True

        except Exception as e:
            self.connected = False
            print(f"Could not connect to ESP32 on {self.port}: {e}")
            print("Close Arduino Serial Monitor and check SERIAL_PORT in config.py.")
            return False

    def _try_reconnect(self):
        """Attempt a single silent reconnect. Called automatically before sends."""
        try:
            print("Attempting to reconnect to ESP32...")
            self.ser = serial.Serial(self.port, self.baud_rate, timeout=0.1)
            time.sleep(1)
            self.connected = True
            print("ESP32 reconnected successfully.")
        except Exception as e:
            self.connected = False
            print(f"Reconnect failed: {e}")

    def send_command(self, command):
        # Try to reconnect once if disconnected before giving up
        if not self.connected:
            self._try_reconnect()

        if not self.connected or self.ser is None:
            print(f"ESP32 not connected. Could not send: {command}")
            return False

        try:
            message = command.strip() + "\n"
            self.ser.write(message.encode("utf-8"))
            self.ser.flush()
            print(f"Sent to ESP32: {command}")
            return True

        except Exception as e:
            print(f"Failed to send command to ESP32: {e}")
            self.connected = False
            return False

    def read_lines(self):
        lines = []

        if not self.connected or self.ser is None:
            return lines

        try:
            while self.ser.in_waiting > 0:
                line = self.ser.readline().decode("utf-8", errors="ignore").strip()
                if line:
                    lines.append(line)

        except Exception as e:
            print(f"Failed reading from ESP32: {e}")
            self.connected = False

        return lines

    def close(self):
        if self.ser is not None:
            self.ser.close()
            self.ser = None
            self.connected = False