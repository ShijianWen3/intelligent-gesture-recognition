#!/usr/bin/env python3
"""
Qt手势数据接收上位机
通过串口接收5路手套传感器数据，实时显示并保存为训练数据集
"""

import os
os.environ.setdefault('QT_AUTO_SCREEN_SCALE_FACTOR', '1')

import ctypes
# 强制启用DPI感知（必须放在PyQt5导入之前）
ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE

import sys
from PyQt5.QtWidgets import QApplication
from src.main_window import MainWindow
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
# 设置DPI策略
if hasattr(Qt, 'AA_EnableHighDpiScaling'):
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("GestureReceiver")
    app.setWindowIcon(QIcon('assets/logo.png'))

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()