# GestureReceiver

基于5路柔性传感器的手势识别数据采集与识别系统

<p align="center">
  <img src="assets/logo.png" alt="Logo" width="200"/>
</p>

---


## 系统概述

GestureReceiver 是一个用于手势识别研究的数据采集上位机，包含：

1. **数据采集**: 通过串口接收5通道柔性传感器数据，实时可视化
2. **数据管理**: 带标签保存采集数据，支持手势类别扩展
3. **模型训练**: 内置 Random Forest / SVM 分类器训练流程
4. **实时识别**: 加载训练模型，实时预测手势类别

运行时ui界面效果：
<p align="center">
  <img src="assets/ui.png" alt="UI" width="1000"/>
</p>


## 硬件

- 5通道柔性传感器手套 (对应拇指/食指/中指/无名指/小指)
- 串口通信: 115200 波特率
- 数据格式: `v1,v2,v3,v4,v5` (浮点数，0.0~1.0 归一化)

## 环境

```bash
pip install PyQt5 scikit-learn numpy matplotlib joblib
```

## 使用

### 1. 运行上位机

```bash
python main.py
```

| 步骤 | 操作 |
|------|------|
| 1 | 选择可用串口，点击连接 |
| 2 | 输入手势标签 (如 "A", "OK", "1") |
| 3 | 执行手势，点击"保存数据" |
| 4 | (可选) 加载模型进行实时识别 |

### 2. 训练模型

```bash
cd ml/code
python train_rf.py      # Random Forest
python train_svm.py    # SVM
```

## 数据格式

```
保存文件: dataset/gesture_data_{label}.txt
格式: label,v1,v2,v3,v4,v5
示例: A,0.12,0.45,0.33,0.78,0.21
```

## 项目结构

```
├── main.py                 # 主程序入口
├── src/
│   ├── main_window.py    # 主窗口 (串口配置 + 数据监控)
│   ├── serial_comm.py    # 串口通信模块
│   ├── gesture_display.py # 手势图形显示组件
│   └── model_predictor.py # 模型预测模块
├── ml/
│   ├── code/
│   │   ├── train_rf.py   # Random Forest 训练
│   │   ├── train_svm.py  # SVM 训练
│   │   └── data_utils.py # 数据处理工具
│   └── models/          # 训练好的模型
├── dataset/             # 采集数据集
└── assets/             # 图片资源
```

## 支持的手势

- 字母: A - Z
- 数字: 1 - 10
- 其他: OK, CH, SH, ZH, NG

## 许可证
MIT