#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""logistic_regression 的单元测试（零依赖，标准库 unittest）。"""

import math
import unittest

from logistic_regression import (
    LogisticRegression,
    accuracy_score,
    confusion_matrix,
    log_loss,
    roc_auc_score,
    roc_curve,
    sigmoid,
)


class SigmoidTest(unittest.TestCase):
    def test_half_at_zero(self):
        self.assertEqual(sigmoid(0), 0.5)

    def test_tails(self):
        self.assertGreater(sigmoid(50), 0.999999)
        self.assertLess(sigmoid(-50), 0.000001)

    def test_symmetry(self):
        for z in (-3.0, -1.0, 0.7, 4.2):
            self.assertAlmostEqual(sigmoid(z) + sigmoid(-z), 1.0, places=12)

    def test_matches_direct_formula(self):
        z = 1.25
        expected = 1.0 / (1.0 + math.exp(-z))
        self.assertAlmostEqual(sigmoid(z), expected, places=12)


class ValidationTest(unittest.TestCase):
    def setUp(self):
        self.model = LogisticRegression()

    def test_empty_x(self):
        with self.assertRaises(ValueError):
            self.model.fit([], [])

    def test_zero_feature(self):
        with self.assertRaises(ValueError):
            self.model.fit([[], []], [0, 1])

    def test_ragged_rows(self):
        with self.assertRaises(ValueError):
            self.model.fit([[1.0, 2.0], [1.0]], [0, 1])

    def test_length_mismatch(self):
        with self.assertRaises(ValueError):
            self.model.fit([[1.0], [2.0]], [0])

    def test_non_binary_label(self):
        with self.assertRaises(ValueError):
            self.model.fit([[1.0], [2.0]], [0, 2])

    def test_predict_before_fit(self):
        with self.assertRaises(RuntimeError):
            self.model.decision_function([[1.0]])

    def test_predict_dimension_mismatch(self):
        self.model.fit([[1.0], [2.0]], [0, 1])
        with self.assertRaises(ValueError):
            self.model.predict_proba([[1.0, 2.0]])

    def test_threshold_out_of_range(self):
        self.model.fit([[1.0], [2.0]], [0, 1])
        with self.assertRaises(ValueError):
            self.model.predict([[1.0]], threshold=1.2)

    def test_bad_constructor_args(self):
        with self.assertRaises(ValueError):
            LogisticRegression(learning_rate=0)
        with self.assertRaises(ValueError):
            LogisticRegression(max_iter=0)
        with self.assertRaises(ValueError):
            LogisticRegression(l2=-1.0)


