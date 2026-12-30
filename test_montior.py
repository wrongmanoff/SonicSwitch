
import time

from core.device_detector import DeviceDetector
from core.device_monitor import DeviceMonitor


def show_devices():
    devices = DeviceDetector.get_sinks()

    print("\n========== AVAILABLE OUTPUTS ==========")

    if not devices:
        print("No output devices detected.")

    for device in devices:
        print(f"Name:  {device['name']}")
        print(f"Type:  {device['type']}")
        print(f"Sink:  {device['sink_name']}")
        print(f"State: {device['state']}")
        print("--------------------------------------")

    print("======================================\n")


def handle_device_change(event):
    print(f"\n[DEVICE EVENT] {event}")
    print("[REFRESHING DEVICE LIST]")
    show_devices()


if __name__ == "__main__":
    monitor = DeviceMonitor(handle_device_change)

    print("Starting SonicSwitch live device monitor...")
    show_devices()

    monitor.start()

    print("Monitoring for device changes.")
    print("Connect or disconnect a Bluetooth audio device.")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        monitor.stop()
