# SonicSwitch 🎧

SonicSwitch is a lightweight Linux desktop audio manager built with Python. It allows users to manage audio output devices and route audio to multiple devices simultaneously using PipeWire's PulseAudio interface.

## Features

- **Device Detection:** Automatically detects available audio output devices.
- **Audio Routing:** Switch audio output between connected devices.
- **Multi-Device Output:** Play audio through multiple output devices simultaneously.
- **Preset Management:** Save and load audio routing configurations.
- **GUI:** Simple graphical interface for managing audio devices.

## Tech Stack

- Python
- PySide6 / Qt
- PipeWire
- PulseAudio (`pactl`)

## Requirements

- Linux operating system
- Python 3
- PipeWire with `pipewire-pulse`
- `pactl` (PulseAudio command-line utility)
- Python dependencies listed in `requirements.txt`

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/SonicSwitch.git
cd SonicSwitch
```

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Run the application:

```bash
python main.py
```

Connect your audio devices, select the desired outputs, and apply your audio routing configuration. You can also save configurations as presets and load them whenever needed.

## Project Structure

```text
SonicSwitch/
├── core/
│   ├── device_detector.py
│   ├── audio_router.py
│   └── preset_manager.py
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

*Note: The project structure above is illustrative; adjust it to match your actual files.*

## License

This project is currently open-source. A formal license can be added later.
