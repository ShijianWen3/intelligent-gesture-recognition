"""主窗口模块"""

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QComboBox, QPushButton, QProgressBar,
                               QGroupBox, QLineEdit, QFileDialog, QMessageBox,
                               QFrame, QScrollArea, QCheckBox, QSplitter,
                               QSizePolicy, QSpinBox)
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QFont
from .serial_comm import SerialThread, get_available_ports
from .gesture_display import GestureDisplayWidget
from .model_predictor import ModelPredictor


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("手势数据接收上位机")
        self.setGeometry(100, 100, 1400, 600)
        self.serial_thread = None
        self.current_data = [0.0] * 5
        self.data_timer = QTimer()
        self.data_timer.timeout.connect(self.update_display)

        # 模型预测器
        self.predictor = ModelPredictor()

        # 连续采集相关变量
        self.continuous_collecting = False
        self.collect_count = 0
        self.target_count = 500
        self.collected_data = []

        self.setup_ui()
        self.apply_styles()

    def setup_ui(self):
        """创建UI组件"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        central_widget.setLayout(main_layout)

        # 使用 QSplitter 严格控制左/中/右三栏的宽度比例为 1:1:1
        # （普通 QHBoxLayout 的 stretch 因子只分配"剩余空间"，
        #  会被子控件的 sizeHint/最小宽度挤占，导致比例失真）
        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.setChildrenCollapsible(False)
        self.main_splitter.setHandleWidth(2)
        main_layout.addWidget(self.main_splitter)

        # ===== 左侧面板 =====
        left_layout = QVBoxLayout()
        left_layout.setSpacing(12)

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
        self.file_input.setText("./dataset/test/gesture_data.txt")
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

        # 连续采集数据组
        continuous_group = QGroupBox("连续采集数据")
        continuous_layout = QVBoxLayout()
        continuous_layout.setSpacing(10)

        # 采集次数设置
        count_layout = QHBoxLayout()
        count_layout.addWidget(QLabel("采集次数:"))
        self.collect_count_spin = QSpinBox()
        self.collect_count_spin.setRange(10, 10000)
        self.collect_count_spin.setValue(500)
        self.collect_count_spin.setToolTip("每次采集的数据点数量")
        count_layout.addWidget(self.collect_count_spin)
        continuous_layout.addLayout(count_layout)

        # 采集进度显示
        self.collect_progress = QProgressBar()
        self.collect_progress.setRange(0, 500)
        self.collect_progress.setValue(0)
        self.collect_progress.setTextVisible(True)
        self.collect_progress.setFormat("%v / %m")
        continuous_layout.addWidget(self.collect_progress)

        # 开始/停止按钮
        self.continuous_btn = QPushButton("开始连续采集")
        self.continuous_btn.setObjectName("continuous_btn")
        self.continuous_btn.clicked.connect(self.toggle_continuous_collect)
        continuous_layout.addWidget(self.continuous_btn)

        continuous_group.setLayout(continuous_layout)
        left_layout.addWidget(continuous_group)

        left_layout.addStretch()

        # 左侧栏容器：不再限制最大宽度，交给 splitter 严格控制比例
        left_widget = QWidget()
        left_widget.setLayout(left_layout)
        left_widget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.main_splitter.addWidget(left_widget)

        # ===== 中间手势显示 =====
        self.gesture_display = GestureDisplayWidget()
        self.gesture_display.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.main_splitter.addWidget(self.gesture_display)

        # ===== 右侧模型识别面板 =====
        right_layout = QVBoxLayout()
        right_layout.setSpacing(15)

        # 模型加载组
        model_group = QGroupBox("模型识别")
        model_layout = QVBoxLayout()
        model_layout.setSpacing(10)

        # 模型文件选择
        model_file_layout = QHBoxLayout()
        model_file_layout.addWidget(QLabel("模型文件:"))
        self.model_input = QLineEdit()
        self.model_input.setPlaceholderText("选择 .joblib 模型文件")
        self.model_input.setReadOnly(True)
        model_file_layout.addWidget(self.model_input)
        self.browse_model_btn = QPushButton("浏览")
        self.browse_model_btn.clicked.connect(self.browse_model)
        model_file_layout.addWidget(self.browse_model_btn)
        model_layout.addLayout(model_file_layout)

        # 加载模型按钮
        self.load_model_btn = QPushButton("加载模型")
        self.load_model_btn.setObjectName("load_model_btn")
        self.load_model_btn.clicked.connect(self.load_model)
        model_layout.addWidget(self.load_model_btn)

        # 模型状态
        self.model_status_label = QLabel("状态: 未加载")
        self.model_status_label.setStyleSheet("color: #F38BA8; font-weight: bold;")
        model_layout.addWidget(self.model_status_label)

        model_group.setLayout(model_layout)
        right_layout.addWidget(model_group)

        # 识别结果组
        result_group = QGroupBox("识别结果 (Top 5)")
        result_layout = QVBoxLayout()
        result_layout.setSpacing(4)

        # 创建5个结果显示标签
        self.result_labels = []
        self.result_frames = []

        for i in range(5):
            # 创建框架
            frame = QFrame()
            frame.setStyleSheet("""
                QFrame {
                    background-color: #313244;
                    border-radius: 6px;
                    padding: 3px;
                }
            """)
            frame_layout = QHBoxLayout()
            frame_layout.setContentsMargins(8, 5, 8, 5)

            # 排名标签
            rank_label = QLabel(f"#{i+1}")
            rank_label.setStyleSheet("color: #6C7086; font-weight: bold; font-size: 14px;")
            rank_label.setFixedWidth(25)
            frame_layout.addWidget(rank_label)

            # 类别标签
            class_label = QLabel("-")
            class_label.setStyleSheet("color: #CDD6F4; font-size: 13px; font-weight: bold;")
            class_label.setAlignment(Qt.AlignCenter)
            frame_layout.addWidget(class_label, 1)

            # 置信度标签
            conf_label = QLabel("-")
            conf_label.setStyleSheet("color: #89B4FA; font-size: 12px;")
            conf_label.setFixedWidth(65)
            conf_label.setAlignment(Qt.AlignRight)
            frame_layout.addWidget(conf_label)

            frame.setLayout(frame_layout)
            result_layout.addWidget(frame)

            self.result_labels.append((class_label, conf_label))
            self.result_frames.append(frame)

        result_group.setLayout(result_layout)
        right_layout.addWidget(result_group)

        # 预测按钮（手动触发）
        self.predict_btn = QPushButton("识别当前手势")
        self.predict_btn.setObjectName("predict_btn")
        self.predict_btn.clicked.connect(self.predict_current)
        self.predict_btn.setEnabled(False)
        right_layout.addWidget(self.predict_btn)

        # 自动识别复选框
        self.auto_predict_checkbox = QCheckBox("实时自动识别")
        self.auto_predict_checkbox.setChecked(True)
        self.auto_predict_checkbox.setStyleSheet("color: #CDD6F4; font-size: 14px;")
        right_layout.addWidget(self.auto_predict_checkbox)

        right_layout.addStretch()

        # 手动测试组
        test_group = QGroupBox("手动测试")
        test_layout = QVBoxLayout()
        test_layout.setSpacing(8)

        # 5个数据输入框
        self.test_inputs = []
        finger_names = ["大拇指", "食指", "中指", "无名指", "小指"]
        for i, name in enumerate(finger_names):
            input_layout = QHBoxLayout()
            label = QLabel(name)
            label.setFixedWidth(50)
            input_layout.addWidget(label)

            input_edit = QLineEdit()
            input_edit.setPlaceholderText("0.0-1.0")
            input_edit.setText("0.5")
            input_layout.addWidget(input_edit)

            test_layout.addLayout(input_layout)
            self.test_inputs.append(input_edit)

        # 测试按钮
        self.test_btn = QPushButton("测试识别")
        self.test_btn.setObjectName("test_btn")
        self.test_btn.clicked.connect(self.test_manual_data)
        test_layout.addWidget(self.test_btn)

        test_group.setLayout(test_layout)
        right_layout.addWidget(test_group)

        right_layout.addStretch()

        right_widget = QWidget()
        right_widget.setLayout(right_layout)
        right_widget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.main_splitter.addWidget(right_widget)

        # 严格设置左/中/右三栏初始宽度比例为 1:1:1
        self.main_splitter.setSizes([1000, 1000, 1000])
        # 三栏使用相同的拉伸因子，窗口缩放时继续保持 1:1:1
        self.main_splitter.setStretchFactor(0, 1)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setStretchFactor(2, 1)

    def apply_styles(self):
        """应用深色主题样式"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1E1E2E;
            }
            QGroupBox {
                color: #CDD6F4;
                border: 1px solid #45475A;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 6px;
                font-size: 13px;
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
            QPushButton#load_model_btn {
                background-color: #89B4FA;
                color: #1E1E2E;
            }
            QPushButton#load_model_btn:pressed {
                background-color: #74C7EC;
            }
            QPushButton#predict_btn {
                background-color: #FAB387;
                color: #1E1E2E;
            }
            QPushButton#predict_btn:pressed {
                background-color: #F9E2AF;
            }
            QPushButton#predict_btn:disabled {
                background-color: #45475A;
                color: #6C7086;
            }
            QPushButton#test_btn {
                background-color: #CBA6F7;
                color: #1E1E2E;
            }
            QPushButton#test_btn:pressed {
                background-color: #F5C2E7;
            }
            QPushButton#continuous_btn {
                background-color: #F9E2AF;
                color: #1E1E2E;
            }
            QPushButton#continuous_btn:pressed {
                background-color: #FAB387;
            }
            QSpinBox {
                background-color: #313244;
                color: #CDD6F4;
                border: 1px solid #45475A;
                border-radius: 5px;
                padding: 6px;
                font-size: 14px;
            }
            QSpinBox:focus {
                border: 1px solid #89B4FA;
            }
            QProgressBar {
                background-color: #313244;
                border: none;
                border-radius: 7px;
            }
            QProgressBar::chunk {
                border-radius: 7px;
            }
            QProgressBar {
                color: #CDD6F4;
            }
            QCheckBox {
                color: #CDD6F4;
                font-size: 14px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
            QCheckBox::indicator:unchecked {
                background-color: #313244;
                border: 2px solid #45475A;
                border-radius: 4px;
            }
            QCheckBox::indicator:checked {
                background-color: #A6E3A1;
                border: 2px solid #A6E3A1;
                border-radius: 4px;
            }
            QSplitter::handle {
                background-color: #313244;
            }
            QSplitter::handle:hover {
                background-color: #585B70;
            }
            QSplitter::handle:pressed {
                background-color: #89B4FA;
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

        # 连续采集模式：自动保存数据
        if self.continuous_collecting:
            self.collected_data.append(self.current_data.copy())
            self.collect_count += 1
            self.collect_progress.setValue(self.collect_count)

            if self.collect_count >= self.target_count:
                # 采集完成，保存数据
                self.save_collected_data()
                self.stop_continuous_collect()
                QMessageBox.information(self, "完成", f"连续采集完成！\n已采集 {self.collect_count} 条数据")
                return

        # 自动识别
        if self.auto_predict_checkbox.isChecked() and self.predictor.is_loaded():
            self.predict_current()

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

    def browse_model(self):
        """选择模型文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择模型文件", "", "Joblib Files (*.joblib);;All Files (*)"
        )
        if file_path:
            self.model_input.setText(file_path)

    def load_model(self):
        """加载模型"""
        model_path = self.model_input.text().strip()
        if not model_path:
            QMessageBox.warning(self, "警告", "请先选择模型文件")
            return

        if self.predictor.load_model(model_path):
            self.model_status_label.setText(f"状态: 已加载 - {self.predictor.get_model_info()}")
            self.model_status_label.setStyleSheet("color: #A6E3A1; font-weight: bold;")
            self.predict_btn.setEnabled(True)
            QMessageBox.information(self, "成功", f"模型加载成功\n{self.predictor.get_model_info()}")
        else:
            self.model_status_label.setText("状态: 加载失败")
            self.model_status_label.setStyleSheet("color: #F38BA8; font-weight: bold;")
            self.predict_btn.setEnabled(False)
            QMessageBox.critical(self, "错误", "模型加载失败，请检查文件格式")

    def predict_current(self):
        """预测当前手势"""
        if not self.predictor.is_loaded():
            return

        predicted_label, top5 = self.predictor.predict(self.current_data)

        if top5 is None:
            # 模型不支持概率预测
            for class_label, conf_label in self.result_labels:
                class_label.setText("-")
                conf_label.setText("-")
            return

        # 更新显示
        for i, (class_label, conf_label) in enumerate(self.result_labels):
            if i < len(top5):
                label, confidence = top5[i]
                class_label.setText(str(label))
                conf_label.setText(f"{confidence*100:.1f}%")

                # 强调第一个（置信度最高）
                if i == 0:
                    self.result_frames[i].setStyleSheet("""
                        QFrame {
                            background-color: #45475A;
                            border: 2px solid #A6E3A1;
                            border-radius: 6px;
                            padding: 3px;
                        }
                    """)
                    class_label.setStyleSheet("color: #A6E3A1; font-size: 15px; font-weight: bold;")
                    conf_label.setStyleSheet("color: #A6E3A1; font-size: 13px; font-weight: bold;")
                else:
                    self.result_frames[i].setStyleSheet("""
                        QFrame {
                            background-color: #313244;
                            border-radius: 6px;
                            padding: 3px;
                        }
                    """)
                    class_label.setStyleSheet("color: #CDD6F4; font-size: 13px; font-weight: bold;")
                    conf_label.setStyleSheet("color: #89B4FA; font-size: 12px;")
            else:
                class_label.setText("-")
                conf_label.setText("-")
                self.result_frames[i].setStyleSheet("""
                    QFrame {
                        background-color: #313244;
                        border-radius: 8px;
                        padding: 5px;
                    }
                """)
                class_label.setStyleSheet("color: #CDD6F4; font-size: 15px; font-weight: bold;")
                conf_label.setStyleSheet("color: #89B4FA; font-size: 14px;")

    def test_manual_data(self):
        """使用手动输入的数据进行测试"""
        if not self.predictor.is_loaded():
            QMessageBox.warning(self, "警告", "请先加载模型")
            return

        # 读取输入数据
        try:
            test_data = []
            for input_edit in self.test_inputs:
                value = float(input_edit.text())
                # 限制范围在 0.0-1.0
                value = max(0.0, min(1.0, value))
                test_data.append(value)

            # 更新当前数据（用于显示）
            self.current_data = test_data

            # 更新进度条和数值显示
            for i, value in enumerate(test_data):
                self.progress_bars[i].setValue(int(value * 100))
                self.data_labels[i].setText(f"{value:.2f}")

            # 更新手势显示
            self.gesture_display.set_gesture_data(test_data)

            # 进行预测
            predicted_label, top5 = self.predictor.predict(test_data)

            if top5 is None:
                QMessageBox.warning(self, "警告", "模型不支持概率预测")
                return

            # 更新显示
            for i, (class_label, conf_label) in enumerate(self.result_labels):
                if i < len(top5):
                    label, confidence = top5[i]
                    class_label.setText(str(label))
                    conf_label.setText(f"{confidence*100:.1f}%")

                    # 强调第一个（置信度最高）
                    if i == 0:
                        self.result_frames[i].setStyleSheet("""
                            QFrame {
                                background-color: #45475A;
                                border: 2px solid #A6E3A1;
                                border-radius: 6px;
                                padding: 3px;
                            }
                        """)
                        class_label.setStyleSheet("color: #A6E3A1; font-size: 15px; font-weight: bold;")
                        conf_label.setStyleSheet("color: #A6E3A1; font-size: 13px; font-weight: bold;")
                    else:
                        self.result_frames[i].setStyleSheet("""
                            QFrame {
                                background-color: #313244;
                                border-radius: 6px;
                                padding: 3px;
                            }
                        """)
                        class_label.setStyleSheet("color: #CDD6F4; font-size: 13px; font-weight: bold;")
                        conf_label.setStyleSheet("color: #89B4FA; font-size: 12px;")
                else:
                    class_label.setText("-")
                    conf_label.setText("-")

        except ValueError as e:
            QMessageBox.warning(self, "警告", "请输入有效的数值 (0.0-1.0)")

    def closeEvent(self, event):
        """关闭窗口时清理"""
        if self.serial_thread:
            self.serial_thread.disconnect()
        if self.continuous_collecting:
            self.stop_continuous_collect()
        event.accept()

    def toggle_continuous_collect(self):
        """切换连续采集状态"""
        if self.continuous_collecting:
            self.stop_continuous_collect()
        else:
            self.start_continuous_collect()

    def start_continuous_collect(self):
        """开始连续采集"""
        label = self.label_input.text().strip()
        if not label:
            QMessageBox.warning(self, "警告", "请先输入手势标签")
            return

        file_path = self.file_input.text().strip()
        if not file_path:
            QMessageBox.warning(self, "警告", "请先指定保存文件")
            return

        self.target_count = self.collect_count_spin.value()
        self.collected_data = []
        self.collect_count = 0
        self.continuous_collecting = True

        self.collect_progress.setRange(0, self.target_count)
        self.collect_progress.setValue(0)

        self.continuous_btn.setText("停止采集")
        self.continuous_btn.setStyleSheet("""
            QPushButton#continuous_btn {
                background-color: #F38BA8;
                color: #1E1E2E;
                border: none;
                border-radius: 6px;
                padding: 8px 15px;
            }
        """)

    def stop_continuous_collect(self):
        """停止连续采集"""
        self.continuous_collecting = False
        self.continuous_btn.setText("开始连续采集")
        self.continuous_btn.setStyleSheet("""
            QPushButton#continuous_btn {
                background-color: #F9E2AF;
                color: #1E1E2E;
                border: none;
                border-radius: 6px;
                padding: 8px 15px;
            }
        """)

    def save_collected_data(self):
        """保存采集的数据"""
        if not self.collected_data:
            return

        label = self.label_input.text().strip()
        file_path = self.file_input.text().strip()

        try:
            with open(file_path, "a", encoding="utf-8") as f:
                for data in self.collected_data:
                    data_str = ",".join([f"{x:.4f}" for x in data])
                    f.write(f"{label},{data_str}\n")
            QMessageBox.information(self, "成功", f"已保存 {len(self.collected_data)} 条数据到:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败: {e}")