import sys
import time
import cv2
from PyQt5 import QtCore, QtGui, QtWidgets
import serial
from threading import Thread

class VideoThread(QtCore.QThread):
    change_pixmap_signal = QtCore.pyqtSignal(QtGui.QPixmap)

    def __init__(self, rtsp_url):
        super().__init__()
        self.rtsp_url = rtsp_url
        self._run_flag = True
        self.cap = None

    def run(self):
        self.cap = cv2.VideoCapture(self.rtsp_url)
        while self._run_flag:
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                height, width, _ = frame.shape
                bytes_per_line = 3 * width
                qt_image = QtGui.QImage(frame.data, width, height, bytes_per_line, QtGui.QImage.Format_RGB888)
                pixmap = QtGui.QPixmap.fromImage(qt_image)
                self.change_pixmap_signal.emit(pixmap)
            time.sleep(0.03)  # Approximately 30 fps
        if self.cap:
            self.cap.release()

    def stop(self):
        self._run_flag = False
        self.wait()

    def update_rtsp(self, new_rtsp):
        if self.cap:
            self.cap.release()
        self.rtsp_url = new_rtsp
        self.cap = cv2.VideoCapture(self.rtsp_url)

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

        # Window settings
        self.setWindowTitle("Man 10inch QDT WM18")
        self.setFixedSize(1920, 1200)

        # Config data
        self.config = {
            "frame_video": {"x": 70, "y": 70, "width": 1780, "height": 900},
            "elevation_scale": {"x": 10, "y": 70, "width": 60, "height": 900},
            "azimuth_scale": {"x": 70, "y": 10, "width": 1780, "height": 60},
            "labels": {
                "distance": {"x": 300, "y": 1030, "width": 200, "height": 40, "text": "Khoảng Cách"},
                "elevation_angle": {"x": 770, "y": 1030, "width": 200, "height": 40, "text": "Góc Tầm"},
                "azimuth_angle": {"x": 1220, "y": 1030, "width": 200, "height": 40, "text": "Góc Hướng"}
            },
            "text_edits": {
                "distance": {"x": 500, "y": 1030, "width": 120, "height": 40},
                "elevation_angle": {"x": 970, "y": 1030, "width": 120, "height": 40},
                "azimuth_angle": {"x": 1420, "y": 1030, "width": 120, "height": 40}
            },
            "video_widget": {"x": 4, "y": 4, "width": 1772, "height": 892},
            "camera": {
                "day": {"rtsp": "rtsp://admin:system123@192.168.100.24:554/Streaming/Channels/1"},
                "night": {"rtsp": "rtsp://admin:system123@192.168.100.25:554/ch0/stream0"},
                "local": 0
            },
            "colors": {
                "day": {"background": "black", "text": "white", "label_background": "black", "label_text": "white", "border": "white"},
                "night": {"background": "white", "text": "black", "label_background": "white", "label_text": "black", "border": "black"}
            },
            "font_size": 14,
            "border_thickness": 3,
            "initial_values": {"distance": 0, "elevation_angle": 45, "azimuth_angle": 39},
            "serial_port": "/dev/ttyTHS0",
            "serial_baudrate": 115200
        }

        # Current mode (start with day)
        self.current_mode = "day"
        self.rtsp_url = self.config["camera"]["day"]["rtsp"]

        # Serial connection
        self.serial = serial.Serial(self.config["serial_port"], self.config["serial_baudrate"], timeout=1)
        self.serial_thread = Thread(target=self.read_serial)
        self.serial_thread.daemon = True
        self.serial_thread.start()

        # Video frame (QFrame)
        self.video_frame = QtWidgets.QFrame(self)
        self.video_frame.setGeometry(
            self.config["frame_video"]["x"],
            self.config["frame_video"]["y"],
            self.config["frame_video"]["width"],
            self.config["frame_video"]["height"]
        )
        self.video_frame.setStyleSheet(f"border: {self.config['border_thickness']}px solid {self.config['colors'][self.current_mode]['border']};")

        # Video widget (QLabel inside video_frame)
        self.video_label = QtWidgets.QLabel(self.video_frame)
        self.video_label.setGeometry(
            self.config["video_widget"]["x"],
            self.config["video_widget"]["y"],
            self.config["video_widget"]["width"],
            self.config["video_widget"]["height"]
        )
        self.video_label.setScaledContents(True)

        # Elevation slider (vertical)
        self.elevation_slider = QtWidgets.QSlider(QtCore.Qt.Vertical, self)
        self.elevation_slider.setGeometry(
            self.config["elevation_scale"]["x"],
            self.config["elevation_scale"]["y"],
            self.config["elevation_scale"]["width"],
            self.config["elevation_scale"]["height"]
        )
        self.elevation_slider.setMinimum(0)
        self.elevation_slider.setMaximum(90)  # Assuming elevation range 0-90 degrees
        self.elevation_slider.setValue(self.config["initial_values"]["elevation_angle"])
        self.elevation_slider.valueChanged.connect(self.update_elevation)

        # Azimuth slider (horizontal)
        self.azimuth_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal, self)
        self.azimuth_slider.setGeometry(
            self.config["azimuth_scale"]["x"],
            self.config["azimuth_scale"]["y"],
            self.config["azimuth_scale"]["width"],
            self.config["azimuth_scale"]["height"]
        )
        self.azimuth_slider.setMinimum(0)
        self.azimuth_slider.setMaximum(360)  # Assuming azimuth range 0-360 degrees
        self.azimuth_slider.setValue(self.config["initial_values"]["azimuth_angle"])
        self.azimuth_slider.valueChanged.connect(self.update_azimuth)

        # Labels
        self.distance_label = QtWidgets.QLabel(self.config["labels"]["distance"]["text"], self)
        self.distance_label.setGeometry(
            self.config["labels"]["distance"]["x"],
            self.config["labels"]["distance"]["y"],
            self.config["labels"]["distance"]["width"],
            self.config["labels"]["distance"]["height"]
        )

        self.elevation_label = QtWidgets.QLabel(self.config["labels"]["elevation_angle"]["text"], self)
        self.elevation_label.setGeometry(
            self.config["labels"]["elevation_angle"]["x"],
            self.config["labels"]["elevation_angle"]["y"],
            self.config["labels"]["elevation_angle"]["width"],
            self.config["labels"]["elevation_angle"]["height"]
        )

        self.azimuth_label = QtWidgets.QLabel(self.config["labels"]["azimuth_angle"]["text"], self)
        self.azimuth_label.setGeometry(
            self.config["labels"]["azimuth_angle"]["x"],
            self.config["labels"]["azimuth_angle"]["y"],
            self.config["labels"]["azimuth_angle"]["width"],
            self.config["labels"]["azimuth_angle"]["height"]
        )

        # Text edits
        self.distance_edit = QtWidgets.QLineEdit(str(self.config["initial_values"]["distance"]), self)
        self.distance_edit.setGeometry(
            self.config["text_edits"]["distance"]["x"],
            self.config["text_edits"]["distance"]["y"],
            self.config["text_edits"]["distance"]["width"],
            self.config["text_edits"]["distance"]["height"]
        )
        self.distance_edit.returnPressed.connect(self.update_distance)

        self.elevation_edit = QtWidgets.QLineEdit(str(self.config["initial_values"]["elevation_angle"]), self)
        self.elevation_edit.setGeometry(
            self.config["text_edits"]["elevation_angle"]["x"],
            self.config["text_edits"]["elevation_angle"]["y"],
            self.config["text_edits"]["elevation_angle"]["width"],
            self.config["text_edits"]["elevation_angle"]["height"]
        )
        self.elevation_edit.returnPressed.connect(self.update_elevation_from_edit)

        self.azimuth_edit = QtWidgets.QLineEdit(str(self.config["initial_values"]["azimuth_angle"]), self)
        self.azimuth_edit.setGeometry(
            self.config["text_edits"]["azimuth_angle"]["x"],
            self.config["text_edits"]["azimuth_angle"]["y"],
            self.config["text_edits"]["azimuth_angle"]["width"],
            self.config["text_edits"]["azimuth_angle"]["height"]
        )
        self.azimuth_edit.returnPressed.connect(self.update_azimuth_from_edit)

        # Switch mode button (for day/night)
        self.switch_button = QtWidgets.QPushButton("Switch to Night", self)
        self.switch_button.setGeometry(1700, 1030, 150, 40)
        self.switch_button.clicked.connect(self.switch_mode)

        # Apply initial styles
        self.apply_styles()

        # Video thread
        self.video_thread = VideoThread(self.rtsp_url)
        self.video_thread.change_pixmap_signal.connect(self.update_video)
        self.video_thread.start()

    def apply_styles(self):
        colors = self.config["colors"][self.current_mode]
        font = QtGui.QFont()
        font.setPointSize(self.config["font_size"])

        self.setStyleSheet(f"background-color: {colors['background']}; color: {colors['text']};")

        for label in [self.distance_label, self.elevation_label, self.azimuth_label]:
            label.setFont(font)
            label.setStyleSheet(f"background-color: {colors['label_background']}; color: {colors['label_text']};")

        for edit in [self.distance_edit, self.elevation_edit, self.azimuth_edit]:
            edit.setFont(font)
            edit.setStyleSheet(f"background-color: {colors['background']}; color: {colors['text']}; border: 1px solid {colors['border']};")

        self.video_frame.setStyleSheet(f"border: {self.config['border_thickness']}px solid {colors['border']};")
        self.switch_button.setStyleSheet(f"background-color: {colors['background']}; color: {colors['text']}; border: 1px solid {colors['border']};")

    def switch_mode(self):
        if self.current_mode == "day":
            self.current_mode = "night"
            self.rtsp_url = self.config["camera"]["night"]["rtsp"]
            self.switch_button.setText("Switch to Day")
        else:
            self.current_mode = "day"
            self.rtsp_url = self.config["camera"]["day"]["rtsp"]
            self.switch_button.setText("Switch to Night")

        self.video_thread.update_rtsp(self.rtsp_url)
        self.apply_styles()

    def update_video(self, pixmap):
        self.video_label.setPixmap(pixmap.scaled(self.video_label.size(), QtCore.Qt.KeepAspectRatio))

    def update_elevation(self, value):
        self.elevation_edit.setText(str(value))
        self.send_serial(f"E{value}\n")

    def update_azimuth(self, value):
        self.azimuth_edit.setText(str(value))
        self.send_serial(f"A{value}\n")

    def update_distance(self):
        try:
            value = int(self.distance_edit.text())
            self.send_serial(f"D{value}\n")
        except ValueError:
            pass

    def update_elevation_from_edit(self):
        try:
            value = int(self.elevation_edit.text())
            self.elevation_slider.setValue(value)
            self.send_serial(f"E{value}\n")
        except ValueError:
            pass

    def update_azimuth_from_edit(self):
        try:
            value = int(self.azimuth_edit.text())
            self.azimuth_slider.setValue(value)
            self.send_serial(f"A{value}\n")
        except ValueError:
            pass

    def send_serial(self, command):
        self.serial.write(command.encode())

    def read_serial(self):
        while True:
            if self.serial.in_waiting > 0:
                data = self.serial.readline().decode().strip()
                # Assuming data format like "D:10 E:45 A:39"
                if data:
                    parts = data.split()
                    for part in parts:
                        if part.startswith("D:"):
                            self.distance_edit.setText(part[2:])
                        elif part.startswith("E:"):
                            value = int(part[2:])
                            self.elevation_edit.setText(str(value))
                            self.elevation_slider.setValue(value)
                        elif part.startswith("A:"):
                            value = int(part[2:])
                            self.azimuth_edit.setText(str(value))
                            self.azimuth_slider.setValue(value)
            time.sleep(0.1)

    def closeEvent(self, event):
        self.video_thread.stop()
        self.serial.close()
        event.accept()

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())