
import sys

from PySide6.QtCore import QObject, Signal, Qt
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QCheckBox,
    QComboBox,
    QFrame,
    QMessageBox,
    QInputDialog,
    QScrollArea,
)

from core.device_detector import DeviceDetector
from core.device_monitor import DeviceMonitor
from core.audio_router import AudioRouter
from core.preset_manager import PresetManager


class MonitorBridge(QObject):
    """Safely forward monitor events to the Qt GUI thread."""
    device_changed = Signal(str)


class SonicSwitchWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("SonicSwitch")
        self.setMinimumSize(520, 600)
        self.resize(560, 680)

        self.detector = DeviceDetector()
        self.router = AudioRouter()
        self.presets = PresetManager()

        self.device_checkboxes = {}

        self.bridge = MonitorBridge()
        self.bridge.device_changed.connect(self.refresh_devices)

        self.monitor = DeviceMonitor(
            lambda event: self.bridge.device_changed.emit(event)
        )

        self.setup_ui()
        self.refresh_devices()
        self.refresh_presets()

        self.monitor.start()

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        # Header
        header = QHBoxLayout()

        title = QLabel("SonicSwitch")
        title.setObjectName("title")

        subtitle = QLabel("Audio Output Manager")
        subtitle.setObjectName("subtitle")

        title_layout = QVBoxLayout()
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)

        header.addLayout(title_layout)
        header.addStretch()

        self.status_label = QLabel("Monitoring devices")
        self.status_label.setObjectName("status")

        header.addWidget(self.status_label)
        root.addLayout(header)

        # Device section
        section_title = QLabel("OUTPUT DEVICES")
        section_title.setObjectName("section")

        root.addWidget(section_title)

        self.device_container = QWidget()
        self.device_layout = QVBoxLayout(self.device_container)
        self.device_layout.setContentsMargins(0, 0, 0, 0)
        self.device_layout.setSpacing(10)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.device_container)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        root.addWidget(scroll, 1)

        # Apply button
        self.apply_button = QPushButton("Apply Output Selection")
        self.apply_button.setObjectName("applyButton")
        self.apply_button.clicked.connect(self.apply_selection)

        root.addWidget(self.apply_button)

        # Presets section
        preset_title = QLabel("PRESETS")
        preset_title.setObjectName("section")
        root.addWidget(preset_title)

        preset_row = QHBoxLayout()

        self.preset_combo = QComboBox()
        self.preset_combo.setPlaceholderText("Select a preset")

        self.load_button = QPushButton("Load")
        self.load_button.clicked.connect(self.load_preset)

        self.save_button = QPushButton("Save Current")
        self.save_button.clicked.connect(self.save_preset)

        preset_row.addWidget(self.preset_combo, 1)
        preset_row.addWidget(self.load_button)
        preset_row.addWidget(self.save_button)

        root.addLayout(preset_row)

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #151a18;
                color: #e7eee9;
                font-family: 'Inter', 'Noto Sans', sans-serif;
                font-size: 13px;
            }

            QLabel#title {
                font-size: 25px;
                font-weight: 700;
                color: #f0f5f1;
            }

            QLabel#subtitle {
                color: #91a198;
                font-size: 12px;
            }

            QLabel#section {
                color: #8eaa9a;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1px;
            }

            QLabel#status {
                color: #7ed6a2;
                font-size: 11px;
            }

            QFrame#deviceCard {
                background-color: #202824;
                border: 1px solid #34433a;
                border-radius: 10px;
            }

            QCheckBox {
                spacing: 10px;
                font-size: 14px;
                font-weight: 600;
            }

            QCheckBox::indicator {
                width: 19px;
                height: 19px;
            }

            QPushButton {
                background-color: #29352e;
                color: #e7eee9;
                border: 1px solid #405347;
                border-radius: 7px;
                padding: 10px 14px;
            }

            QPushButton:hover {
                background-color: #35483b;
            }

            QPushButton#applyButton {
                background-color: #315d48;
                border: none;
                font-weight: 700;
                padding: 13px;
            }

            QPushButton#applyButton:hover {
                background-color: #3c7558;
            }

            QComboBox {
                background-color: #202824;
                border: 1px solid #405347;
                border-radius: 7px;
                padding: 9px;
            }

            QScrollArea {
                background: transparent;
            }
        """)

    def clear_device_cards(self):
        while self.device_layout.count():
            item = self.device_layout.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    def refresh_devices(self, event=None):
        """Rebuild device cards while preserving valid selections."""

        previous_selection = {
            sink for sink, checkbox in self.device_checkboxes.items()
            if checkbox.isChecked()
        }

        devices = self.detector.get_sinks()

        self.clear_device_cards()
        self.device_checkboxes.clear()

        for device in devices:
            sink_name = device["sink_name"]

            card = QFrame()
            card.setObjectName("deviceCard")

            layout = QHBoxLayout(card)
            layout.setContentsMargins(15, 13, 15, 13)

            checkbox = QCheckBox(device["name"])

            checkbox.setChecked(
                sink_name in previous_selection
            )

            self.device_checkboxes[sink_name] = checkbox

            details = QLabel(
                f"{device['type']}  •  {device['state']}"
            )
            details.setStyleSheet("color: #91a198; font-size: 11px;")

            layout.addWidget(checkbox, 1)
            layout.addWidget(details)

            self.device_layout.addWidget(card)

        self.device_layout.addStretch()

        if not devices:
            self.status_label.setText("No output devices detected")
        else:
            self.status_label.setText(
                f"{len(devices)} output device(s) detected"
            )

    def selected_devices(self):
        return [
            device
            for sink, checkbox in self.device_checkboxes.items()
            if checkbox.isChecked()
            for device in self.detector.get_sinks()
            if device["sink_name"] == sink
        ]

    def apply_selection(self):
        selected = self.selected_devices()

        if not selected:
            QMessageBox.warning(
                self,
                "No device selected",
                "Select at least one output device."
            )
            return

        try:
            self.router.apply(selected)

            QMessageBox.information(
                self,
                "SonicSwitch",
                "Audio routing applied successfully."
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Routing failed",
                str(error)
            )

    def refresh_presets(self):
        self.preset_combo.clear()

        try:
            names = self.presets.get_all_presets().keys()
            self.preset_combo.addItems(sorted(names))

        except Exception as error:
            QMessageBox.warning(
                self,
                "Preset error",
                str(error)
            )

    def save_preset(self):
        selected = self.selected_sinks()

        if not selected:
            QMessageBox.warning(
                self,
                "No device selected",
                "Select at least one device before saving."
            )
            return

        name, accepted = QInputDialog.getText(
            self,
            "Save Preset",
            "Enter preset name:"
        )

        if not accepted:
            return

        try:
            self.presets.save_preset(name, selected)
            self.refresh_presets()

            index = self.preset_combo.findText(name.strip())
            if index >= 0:
                self.preset_combo.setCurrentIndex(index)

        except Exception as error:
            QMessageBox.warning(
                self,
                "Could not save preset",
                str(error)
            )

    def load_preset(self):
        name = self.preset_combo.currentText()

        if not name:
            return

        try:
            sinks = self.presets.get_preset(name)

            available = {
                device["sink_name"]
                for device in self.detector.get_sinks()
            }

            missing = [sink for sink in sinks if sink not in available]

            if missing:
                QMessageBox.warning(
                    self,
                    "Device unavailable",
                    f"These devices are not connect: {missing}"
                )
                return

            for sink, checkbox in self.device_checkboxes.items():
                checkbox.setChecked(sink in sinks)

            self.router.apply(sinks)

            QMessageBox.information(
                self,
                "Preset loaded",
                f"'{name}' has been applied."
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Could not load preset",
                str(error)
            )

    def closeEvent(self, event):
        self.monitor.stop()
        event.accept()


def main():
    app = QApplication(sys.argv)

    window = SonicSwitchWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
