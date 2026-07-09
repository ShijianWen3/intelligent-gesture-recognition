# GestureReceiver

<p align="center">
  <img src="assets/logo.png" alt="Logo" width="160"/>
</p>

<p align="center">
  基于 5 路柔性传感器的手势识别数据采集与识别上位机<br/>
  <em>A PyQt5-based host application for collecting and recognizing gestures via a 5-channel flex-sensor glove.</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/PyQt5-GUI-green?logo=qt&logoColor=white" alt="PyQt5"/>
  <img src="https://img.shields.io/badge/scikit--learn-ML-orange?logo=scikitlearn&logoColor=white" alt="scikit-learn"/>
  <img src="https://img.shields.io/badge/License-MIT-yellow" alt="License"/>
</p>

---

## 📖 目录

- [✨ 项目简介](#-项目简介)
- [🖼️ 运行界面](#️-运行界面)
- [🎯 核心功能](#-核心功能)
- [🛠️ 硬件要求](#️-硬件要求)
- [💻 软件环境](#-软件环境)
- [🚀 快速开始](#-快速开始)
- [📦 数据格式](#-数据格式)
- [🧠 模型训练](#-模型训练)
- [📁 项目结构](#-项目结构)
- [✋ 支持手势](#-支持手势)
- [❓ 常见问题](#-常见问题)
- [📄 许可证](#-许可证)

---

## ✨ 项目简介

**GestureReceiver** 是一款面向手势识别研究的桌面端数据采集与实时识别上位机。通过串口接收来自 5 通道柔性传感器手套的数据，提供**采集 → 标注 → 训练 → 识别**的完整工作流，可作为机器学习/深度学习手势识别研究的快速实验平台。

## 🖼️ 运行界面

<p align="center">
  <img src="assets/ui.png" alt="UI Preview" width="900"/>
</p>

## 🎯 核心功能

| 模块 | 描述 |
|------|------|
| 🔌 **串口通信** | 自动扫描可用串口，支持波特率配置 (默认 `115200`) 与自动重连 |
| 📊 **实时监控** | 5 路传感器数据以进度条 + 数值形式实时刷新 (100ms) |
| ✋ **手势可视化** | 动态手部图形展示 5 指弯曲状态 |
| 💾 **数据采集** | 自定义手势标签，一键保存为标准化数据集 |
| 🤖 **模型训练** | 内置 **Random Forest** 与 **SVM** 两种分类器训练流程 |
| 🎯 **实时识别** | 加载训练模型，对实时数据进行手势预测 |

## 🛠️ 硬件要求

- **传感器手套**：5 通道柔性传感器 (拇指 / 食指 / 中指 / 无名指 / 小指)
- **通信方式**：串口 (USB 转串口 / 蓝牙串口均可)
- **数据格式**：`v1,v2,v3,v4,v5` (浮点数，范围 `0.0 ~ 1.0`，逗号分隔，回车结尾)

## 💻 软件环境

- **操作系统**：Windows 10/11 (主平台) · Linux · macOS
- **Python 版本**：3.8 及以上

### 安装依赖

```bash
pip install PyQt5 scikit-learn numpy matplotlib joblib pyserial
```

## 🚀 快速开始

### 1️⃣ 启动上位机

```bash
python main.py
```

### 2️⃣ 数据采集流程

| 步骤 | 操作 |
|:----:|------|
| 1 | 在串口下拉框中选择可用端口，点击 **连接** |
| 2 | 在标签输入框中输入手势名称 (如 `A`、`OK`、`1`) |
| 3 | 做出对应手势，待数据稳定后点击 **保存数据** |
| 4 | 重复 2-3 步，采集多组不同手势的样本 |
| 5 | 点击 **加载模型**，选择已训练好的模型进行实时识别 |

> 💡 **小贴士**：每种手势建议采集 **50 组以上**样本以获得更好的识别效果。

## 📦 数据格式

采集的数据按手势标签分类保存：

```
保存路径: dataset/gesture_data_{label}.txt
行格式:   label,v1,v2,v3,v4,v5
示例:     A,0.12,0.45,0.33,0.78,0.21
```

示例文件内容：

```txt
A,0.12,0.45,0.33,0.78,0.21
A,0.15,0.48,0.36,0.80,0.23
B,0.65,0.22,0.18,0.45,0.30
...
```

## 🧠 模型训练

进入机器学习模块目录并运行训练脚本：

```bash
cd ml/code
python train_rf.py      # Random Forest 分类器
python train_svm.py     # SVM 分类器
```

训练完成后，模型将保存到 `ml/models/` 目录，可在上位机中加载使用。

## 📁 项目结构

```
host-new/
├── main.py                  # 🚀 程序入口
├── README.md                # 📖 项目说明
├── SPEC.md                  # 📐 规格文档
├── src/                     # 🧩 核心源码
│   ├── main_window.py       #   主窗口 (串口配置 + 数据监控)
│   ├── serial_comm.py       #   串口通信模块
│   ├── gesture_display.py   #   手势图形显示组件
│   └── model_predictor.py   #   模型预测模块
├── ml/                      # 🤖 机器学习模块
│   ├── code/
│   │   ├── data_utils.py    #   数据处理工具
│   │   ├── train_rf.py      #   Random Forest 训练脚本
│   │   └── train_svm.py     #   SVM 训练脚本
│   └── models/              #   训练好的模型文件
├── dataset/                 # 📊 采集的数据集
└── assets/                  # 🎨 静态资源 (logo / 截图)
```

## ✋ 支持手势

- **英文字母**：`A` ~ `Z`
- **数字**：`1` ~ `10`
- **常用缩写**：`OK`、`CH`、`SH`、`ZH`、`NG`

> 支持完全自定义手势类别，只需在采集时输入对应标签即可。

## ❓ 常见问题

<details>
<summary><b>Q: 串口连接失败怎么办？</b></summary>

1. 检查 USB 转串口驱动是否安装 (CH340 / CP2102 等)
2. 确认设备管理器中串口未被其他程序占用
3. 在上位机下拉框中选择正确的 COM 端口
4. 尝试降低波特率或更换 USB 接口
</details>

<details>
<summary><b>Q: 训练模型时提示数据集为空？</b></summary>

请先通过上位机采集数据，并确保 `dataset/` 目录下存在符合格式要求的 `.txt` 文件 (每行 `label,v1,v2,v3,v4,v5`)。
</details>

<details>
<summary><b>Q: 识别准确率较低怎么办？</b></summary>

- 增加每种手势的样本数量 (建议 ≥ 50)
- 保持采集手势动作的一致性
- 尝试切换不同的分类器 (RF / SVM)
- 检查传感器是否佩戴过松导致数据漂移
</details>

<details>
<summary><b>Q: 可以在 Linux/macOS 上运行吗？</b></summary>

可以。但 `main.py` 中的 `ctypes.windll.shcore.SetProcessDpiAwareness` 仅适用于 Windows，Linux/macOS 上启动前请注释该行。
</details>

## 📄 许可证

本项目基于 [MIT](LICENSE) 许可证开源。

---

<p align="center">
  Made with ❤️ for Gesture Recognition Research
</p>
