
import json
from pathlib import Path


class PresetManager:

    def __init__(self, config_dir=None):
        if config_dir is None:
            config_dir = Path.home() / ".config" / "sonicswitch"

        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)

        self.preset_file = self.config_dir / "presets.json"

        if not self.preset_file.exists():
            self._save_data({})

    def _load_data(self):
        with self.preset_file.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("Invalid preset file.")

        return data

    def _save_data(self, data):
        temp_file = self.preset_file.with_suffix(".tmp")

        with temp_file.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

        temp_file.replace(self.preset_file)

    def save_preset(self, name, devices):
        name = name.strip()

        if not name:
            raise ValueError("Preset name cannot be empty.")

        if not devices:
            raise ValueError("Select at least one device.")

        # Store device identity and metadata, not just sink names.
        saved_devices = []

        for device in devices:
            saved_devices.append({
                "id": device["id"],
                "name": device["name"],
                "type": device["type"],
                "sink_name": device["sink_name"]
            })

        data = self._load_data()
        data[name] = saved_devices

        self._save_data(data)

        print(f"Preset '{name}' saved.")

    def get_preset(self, name):
        data = self._load_data()

        if name not in data:
            raise KeyError(f"Preset '{name}' does not exist.")

        return data[name]

    def get_all_presets(self):
        return self._load_data()

    def delete_preset(self, name):
        data = self._load_data()

        if name not in data:
            raise KeyError(f"Preset '{name}' does not exist.")

        del data[name]
        self._save_data(data)

    def resolve_preset(self, name, available_devices):
        """
        Resolve saved device identities to currently available sinks.
        Supports older presets containing only sink-name strings.
        """
        saved_devices = self.get_preset(name)
        resolved_sinks = []
        missing_devices = []

        for saved in saved_devices:

            # Backward compatibility with the original preset format.
            if isinstance(saved, str):
                match = next(
                    (
                        device for device in available_devices
                        if device["sink_name"] == saved
                    ),
                    None
                )

            else:
                match = next(
                    (
                        device for device in available_devices
                        if device["id"] == saved["id"]
                    ),
                    None
                )

            if match:
                resolved_sinks.append(match["sink_name"])
            else:
                missing_devices.append(
                    saved if isinstance(saved, str) else saved["name"]
                )

        return resolved_sinks, missing_devices
