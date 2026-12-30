
from core.device_detector import DeviceDetector
from core.preset_manager import PresetManager
from core.audio_router import AudioRouter


detector = DeviceDetector()
presets = PresetManager()
router = AudioRouter()

devices = detector.get_sinks()

if not devices:
    print("No audio devices detected.")
    raise SystemExit(1)

print("\nAvailable devices:")

for index, device in enumerate(devices):
    print(f"{index}. {device['name']} ({device['type']})")

print("\nEnter device indexes separated by commas.")
print("Example: 0,1")

selection = input("Select devices: ")

try:
    indexes = [
        int(value.strip())
        for value in selection.split(",")
    ]

    if len(indexes) != len(set(indexes)):
        raise ValueError("Duplicate device indexes.")

    if any(index < 0 or index >= len(devices) for index in indexes):
        raise ValueError("Invalid device index.")

    selected_sinks = [
        devices[index]["sink_name"]
        for index in indexes
    ]

    preset_name = input("Enter preset name: ").strip()

    presets.save_preset(preset_name, selected_sinks)

    print("\nSaved presets:")

    for name, sinks in presets.get_all_presets().items():
        print(f"{name}: {sinks}")

    print("\nApplying saved preset...")

    router.apply(presets.get_preset(preset_name))

    print("Preset applied successfully!")

except (ValueError, KeyError, OSError) as error:
    print("Error:", error)
except Exception as error:
    print("Unexpected error:", error)
