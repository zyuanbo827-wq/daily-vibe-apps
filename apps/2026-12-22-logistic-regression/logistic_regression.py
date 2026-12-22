#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""教学版逻辑回归二分类器（零依赖，仅用 Python 标准库）。

包含：
- ``sigmoid`` 激活函数与数值稳定实现；
- ``LogisticRegression``：批量梯度下降（BGD）训练，支持截距与 L2 正则；
- 评估指标：``log_loss``、``accuracy_score``、``confusion_matrix``、
  ``roc_curve`` 与 ``roc_auc_score``（Mann-Whitney U 统计量）。

本实现面向教学，数据规模不大；未做内部特征标准化，使用前请自行缩放特征。
"""

from __future__ import annotations

import math
from typing import List, Sequence, Tuple

__all__ = [
    "sigmoid",
    "log_loss",
    "accuracy_score",
    "confusion_matrix",
    "roc_curve",
    "roc_auc_score",
    "LogisticRegression",
]


def sigmoid(z: float) -> float:
    """数值稳定的逻辑斯蒂函数 :math:`1/(1+e^{-z})`。"""
    if z >= 0:
        ez = math.exp(-z)
        return 1.0 / (1.0 + ez)
    ez = math.exp(z)
    return ez / (1.0 + ez)


def _validate(X: Sequence[Sequence[float]], y: Sequence[int]) -> Tuple[int, int]:
    """校验特征矩阵与标签，返回 ``(样本数, 特征数)``。"""
    if not isinstance(X, (list, tuple)) or len(X) == 0:
        raise ValueError("X must be a non-empty sequence of samples")
    n_features = len(X[0])
    if n_features == 0:
        raise ValueError("each sample must contain at least one feature")
    for row in X:
        if len(row) != n_features:
            raise ValueError("all samples must have the same number of features")
    if len(y) != len(X):
        raise ValueError("X and y must have the same length")
    for label in y:
        if label not in (0, 1):
            raise ValueError("binary labels must be 0 or 1")
    return len(X), n_features


def log_loss(y_true: Sequence[int], probs: Sequence[float],
             eps: float = 1e-15) -> float:
    """平均交叉熵（对数损失），概率做截断避免 ``log(0)``。"""
    if len(y_true) != len(probs):
        raise ValueError("y_true and probs must have the same length")
    total = 0.0
    for yi, pi in zip(y_true, probs):
        p = min(max(pi, eps), 1.0 - eps)
        total += -(yi * math.log(p) + (1 - yi) * math.log(1.0 - p))
    return total / len(y_true)


def accuracy_score(y_true: Sequence[int], y_pred: Sequence[int]) -> float:
    """分类准确率。"""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length")
    correct = sum(1 for a, b in zip(y_true, y_pred) if a == b)
    return correct / len(y_true)


def confusion_matrix(y_true: Sequence[int],
                     y_pred: Sequence[int]) -> List[List[int]]:
    """2x2 混淆矩阵，行是真实标签、列是预测标签：``[[TN,FP],[FN,TP]]``。"""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length")
    tn = fp = fn = tp = 0
    for yi, pi in zip(y_true, y_pred):
        if yi == 0 and pi == 0:
            tn += 1
        elif yi == 0 and pi == 1:
            fp += 1
        elif yi == 1 and pi == 0:
            fn += 1
        else:
            tp += 1
    return [[tn, fp], [fn, tp]]


def roc_auc_score(y_true: Sequence[int], probs: Sequence[float]) -> float:
    """ROC AUC，基于 Mann-Whitney U 统计量。

    等于“随机正样本分数高于随机负样本分数”的概率，相等记 0.5。
    """
    if len(y_true) != len(probs):
        raise ValueError("y_true and probs must have the same length")
    pos = [p for yi, p in zip(y_true, probs) if yi == 1]
    neg = [p for yi, p in zip(y_true, probs) if yi == 0]
    if not pos or not neg:
        raise ValueError("AUC requires both positive and negative samples")
    wins = 0.0
    for pp in pos:
        for np_ in neg:
            if pp > np_:
                wins += 1.0
            elif pp == np_:
                wins += 0.5
    return wins / (len(pos) * len(neg))


def roc_curve(y_true: Sequence[int],
              probs: Sequence[float]) -> Tuple[List[float], List[float], List[float]]:
    """枚举不同阈值，返回 ``(fpr, tpr, thresholds)``。"""
    if len(y_true) != len(probs):
        raise ValueError("y_true and probs must have the same length")
    n_pos = sum(1 for v in y_true if v == 1)
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        raise ValueError("ROC curve requires both positive and negative samples")
    # 阈值取全部唯一分数并按降序排列，首尾补 +inf 与 -inf 风格端点
    thresholds = sorted(set(probs), reverse=True)
    fpr: List[float] = [0.0]
    tpr: List[float] = [0.0]
    used: List[float] = []
    for th in thresholds:
        fp = tp = 0
        for yi, pi in zip(y_true, probs):
            pred = 1 if pi >= th else 0
            if pred == 1 and yi == 0:
                fp += 1
            elif pred == 1 and yi == 1:
                tp += 1
        fpr.append(fp / n_neg)
        tpr.append(tp / n_pos)
        used.append(th)
    return fpr, tpr, used


class LogisticRegression:
    """逻辑回归，批量梯度下降求解。

    参数:
        learning_rate: 学习率（固定步长）。
        max_iter: 最大迭代轮数（硬上限）。
        tol: 权重 L2 变化量小于该值即判定收敛。
        l2: L2 正则系数（岭惩罚），截距项不正则化。
        fit_intercept: 是否训练截距。
    """

    def __init__(self, learning_rate: float = 0.1, max_iter: int = 1000,
                 tol: float = 1e-6, l2: float = 0.0,
                 fit_intercept: bool = True) -> None:
        if learning_rate <= 0:
            raise ValueError("learning_rate must be positive")
        if max_iter <= 0:
            raise ValueError("max_iter must be positive")
        if l2 < 0:
            raise ValueError("l2 must be non-negative")
        self.learning_rate = learning_rate
        self.max_iter = max_iter
        self.tol = tol
        self.l2 = l2
        self.fit_intercept = fit_intercept
        self.weights: List[float] = []
        self.intercept_: float = 0.0
        self.n_iter_: int = 0
        self.loss_history_: List[float] = []

    def _design(self, X: Sequence[Sequence[float]]) -> List[List[float]]:
        """按需在首列追加常数 1 作为截距列。"""
        if self.fit_intercept:
            return [[1.0, *row] for row in X]
        return [list(row) for row in X]

    def fit(self, X: Sequence[Sequence[float]],
            y: Sequence[int]) -> "LogisticRegression":
        """拟合模型，返回自身。"""
        n, _ = _validate(X, y)
        Xd = self._design(X)
        d = len(Xd[0])
        w = [0.0] * d  # 零初始化；逻辑回归损失为凸函数
        self.loss_history_ = []

        for it in range(1, self.max_iter + 1):
            # 前向概率与本轮损失
            probs = [sigmoid(sum(wi * xi for wi, xi in zip(w, row))) for row in Xd]
            self.loss_history_.append(log_loss(y, probs))
            # 梯度：(1/n) X^T (p - y)，截距列不参与 L2
            grad = [0.0] * d
            for row, pi, yi in zip(Xd, probs, y):
                err = pi - yi
                for j in range(d):
                    grad[j] += err * row[j]
            for j in range(d):
                grad[j] /= n
                if self.l2 and not (self.fit_intercept and j == 0):
                    grad[j] += self.l2 * w[j]
            new_w = [w[j] - self.learning_rate * grad[j] for j in range(d)]
            delta = math.sqrt(sum((a - b) ** 2 for a, b in zip(new_w, w)))
            w = new_w
            if delta < self.tol:
                self.n_iter_ = it
                break
        else:
            self.n_iter_ = self.max_iter

        if self.fit_intercept:
            self.intercept_ = w[0]
            self.weights = w[1:]
        else:
            self.intercept_ = 0.0
            self.weights = w
        return self

    def decision_function(self, X: Sequence[Sequence[float]]) -> List[float]:
        """线性部分 :math:`w^T x + b`（未过 sigmoid）。"""
        if not self.weights and self.n_iter_ == 0:
            raise RuntimeError("model is not fitted yet; call fit first")
        out = []
        for row in X:
            if len(row) != len(self.weights):
                raise ValueError("feature dimension does not match training data")
            z = self.intercept_ + sum(wi * xi for wi, xi in zip(self.weights, row))
            out.append(z)
        return out

    def predict_proba(self, X: Sequence[Sequence[float]]) -> List[float]:
        """返回正类（标签 1）的概率。"""
        return [sigmoid(z) for z in self.decision_function(X)]

    def predict(self, X: Sequence[Sequence[float]],
                threshold: float = 0.5) -> List[int]:
        """按阈值（默认 0.5）输出 0/1 标签。"""
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("threshold must be within [0, 1]")
        return [1 if p >= threshold else 0 for p in self.predict_proba(X)]


def _demo() -> None:
    # 两个特征的线性可分数据
    X = [[0.0, 0.0], [0.5, 0.5], [1.0, 0.0], [0.0, 1.0],
         [5.0, 5.0], [5.5, 4.5], [6.0, 5.0], [4.5, 5.5]]
    y = [0, 0, 0, 0, 1, 1, 1, 1]
    model = LogisticRegression(learning_rate=0.3, max_iter=3000, l2=0.0).fit(X, y)
    probs = model.predict_proba(X)
    preds = model.predict(X)
    print("iterations:", model.n_iter_)
    print("weights:", [round(v, 4) for v in model.weights],
          "intercept:", round(model.intercept_, 4))
    print("predictions:", preds)
    print("accuracy:", accuracy_score(y, preds))
    print("confusion:", confusion_matrix(y, preds))
    print("log loss (first/last):",
          round(model.loss_history_[0], 4),
          round(model.loss_history_[-1], 6))
    print("AUC:", roc_auc_score(y, probs))
    fpr, tpr, _ = roc_curve(y, probs)
    print("ROC endpoints:", (fpr[0], tpr[0]), (fpr[-1], tpr[-1]))


if __name__ == "__main__":
    _demo()
