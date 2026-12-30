import subprocess
import threading
from typing import Callable, Optional

class DeviceMonitor:
    "watch pulse audio for ouput-device changes"

    def __init__(self, on_change: Callable[[str], None]):
        self.on_change = on_change
        self.process: Optional[subprocess.Popen] = None
        self.thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

    def start(self):
        "listen for aduio deivece events"
        if self.thread and self.thread.is_alive():
            return

        self._stop_event.clear()

        self.thread = threading.Thread(
            target=self._listen,
            daemon=True,
            name="SonicSwitchDeviceMontior"
        )

        self.thread.start() 

    def _listen(self):
        try:
            self.process = subprocess.Popen(
                ["pactl", "subscribe"],
                stdout = subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )

            if self.process.stdout is None:
                return
            
            for line in self.process.stdout: 
                if self._stop_event.is_set():
                    break

                event = line.strip()

                if " on sink " in event or " on card " in event:
                    try:
                        self.on_change(event)
                    except Exception as error:
                        print("monitor callback error", error)

        except FileNotFoundError:
            print("pactl was not found")
        except Exception as error:
            if not self._stop_event.is_set():
                print("Device montior error:", error)
            
        finally:
            if self.process and self.process.poll() is None:
                self.process.terminate()
                self.process.wait()

            self.process = None

    def stop(self):
        "stop background listenr"

        self._stop_event.set()

        if self.process and self.process.poll() is None:
            self.process.terminate()

        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=3)

        print("SoniceSwitch device montor stopped")