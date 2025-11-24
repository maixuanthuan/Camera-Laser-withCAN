import serial
import time
from PyQt5.QtCore import QThread, pyqtSignal

class ReaderButtonSwitchCam(QThread):
    """
    Thread đọc dữ liệu ID từ RS485.
    Hỗ trợ 3 chế độ camera: AUTO (0), DAY (1), NIGHT (2)
    Và các nút điều khiển khác như zoom, pan, save, record.
    """

    # Các tín hiệu gửi về GUI
    camera_mode_changed = pyqtSignal(object)  # None=auto, True=day, False=night
    zoom_in_pressed = pyqtSignal()
    zoom_out_pressed = pyqtSignal()
    direction_pressed = pyqtSignal(str)
    save_pressed = pyqtSignal()
    record_pressed = pyqtSignal()

    def __init__(self, port="/dev/ttyUSB0", baudrate=9600):
        super().__init__()
        self.port = port
        self.baudrate = baudrate
        self.running = True
        self.serial_conn = None

        # Mapping ID → hành động
        self.id_map = {
            0: ("switch_camera", 0),  # Auto
            1: ("switch_camera", 1),  # Day
            2: ("switch_camera", 2),  # Night
            3: ("zoom_in", None),
            4: ("zoom_out", None),
            5: ("direction", "up"),
            6: ("direction", "down"),
            7: ("direction", "left"),
            8: ("direction", "right"),
            9: ("save", None),
            10: ("record", None),
        }
        
        # Thêm vào sau dòng self.id_map = {...}
        self.last_id = None
        self.last_id_time = 0
        self.hold_threshold = 0.3  # Nếu nhận cùng ID trong 300ms → coi như giữ

    # ============================================================
    # Main loop
    # ============================================================
    def run(self):
        """Kết nối và đọc dữ liệu RS485 liên tục."""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=0.1
            )
            print(f"[RS485] Đang đọc dữ liệu từ {self.port} @ {self.baudrate}bps")

            while self.running:
                try:
                    if self.serial_conn.in_waiting:
                        raw = self.serial_conn.readline().decode(errors="ignore").strip()
                        if not raw:
                            continue

                        # Dữ liệu có thể là "ID:3" hoặc chỉ "3"
                        if ":" in raw:
                            _, val = raw.split(":", 1)
                            raw = val.strip()

                        try:
                            button_id = int(raw)
                            self._handle_button_id(button_id)
                        except ValueError:
                            print(f"[RS485] Dữ liệu không hợp lệ: {raw}")
                    else:
                        time.sleep(0.05)

                except serial.SerialException as e:
                    print(f"[RS485] Lỗi serial: {e}")
                    time.sleep(1)

        except serial.SerialException as e:
            print(f"[RS485] Không thể mở cổng {self.port}: {e}")
        finally:
            self.cleanup()

    # ============================================================
    # ID handler
    # # ============================================================
    # def _handle_button_id(self, button_id):
    #     """Xử lý mã ID và phát tín hiệu tương ứng."""
    #     action = self.id_map.get(button_id)
    #     if not action:
    #         print(f"[RS485] ID không hợp lệ: {button_id}")
    #         return

    #     name, arg = action
    #     print(f"[RS485] Nhận ID={button_id} → {name}")

    #     if name == "switch_camera":
    #         self._handle_camera_mode(arg)
    #     elif name == "zoom_in":
    #         self.zoom_in_pressed.emit()
    #     elif name == "zoom_out":
    #         self.zoom_out_pressed.emit()
    #     elif name == "direction":
    #         self.direction_pressed.emit(arg)
    #     elif name == "save":
    #         self.save_pressed.emit()
    #     elif name == "record":
    #         self.record_pressed.emit()
    def _handle_button_id(self, button_id):
        """Xử lý mã ID, phát hiện giữ nút nếu nhận liên tục."""
        action = self.id_map.get(button_id)
        if not action:
            print(f"[RS485] ID không hợp lệ: {button_id}")
            return

        name, arg = action
        current_time = time.time()
        
        # Phát hiện giữ nút: nếu nhận cùng ID trong khoảng ngắn
        is_hold = (self.last_id == button_id and 
                current_time - self.last_id_time < self.hold_threshold)
        
        self.last_id = button_id
        self.last_id_time = current_time
        
        if not is_hold:
            print(f"[RS485] Nhận ID={button_id} → {name}")
        
        # Xử lý action
        if name == "switch_camera":
            self._handle_camera_mode(arg)
        elif name == "zoom_in":
            self.zoom_in_pressed.emit()
        elif name == "zoom_out":
            self.zoom_out_pressed.emit()
        elif name == "direction":
            self.direction_pressed.emit(arg)
        elif name == "save":
            if not is_hold:  # Chỉ emit khi nhấn lần đầu
                self.save_pressed.emit()
        elif name == "record":
            if not is_hold:
                self.record_pressed.emit()

    # ============================================================
    # Camera mode handler (Auto / Day / Night)
    # ============================================================
    def _handle_camera_mode(self, mode):
        """0 = Auto, 1 = Day, 2 = Night"""
        if mode == 0:
            print("[RS485] → Chuyển sang chế độ AUTO")
            self.camera_mode_changed.emit(None)
        elif mode == 1:
            print("[RS485] → Chuyển sang chế độ NGÀY")
            self.camera_mode_changed.emit(True)
        elif mode == 2:
            print("[RS485] → Chuyển sang chế độ ĐÊM")
            self.camera_mode_changed.emit(False)
        else:
            print(f"[RS485] Mode không hợp lệ: {mode}")

    # ============================================================
    # Cleanup
    # ============================================================
    def stop(self):
        """Dừng thread."""
        self.running = False
        self.cleanup()

    def cleanup(self):
        """Đóng serial connection."""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            print("[RS485] Đã đóng kết nối serial.")
