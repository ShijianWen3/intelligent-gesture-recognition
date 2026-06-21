# -*- coding: utf-8 -*-
"""模型预测模块"""
import joblib
import numpy as np
from typing import Tuple, List, Optional


class ModelPredictor:
    """手势识别模型预测器"""

    def __init__(self):
        self.model = None
        self.model_path = None
        self.classes_ = None

    def load_model(self, model_path: str) -> bool:
        """
        加载模型文件

        Args:
            model_path: 模型文件路径 (.joblib)

        Returns:
            bool: 是否加载成功
        """
        try:
            self.model = joblib.load(model_path)
            self.model_path = model_path

            # 获取类别列表
            if hasattr(self.model, 'classes_'):
                self.classes_ = self.model.classes_
            elif hasattr(self.model, 'named_steps') and 'svc' in self.model.named_steps:
                # SVM Pipeline
                self.classes_ = self.model.named_steps['svc'].classes_
            else:
                self.classes_ = None

            return True
        except Exception as e:
            print(f"模型加载失败: {e}")
            return False

    def is_loaded(self) -> bool:
        """检查模型是否已加载"""
        return self.model is not None

    def predict(self, data: List[float]) -> Tuple[Optional[str], Optional[List[Tuple[str, float]]]]:
        """
        对手势数据进行预测

        Args:
            data: 5维手势数据 [v1, v2, v3, v4, v5]

        Returns:
            (预测类别, 置信度前5的类别列表)
            置信度列表格式: [(类别名, 置信度), ...]
        """
        if not self.is_loaded():
            return None, None

        try:
            # 转换为numpy数组并reshape为 (1, 5)
            features = np.array(data).reshape(1, -1)

            # 预测类别
            predicted_label = self.model.predict(features)[0]

            # 获取预测概率
            if hasattr(self.model, 'predict_proba'):
                proba = self.model.predict_proba(features)[0]
            elif hasattr(self.model, 'named_steps') and 'svc' in self.model.named_steps:
                # SVM Pipeline
                proba = self.model.predict_proba(features)[0]
            else:
                # 如果模型不支持概率预测，返回None
                return predicted_label, None

            # 获取置信度前5的类别
            if self.classes_ is not None and proba is not None:
                # 创建 (类别, 置信度) 对
                class_proba = list(zip(self.classes_, proba))
                # 按置信度降序排序
                class_proba.sort(key=lambda x: x[1], reverse=True)
                # 取前5
                top5 = class_proba[:5]

                return predicted_label, top5
            else:
                return predicted_label, None

        except Exception as e:
            print(f"预测失败: {e}")
            return None, None

    def get_model_info(self) -> str:
        """获取模型信息"""
        if not self.is_loaded():
            return "未加载模型"

        model_type = type(self.model).__name__
        num_classes = len(self.classes_) if self.classes_ is not None else "未知"

        return f"{model_type} ({num_classes} 类)"