class ModelFitTest(unittest.TestCase):
    def test_1d_separable(self):
        X = [[0.0], [1.0], [2.0], [3.0]]
        y = [0, 0, 1, 1]
        model = LogisticRegression(learning_rate=0.5, max_iter=3000).fit(X, y)
        self.assertEqual(model.predict(X), y)
        self.assertEqual(accuracy_score(y, model.predict(X)), 1.0)

    def test_proba_monotonic_and_bounded(self):
        X = [[-2.0], [-1.0], [0.0], [1.0], [2.0]]
        y = [0, 0, 0, 1, 1]
        model = LogisticRegression(learning_rate=0.3, max_iter=2000).fit(X, y)
        probs = model.predict_proba(X)
        for p in probs:
            self.assertTrue(0.0 <= p <= 1.0)
        for a, b in zip(probs, probs[1:]):
            self.assertLessEqual(a, b)

    def test_loss_decreases(self):
        X = [[0.0], [1.0], [2.0], [3.0]]
        y = [0, 0, 1, 1]
        model = LogisticRegression(learning_rate=0.5, max_iter=500).fit(X, y)
        history = model.loss_history_
        self.assertLess(history[-1], history[0])
        self.assertEqual(len(history), model.n_iter_)

    def test_intercept_needed(self):
        # 决策边界在 x=0.5（偏离原点）：必须靠截距才能分对，特征保持小尺度
        X = [[-1.0], [0.0], [1.0], [2.0]]
        y = [0, 0, 1, 1]
        model = LogisticRegression(learning_rate=0.3, max_iter=2000).fit(X, y)
        self.assertEqual(model.predict(X), y)
        self.assertNotAlmostEqual(model.intercept_, 0.0)

    def test_no_intercept(self):
        X = [[1.0], [2.0], [3.0], [4.0]]
        y = [0, 0, 1, 1]
        model = LogisticRegression(learning_rate=0.3, max_iter=1000,
                                   fit_intercept=False).fit(X, y)
        self.assertEqual(model.intercept_, 0.0)

    def test_deterministic_repeated_fit(self):
        X = [[0.0, 0.0], [1.0, 1.0], [2.0, 0.0], [0.0, 2.0]]
        y = [0, 0, 1, 1]
        m1 = LogisticRegression(learning_rate=0.3, max_iter=500).fit(X, y)
        m2 = LogisticRegression(learning_rate=0.3, max_iter=500).fit(X, y)
        self.assertEqual(m1.weights, m2.weights)
        self.assertEqual(m1.intercept_, m2.intercept_)

    def test_max_iter_is_hard_cap(self):
        X = [[0.0], [1.0], [2.0], [3.0]]
        y = [0, 0, 1, 1]
        model = LogisticRegression(learning_rate=0.5, max_iter=50).fit(X, y)
        self.assertEqual(model.n_iter_, 50)

    def test_early_stop_with_loose_tol(self):
        X = [[0.0], [1.0], [2.0], [3.0]]
        y = [0, 0, 1, 1]
        model = LogisticRegression(learning_rate=0.5, max_iter=5000,
                                   tol=1e-3).fit(X, y)
        self.assertLess(model.n_iter_, 5000)

    def test_l2_shrinks_weights(self):
        X = [[0.0], [1.0], [2.0], [3.0]]
        y = [0, 0, 1, 1]
        plain = LogisticRegression(learning_rate=0.3, max_iter=2000,
                                   l2=0.0).fit(X, y)
        reg = LogisticRegression(learning_rate=0.3, max_iter=2000,
                                 l2=0.5).fit(X, y)
        norm_plain = math.sqrt(sum(w * w for w in plain.weights))
        norm_reg = math.sqrt(sum(w * w for w in reg.weights))
        self.assertLess(norm_reg, norm_plain)

    def test_2d_separable(self):
        X = [[0.0, 0.0], [0.5, 0.5], [1.0, 0.0], [0.0, 1.0],
             [5.0, 5.0], [5.5, 4.5], [6.0, 5.0], [4.5, 5.5]]
        y = [0, 0, 0, 0, 1, 1, 1, 1]
        model = LogisticRegression(learning_rate=0.3, max_iter=3000).fit(X, y)
        self.assertEqual(model.predict(X), y)


class MetricsTest(unittest.TestCase):
    def test_accuracy(self):
        self.assertAlmostEqual(accuracy_score([0, 1, 1, 0], [0, 1, 0, 0]), 0.75)

    def test_confusion_matrix_counts(self):
        cm = confusion_matrix([0, 0, 1, 1], [0, 1, 0, 1])
        self.assertEqual(cm, [[1, 1], [1, 1]])

    def test_log_loss_known_value(self):
        # 两个样本都预测 0.5，损失等于 ln 2
        loss = log_loss([0, 1], [0.5, 0.5])
        self.assertAlmostEqual(loss, math.log(2), places=10)

    def test_log_loss_length_mismatch(self):
        with self.assertRaises(ValueError):
            log_loss([0, 1], [0.5])

    def test_auc_perfect(self):
        y = [0, 0, 1, 1]
        probs = [0.1, 0.2, 0.8, 0.9]
        self.assertEqual(roc_auc_score(y, probs), 1.0)

    def test_auc_ties_half(self):
        # 所有分数相同：正负极比较全为相等
        self.assertEqual(roc_auc_score([0, 1, 0, 1], [0.5] * 4), 0.5)

    def test_auc_manual_count(self):
        # 正样本 0.9；负样本 0.8（胜）与 0.9（平，0.5）-> 1.5/2 = 0.75
        self.assertAlmostEqual(
            roc_auc_score([1, 0, 0], [0.9, 0.8, 0.9]), 0.75, places=10)

    def test_auc_requires_both_classes(self):
        with self.assertRaises(ValueError):
            roc_auc_score([1, 1], [0.9, 0.8])

    def test_roc_curve_endpoints(self):
        y = [0, 0, 1, 1]
        probs = [0.1, 0.2, 0.8, 0.9]
        fpr, tpr, thresholds = roc_curve(y, probs)
        self.assertEqual((fpr[0], tpr[0]), (0.0, 0.0))
        self.assertEqual((fpr[-1], tpr[-1]), (1.0, 1.0))
        self.assertEqual(len(fpr), len(tpr))
        self.assertEqual(len(thresholds), len(fpr) - 1)
        # 单调不减
        for a, b in zip(fpr, fpr[1:]):
            self.assertLessEqual(a, b)
        for a, b in zip(tpr, tpr[1:]):
            self.assertLessEqual(a, b)


if __name__ == "__main__":
    unittest.main(verbosity=2)
