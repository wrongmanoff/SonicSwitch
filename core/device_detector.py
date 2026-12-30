import json
import subprocess

class DeviceDetector:
    "discorver currently available devices"
    @staticmethod
    def get_sinks():
        try:
            result = subprocess.run(
                ["pactl", "-f", "json", "list", "sinks"],
                capture_output=True,
                text=True,
                check=True,
                timeout=5
            )

            sinks = json.loads(result.stdout)
            devices = []

            for sink in sinks:
                properties = sink.get("properties", {})
                name = sink.get("name", "")
                description = sink.get("description", name)

                if (
                    "bluez" in name.lower() or properties.get("device.api") == "bluez5"
                ): 
                    device_type = "Bluetooth"
                
                elif ( 
                    properties.get("device.bus") == "usb"
                ): 
                    device_type = "USB"
                
                elif (
                    "alsa" in name.lower()
                ): 
                    device_type = "Wired/Built_in"

                else:
                    device_type = "other"

                identity = ( 
                    properties.get("device.serial")
                    or properties.get("device.bus_path")
                    or properties.get("device.string")
                    or properties.get("api.bluez5.address")
                    or name
                )

                devices.append({
                    "id": identity,
                    "name": description,
                    "sink_name": name,
                    "type": device_type,
                    "state": sink.get("state", "UNKNOWN"),
                    "properities": properties
                })

            return devices
        
        except subprocess.CalledProcessError as error:
            print("Audio discovery failed:", error.stderr)
            return[]
        except (subprocess.TimeoutExpired, json.JSONDecodeError) as error:
            print("Audio discovery error:", error)
            return[]

    @classmethod
    def print_devices(cls):
        devices = cls.get_sinks()

        if not devices:
            print("No audio output devicces found")
            return

        for device in devices: 
            print(f"Name: {device['name']}")
            print(f"Type: {device['type']}")
            print(f"Sink: {device['sink_name']}")
            print(f"ID:   {device['id']}")
            print(f"State: {device['state']}")

if __name__ == "__main__":
    DeviceDetector.print_devices()