"""串口通信模块"""

import serial
import serial.tools.list_ports
from PyQt5.QtCore import QThread, pyqtSignal


class SerialThread(QThread):
    """串口通信线程"""
    data_received = pyqtSignal(list)  # 发射接收到的数据 [5个浮点数]

    def __init__(self):
        super().__init__()
        self.serial_port = None
        self.running = False

    def connect(self, port: str, baudrate: int = 115200) -> bool:
        """连接串口"""
        try:
            # 禁用 DTR/RTS 硬件流控，避免触发单片机复位
            self.serial_port = serial.Serial(
                port, baudrate, timeout=0.1,
                dsrdtr=False, rtscts=False
            )
            self.serial_port.dtr = False
            self.serial_port.rts = False
            self.running = True
            print(f"[DEBUG] 串口已打开: {port} @ {baudrate}")
            return True
        except Exception as e:
            print(f"串口连接失败: {e}")
            return False

    def disconnect(self):
        """断开串口"""
        self.running = False
        if self.serial_port and self.serial_port.is_open:
            # 保持 DTR/RTS 状态，避免触发单片机复位
            self.serial_port.dtr = False
            self.serial_port.rts = False
            self.serial_port.close()

    def run(self):
        """读取串口数据"""
        print("=== 线程已启动 ===")
        buffer = ""
        while self.running:
            if self.serial_port and self.serial_port.is_open:
                try:
                    in_waiting = self.serial_port.in_waiting
                    # print(f"[DEBUG] in_waiting={in_waiting}")
                    if in_waiting > 0:
                        data = self.serial_port.read(in_waiting)
                        # print(f"[DEBUG] 读取到 {len(data)} 字节: {data}")
                        if data:
                            buffer += data.decode('gbk', errors='ignore')
                            print(f"[DEBUG] buffer: {repr(buffer)}")
                            # 处理完整的数据帧
                            while '\n' in buffer:
                                line, buffer = buffer.split('\n', 1)
                                line = line.strip().strip('\r')
                                if line:
                                    values = self._parse_line(line)
                                    if values:
                                        print(f"解析成功: {values}")
                                        self.data_received.emit(values)
                                    else:
                                        print(f"解析失败: {line}")
                    else:
                        self.msleep(10)
                except Exception as e:
                    print(f"读取错误: {e}")
                    import traceback
                    traceback.print_exc()
            else:
                print("[DEBUG] 串口未打开")
                self.msleep(100)
        print("=== 线程结束 ===")

    def _parse_line(self, line: str):
        """
        解析数据行，支持两种格式:
        1. 电压值: "3.30,2.78,2.57,2.61,2.53\r\n"
        2. 归一化值: "NORM:1.0,0.5,0.5,0.6,0.5\r\n"
        """
        import re
        # 移除空格
        line = line.replace(" ", "")
        # 移除NORM:前缀（忽略大小写）
        line = re.sub(r'^NORM:', '', line, flags=re.IGNORECASE).strip()

        try:
            values = [float(x) for x in line.split(',')]
            if len(values) == 5:
                return values
        except ValueError:
            pass
        return None


def get_available_ports():
    """获取可用串口列表 (device, description)"""
    ports = serial.tools.list_ports.comports()
    return [(port.device, port.description) for port in ports]