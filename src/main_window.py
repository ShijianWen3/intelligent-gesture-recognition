"""主窗口模块"""

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QComboBox, QPushButton, QProgressBar,
                               QGroupBox, QLineEdit, QFileDialog, QMessageBox)
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QFont
from .serial_comm import SerialThread, get_available_ports
from .gesture_display import GestureDisplayWidget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("手势数据接收上位机")
        self.setGeometry(100, 100, 1000, 650)
        self.serial_thread = None
        self.current_data = [0.0] * 5
        self.data_timer = QTimer()
        self.data_timer.timeout.connect(self.update_display)

        self.setup_ui()
        self.apply_styles()

    def setup_ui(self):
        """创建UI组件"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)

        # ===== 左侧面板 =====
        left_layout = QVBoxLayout()
        left_layout.setSpacing(15)

        # 串口配置组
        serial_group = QGroupBox("串口配置")
        serial_layout = QVBoxLayout()
        serial_layout.setSpacing(10)

        # 串口选择
        port_layout = QHBoxLayout()
        port_layout.addWidget(QLabel("串口:"))
        self.port_combo = QComboBox()
        self.refresh_ports()
        port_layout.addWidget(self.port_combo)
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.refresh_ports)
        port_layout.addWidget(self.refresh_btn)
        serial_layout.addLayout(port_layout)

        # 波特率选择
        baud_layout = QHBoxLayout()
        baud_layout.addWidget(QLabel("波特率:"))
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["9600", "115200", "57600", "38400"])
        self.baud_combo.setCurrentText("115200")
        baud_layout.addWidget(self.baud_combo)
        serial_layout.addLayout(baud_layout)

        # 连接按钮
        self.connect_btn = QPushButton("连接串口")
        self.connect_btn.setObjectName("connect_btn")
        self.connect_btn.clicked.connect(self.toggle_connection)
        serial_layout.addWidget(self.connect_btn)

        serial_group.setLayout(serial_layout)
        left_layout.addWidget(serial_group)

        # 数据监控组
        data_group = QGroupBox("实时数据监控")
        data_layout = QVBoxLayout()
        data_layout.setSpacing(8)

        finger_names = ["大拇指", "食指", "中指", "无名指", "小指"]
        self.progress_bars = []
        self.data_labels = []

        for name in finger_names:
            row_layout = QVBoxLayout()

            label_layout = QHBoxLayout()
            label = QLabel(name)
            value_label = QLabel("0.00")
            label_layout.addWidget(label)
            label_layout.addWidget(value_label)
            self.data_labels.append(value_label)

            progress = QProgressBar()
            progress.setRange(0, 100)
            progress.setValue(0)
            progress.setTextVisible(False)
            progress.setFixedHeight(15)
            row_layout.addLayout(label_layout)
            row_layout.addWidget(progress)

            self.progress_bars.append(progress)
            data_layout.addLayout(row_layout)

        data_group.setLayout(data_layout)
        left_layout.addWidget(data_group)

        # 数据保存组
        save_group = QGroupBox("数据保存")
        save_layout = QVBoxLayout()
        save_layout.setSpacing(10)

        # 标签输入
        label_layout = QHBoxLayout()
        label_layout.addWidget(QLabel("手势标签:"))
        self.label_input = QLineEdit()
        self.label_input.setPlaceholderText("例如: fist, open, peace")
        label_layout.addWidget(self.label_input)
        save_layout.addLayout(label_layout)

        # 文件路径
        file_layout = QHBoxLayout()
        file_layout.addWidget(QLabel("保存文件:"))
        self.file_input = QLineEdit()
        self.file_input.setText("../gesture_data.txt")
        file_layout.addWidget(self.file_input)
        self.browse_btn = QPushButton("浏览")
        self.browse_btn.clicked.connect(self.browse_file)
        file_layout.addWidget(self.browse_btn)
        save_layout.addLayout(file_layout)

        # 保存按钮
        self.save_btn = QPushButton("保存当前数据")
        self.save_btn.clicked.connect(self.save_data)
        save_layout.addWidget(self.save_btn)

        save_group.setLayout(save_layout)
        left_layout.addWidget(save_group)

        left_layout.addStretch()
        main_layout.addLayout(left_layout, 1)

        # ===== 右侧手势显示 =====
        self.gesture_display = GestureDisplayWidget()
        main_layout.addWidget(self.gesture_display, 1)

    def apply_styles(self):
        """应用深色主题样式"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1E1E2E;
            }
            QGroupBox {
                color: #CDD6F4;
                border: 1px solid #45475A;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                font-size: 16px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QLabel {
                color: #CDD6F4;
                font-size: 14px;
            }
            QComboBox, QLineEdit {
                background-color: #313244;
                color: #CDD6F4;
                border: 1px solid #45475A;
                border-radius: 5px;
                padding: 6px;
                font-size: 14px;
            }
            QComboBox:focus, QLineEdit:focus {
                border: 1px solid #89B4FA;
            }
            QComboBox::drop-down {
                border: none;
            }
            QPushButton {
                background-color: #45475A;
                color: #CDD6F4;
                border: none;
                border-radius: 6px;
                padding: 8px 15px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #585B70;
            }
            QPushButton:pressed {
                background-color: #313244;
            }
            QPushButton#connect_btn {
                background-color: #A6E3A1;
                color: #1E1E2E;
            }
            QPushButton#connect_btn:pressed {
                background-color: #94E2D5;
            }
            QProgressBar {
                background-color: #313244;
                border: none;
                border-radius: 7px;
            }
            QProgressBar::chunk {
                border-radius: 7px;
            }
        """)

        # 设置进度条颜色
        colors = ["#F38BA8", "#FAB387", "#F9E2AF", "#A6E3A1", "#89B4FA"]
        for i, progress in enumerate(self.progress_bars):
            progress.setStyleSheet(f"""
                QProgressBar {{
                    background-color: #313244;
                    border: none;
                    border-radius: 7px;
                }}
                QProgressBar::chunk {{
                    background-color: {colors[i]};
                    border-radius: 7px;
                }}
            """)

    def refresh_ports(self):
        """刷新串口列表"""
        self.port_combo.clear()
        ports = get_available_ports()
        if ports:
            for device, desc in ports:
                display_text = f"{device} - {desc}" if desc else device
                self.port_combo.addItem(display_text, device)
        else:
            self.port_combo.addItem("无可用串口", "")

    def toggle_connection(self):
        """连接/断开串口"""
        if self.serial_thread and self.serial_thread.running:
            # 断开
            self.serial_thread.disconnect()
            self.serial_thread = None
            self.connect_btn.setText("连接串口")
            self.connect_btn.setStyleSheet("""
                QPushButton#connect_btn {
                    background-color: #A6E3A1;
                    color: #1E1E2E;
                    border: none;
                    border-radius: 6px;
                    padding: 8px 15px;
                }
            """)
            self.data_timer.stop()
        else:
            # 连接
            port = self.port_combo.currentData()
            if not port:
                QMessageBox.warning(self, "警告", "请选择有效串口")
                return

            baud = int(self.baud_combo.currentText())
            self.serial_thread = SerialThread()

            if self.serial_thread.connect(port, baud):
                self.serial_thread.data_received.connect(self.on_data_received)
                self.serial_thread.start()
                self.connect_btn.setText("断开串口")
                self.connect_btn.setStyleSheet("""
                    QPushButton#connect_btn {
                        background-color: #F38BA8;
                        color: #1E1E2E;
                        border: none;
                        border-radius: 6px;
                        padding: 8px 15px;
                    }
                """)
                self.data_timer.start(100)
            else:
                QMessageBox.critical(self, "错误", "串口连接失败")

    def on_data_received(self, data: list):
        """接收到串口数据"""
        self.current_data = data

    def update_display(self):
        """更新显示"""
        for i, value in enumerate(self.current_data):
            # 更新进度条
            self.progress_bars[i].setValue(int(value * 100))
            # 更新数值标签
            self.data_labels[i].setText(f"{value:.2f}")

        # 更新手势显示
        self.gesture_display.set_gesture_data(self.current_data)

    def browse_file(self):
        """选择保存文件"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "选择保存文件", "", "Text Files (*.txt)"
        )
        if file_path:
            self.file_input.setText(file_path)

    def save_data(self):
        """保存数据到文件"""
        label = self.label_input.text().strip()
        if not label:
            QMessageBox.warning(self, "警告", "请输入手势标签")
            return

        file_path = self.file_input.text().strip()
        if not file_path:
            QMessageBox.warning(self, "警告", "请指定保存文件")
            return

        # 格式化数据行
        data_str = ",".join([f"{x:.4f}" for x in self.current_data])
        line = f"{label},{data_str}\n"

        try:
            with open(file_path, "a", encoding="utf-8") as f:
                f.write(line)
            QMessageBox.information(self, "成功", f"数据已保存到:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败: {e}")

    def closeEvent(self, event):
        """关闭窗口时清理"""
        if self.serial_thread:
            self.serial_thread.disconnect()
        event.accept()