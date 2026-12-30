
import sys

from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtCore import QObject, Signal, Qt, QRectF, QSize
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


class ToggleSwitch(QCheckBox):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(32)
        self.setTristate(False)

    def sizeHint(self):
        text_width = self.fontMetrics().horizontalAdvance(self.text())

        return QSize(text_width + 60, 32)


    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw device name
        painter.setPen(QColor("#E7EEE9"))
        painter.drawText(
            0,
            0,
            self.width() - 55,
            self.height(),
            Qt.AlignmentFlag.AlignVCenter,
            self.text()
        )

        # Toggle track
        track = QRectF(
            self.width() - 44,
            (self.height() - 22) / 2,
            44,
            22
        )

        track_color = (
            QColor("#315D48")
            if self.isChecked()
            else QColor("#46524B")
        )

        painter.setBrush(track_color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(track, 11, 11)

        # Toggle knob
        knob_x = (
            self.width() - 23
            if self.isChecked()
            else self.width() - 41
        )

        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(
            QRectF(knob_x, track.y() + 3, 16, 16)
        )

        painter.end()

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
        self.update_route_status()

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
        # Current output panel
        self.route_card = QFrame()
        self.route_card.setObjectName("routeCard")

        route_layout = QVBoxLayout(self.route_card)
        route_layout.setContentsMargins(16, 12, 16, 12)
        route_layout.setSpacing(5)

        route_heading = QLabel("CURRENT AUDIO OUTPUT")
        route_heading.setObjectName("routeHeading")

        self.route_value = QLabel("Detecting output...")
        self.route_value.setObjectName("routeValue")

        self.route_hint = QLabel("Checking audio routing status")
        self.route_hint.setObjectName("routeHint")

        route_layout.addWidget(route_heading)
        route_layout.addWidget(self.route_value)
        route_layout.addWidget(self.route_hint)

        root.addWidget(self.route_card)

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

        # Preset controls
        preset_row = QHBoxLayout()
        preset_row.setSpacing(8)
        
        self.preset_combo = QComboBox()
        self.preset_combo.setPlaceholderText("Select a preset")
        
        self.load_button = QPushButton("Load")
        self.load_button.clicked.connect(self.load_preset)
        
        self.save_button = QPushButton("Save")
        self.save_button.clicked.connect(self.save_preset)
        
        self.rename_button = QPushButton("Rename")
        self.rename_button.clicked.connect(self.rename_preset)
        
        self.delete_button = QPushButton("Delete")
        self.delete_button.clicked.connect(self.delete_preset)
        
        preset_row.addWidget(self.preset_combo, 1)
        preset_row.addWidget(self.load_button)
        preset_row.addWidget(self.save_button)
        preset_row.addWidget(self.rename_button)
        preset_row.addWidget(self.delete_button)
        
        root.addLayout(preset_row)

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #050a07;
                color: #b8eec8;
                font-family: 'JetBrainsMono Nerd Font',
                             'JetBrains Mono',
                             'Noto Sans',
                             sans-serif;
                font-size: 13px;
            }

            QLabel#title {
                font-size: 27px;
                font-weight: 800;
                color: #9fef00;
            }

            QLabel#subtitle {
                color: #78c997;
                font-size: 12px;
            }

            QLabel#section {
                color: #3ddc84;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1.5px;
            }

            QLabel#status {
                color: #3ddc84;
                font-size: 11px;
            }

            QFrame#deviceCard {
                background-color: #081b12;
                border: 1px solid rgba(61, 220, 132, 0.25);
                border-radius: 12px;
            }

            QFrame#deviceCard:hover {
                background-color: #0a120c;
                border: 1px solid rgba(61, 220, 132, 0.55);
            }

            QFrame#deviceCard[selected="true"] {
                background-color: #0a1b10;
                border: 1px solid #3ddc84;
            }

            QLabel#deviceName {
                color: #b8eec8;
                font-size: 14px;
                font-weight: 700;
            }

            QLabel#deviceType {
                color: #78c997;
                font-size: 11px;
            }

            QLabel#deviceState {
                color: #78c997;
                background-color: #0a120c;
                border: 1px solid rgba(61, 220, 132, 0.15);
                border-radius: 6px;
                padding: 7px 10px;
                font-size: 10px;
                font-weight: 600;
            }

            QPushButton {
                background-color: #081b12;
                color: #b8eec8;
                border: 1px solid rgba(61, 220, 132, 0.30);
                border-radius: 8px;
                padding: 11px 16px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #142814;
                border: 1px solid #3ddc84;
                color: #9fef00;
            }

            QPushButton#applyButton {
                background-color: #19cb00;
                color: #050a07;
                border: none;
                border-radius: 9px;
                padding: 14px;
                font-weight: 800;
            }

            QPushButton#applyButton:hover {
                background-color: #23fd00;
            }

            QComboBox {
                background-color: #081b12;
                color: #b8eec8;
                border: 1px solid rgba(61, 220, 132, 0.30);
                border-radius: 8px;
                padding: 10px;
            }

            QComboBox:hover {
                border: 1px solid #3ddc84;
            }

            QComboBox QAbstractItemView {
                background-color: #081b12;
                color: #b8eec8;
                selection-background-color: #2d4725;
                border: 1px solid #3ddc84;
            }

            QScrollArea {
                background: transparent;
                border: none;
            }

            QScrollBar:vertical {
                background: #050a07;
                width: 7px;
                margin: 0;
            }

            QScrollBar::handle:vertical {
                background: #2d4725;
                border-radius: 3px;
                min-height: 25px;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }

            QFrame#routeCard {
                background-color: #081b12;
                border: 1px solid rgba(61, 220, 132, 0.35);
                border-radius: 12px;
            }
             
            QLabel#routeHeading {
                color: #78c997;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1.5px;
            }

            QLabel#routeValue {
                color: #9fef00;
                font-size: 17px;
                font-weight: 800;
            }

            QLabel#routeHint {
                color: #78c997;
                font-size: 11px;
            }
        """)

    def get_device_icon(self, device):
        device_type = device["type"].lower()

        if "bluetooth" in device_type:
            return "ᛒ"

        if "usb" in device_type:
            return "⌁"

        if "built" in device_type or "wired" in device_type:
            return "◖"

        return "◉"
    def clear_device_cards(self):
        while self.device_layout.count():
            item = self.device_layout.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    def update_device_card(self, card, selected):
        card.setProperty("selected", selected)

        card.style().unpolish(card)
        card.style().polish(card)
        card.update()

    def update_route_status(self):
        try:
            default_sink = self.router.get_default_sink()

            if default_sink.startswith("sonicswitch_"):
                self.route_value.setText("Multiple outputs")
                self.route_hint.setText(
                    "SonicSwitch combined output is active"
                )

            else:
                devices = self.detector.get_sinks()

                matching_device = next(
                    (
                        device for device in devices
                        if device["sink_name"] == default_sink
                    ),
                    None
                )

                if matching_device:
                    self.route_value.setText(
                        matching_device["name"]
                    )
                    self.route_hint.setText(
                        f"{matching_device['type']} · System default output"
                    )
                else:
                    self.route_value.setText("Unknown output")
                    self.route_hint.setText(default_sink)

        except Exception as error:
            self.route_value.setText("Unable to detect output")
            self.route_hint.setText(str(error))
    def refresh_devices(self, event=None):
        """Rebuild device cards while preserving valid selections."""

        previous_selection = {
            sink for sink, checkbox in self.device_checkboxes.items()
            if checkbox.isChecked()
        }

        devices = [
            device
            for device in self.detector.get_sinks()
            if not device["sink_name"].startswith("sonicswitch_")
        ]

        self.clear_device_cards()
        self.device_checkboxes.clear()

        for device in devices:
            sink_name = device["sink_name"]
            
            card = QFrame()
            card.setObjectName("deviceCard")
            card.setProperty("selected", False)
            
            layout = QHBoxLayout(card)
            layout.setContentsMargins(16, 12, 16, 12)
            layout.setSpacing(14)
            
            # Device information
            info_layout = QVBoxLayout()
            info_layout.setSpacing(5)
            
            name_label = QLabel(device["name"])
            name_label.setObjectName("deviceName")
            
            type_label = QLabel(device["type"])
            type_label.setObjectName("deviceType")
            
            info_layout.addWidget(name_label)
            info_layout.addWidget(type_label)
            
            # Device state
            state_label = QLabel(str(device["state"]).upper())
            state_label.setObjectName("deviceState")
            
            # Toggle switch
            checkbox = ToggleSwitch()
            checkbox.setChecked(sink_name in previous_selection)
            
            self.device_checkboxes[sink_name] = checkbox
            
            checkbox.toggled.connect(
                lambda checked, c=card: self.update_device_card(c, checked)
            )
            
            card.setProperty("selected", checkbox.isChecked())
            
            layout.addLayout(info_layout, 1)
            layout.addWidget(state_label)
            layout.addWidget(checkbox)
            
            self.device_layout.addWidget(card)

        self.device_layout.addStretch()

        if not devices:
            self.status_label.setText("No output devices detected")
        else:
            self.status_label.setText(
                f"{len(devices)} output device(s) detected"
            )
        self.update_route_status()

    def selected_devices(self):
        available_devices = self.detector.get_sinks()

        selected_sinks = {
            sink
            for sink, checkbox in self.device_checkboxes.items()
            if checkbox.isChecked()

        }
        return [
            device
            for device in available_devices
            if device["sink_name"] in selected_sinks
        ]

    def apply_selection(self):
        selected_devices = self.selected_devices()

        if not selected_devices:
            QMessageBox.warning(
                self,
                "No device selected",
                "Select at least one output device."
            )
            return

        # AudioRouter expects sink-name strings, not dictionaries.
        selected_sinks = [
            device["sink_name"]
            for device in selected_devices
        ]

        try:
            self.router.apply(selected_sinks)
            self.update_route_status()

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
        current_name = self.preset_combo.currentText()

        try:
            presets = self.presets.get_all_presets()

            self.preset_combo.clear()
            self.preset_combo.addItems(sorted(presets.keys()))

            index = self.preset_combo.findText(current_name)

            if index >= 0:
                self.preset_combo.setCurrentIndex(index)

            has_presets = bool(presets)

            self.load_button.setEnabled(has_presets)
            self.rename_button.setEnabled(has_presets)
            self.delete_button.setEnabled(has_presets)

        except Exception as error:
            QMessageBox.warning(
                self, "Preset Error", str(error)
            )

    def rename_preset(self):
        old_name = self.preset_combo.currentText()

        if not old_name:
            QMessageBox.warning(
                self, "No Preset", "Select a preset to rename."
            )
            return

        new_name, accepted = QInputDialog.getText(
            self,
            "Rename Preset",
            "Enter new preset name:",
            text=old_name
        )

        if not accepted:
            return

        new_name = new_name.strip()

        if not new_name:
            QMessageBox.warning(
                self, "Invalid Name", "Preset name cannot be empty."
            )
            return

        if new_name == old_name:
            return

        if new_name in self.presets.get_all_presets():
            QMessageBox.warning(
                self,
                "Name Already Exists",
                f"A preset named '{new_name}' already exists."
            )
            return

        try:
            # Resolve old preset, including legacy string-based presets.
            available_devices = self.detector.get_sinks()

            sinks, missing = self.presets.resolve_preset(
                old_name, available_devices
            )

            if missing:
                QMessageBox.warning(
                    self,
                    "Devices Unavailable",
                    "Connect the missing devices before renaming "
                    "this preset."
                )
                return

            devices_by_sink = {
                device["sink_name"]: device
                for device in available_devices
            }

            devices = [
                devices_by_sink[sink]
                for sink in sinks
            ]

            self.presets.save_preset(new_name, devices)
            self.presets.delete_preset(old_name)

            self.refresh_presets()

            index = self.preset_combo.findText(new_name)
            if index >= 0:
                self.preset_combo.setCurrentIndex(index)

            QMessageBox.information(
                self,
                "Preset Renamed",
                f"'{old_name}' renamed to '{new_name}'."
            )

        except Exception as error:
            QMessageBox.critical(
                self, "Rename Failed", str(error)
            )

    def delete_preset(self):
        name = self.preset_combo.currentText()

        if not name:
            QMessageBox.warning(
                self, "No Preset", "Select a preset to delete."
            )
            return

        answer = QMessageBox.question(
            self,
            "Delete Preset",
            f"Are you sure you want to delete '{name}'?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.presets.delete_preset(name)
            self.refresh_presets()

            QMessageBox.information(
                self,
                "Preset Deleted",
                f"'{name}' has been deleted."
            )

        except Exception as error:
            QMessageBox.critical(
                self, "Delete Failed", str(error)
            )

    def save_preset(self):
        selected = self.selected_devices()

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

        name = name.strip()

        if not name:
            QMessageBox.warning(
                self, "Invalid name", "Preset name cannot be empty."
            )
            return

        existing = self.presets.get_all_presets()

        if name in existing:
            answer = QMessageBox.question(
                self,
                "Overwrite Preset",
                f"'{name}' already exists. Overwrite it?",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

        try:
            self.presets.save_preset(name, selected)
            self.refresh_presets()

            index = self.preset_combo.findText(name)
            if index >= 0:
                self.preset_combo.setCurrentIndex(index)

            QMessageBox.information(
                self,
                "Preset Saved",
                f"Preset '{name}' saved successfully."
            )

        except Exception as error:
            QMessageBox.critical(
                self, "Save Failed", str(error)
            )

    def load_preset(self):
        name = self.preset_combo.currentText()

        if not name:
            return

        try:
            available_devices = self.detector.get_sinks()

            sinks, missing = self.presets.resolve_preset(
                name,
                available_devices
            )


            if missing:
                QMessageBox.warning(
                    self,
                    "Device unavailable",
                    f"These devices are not connect: {missing}"
                )
                return
            
            if not sinks:
                QMessageBox.wraning(
                    self,
                    "No devices found",
                    "no avalaibale devices could be reoslved for htis preset"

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
