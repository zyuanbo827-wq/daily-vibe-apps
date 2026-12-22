# 逻辑回归二分类器（Logistic Regression）

零依赖、仅使用 Python 标准库实现的教学版逻辑回归。用批量梯度下降（BGD）拟合，
并自带一套二分类评估指标：对数损失、准确率、混淆矩阵、ROC 曲线与 ROC AUC。

## 功能

- 数值稳定的 `sigmoid`（按正负分支计算，避免 `exp` 溢出）；
- `LogisticRegression`
  - 批量梯度下降，固定学习率；
  - 可选截距 `fit_intercept`，可选 L2 正则（截距项不正则化）；
  - 记录每轮交叉熵 `loss_history_`、实际迭代轮数 `n_iter_`；
  - 收敛容差 `tol` 与最大轮数 `max_iter` 双重停止条件；
  - `predict_proba` 输出正类概率，`predict` 按阈值（默认 0.5）输出 0/1；
- 评估指标
  - `log_loss` 交叉熵（概率截断防止 `log(0)`）；
  - `accuracy_score`、`confusion_matrix`（`[[TN,FP],[FN,TP]]`）；
  - `roc_curve` 枚举阈值得到 FPR/TPR；
  - `roc_auc_score` 基于 Mann-Whitney U 统计量，相等分数记 0.5。

## 运行方式

在本目录下执行：

```powershell
# 演示
python logistic_regression.py

# 单元测试
python -m unittest test_logistic_regression -v
```

作为模块调用：

```python
from logistic_regression import LogisticRegression, roc_auc_score

X = [[0.0, 0.0], [1.0, 0.0], [5.0, 5.0], [6.0, 5.0]]
y = [0, 0, 1, 1]
model = LogisticRegression(learning_rate=0.3, max_iter=2000).fit(X, y)
print(model.predict(X))          # [0, 0, 1, 1]
print(roc_auc_score(y, model.predict_proba(X)))  # 1.0
```

## 实现要点

- 损失为交叉熵，对单样本梯度恰好是 `(p - y) * x`，全量取平均；
  逻辑回归损失为凸函数，权重零初始化即可；
- L2 正则在梯度上加 `l2 * w`，但跳过截距列，避免对偏置施加惩罚；
- 停止条件为权重向量 L2 变化量小于 `tol`，或达到 `max_iter` 硬上限；
- AUC 不依赖具体阈值，直接用秩统计：随机正样本分数高于随机负样本的概率，
  天然支持分数并列；
- 本实现不做内部特征标准化，特征量纲差异较大时请先自行缩放，
  否则固定学习率下可能收敛缓慢。

## 边界与说明

- 仅支持二分类，标签必须为 `0` / `1`；
- 完全线性可分且无正则时，权重会持续增大、不收敛到有限值，
  此时由 `max_iter` 终止，属正常现象，加入 L2 可抑制；
- 面向教学与小规模数据，未做稀疏矩阵与随机优化（SGD）。
