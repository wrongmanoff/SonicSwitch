from core.device_detector import DeviceDetector
from core.audio_router import AudioRouter


detector = DeviceDetector()
router = AudioRouter()

devices = detector.get_sinks()

print("\nAvailable audio devices:")

for index, device in enumerate(devices):
    print(f"{index}. {device['name']}")
    print(f"   Sink: {device['sink_name']}")

if not devices:
    print("No audio devices available.")
    raise SystemExit(1)

# Test using the first dynamically detected device.
selected = [devices[0]["sink_name"]]

print("\nApplying audio configuration...")

try:
    router.apply(selected)
    print("Routing test successful!")

except Exception as error:
    print("Routing test failed:", error)