"""kmeans.py — 零依赖 K-means 聚类（含 k-means++ 初始化），仅用 Python 标准库。

仅依赖 ``random`` / ``math``，支持多维欧氏空间、随机初始化与 k-means++ 初始化、
空簇兜底、SSE 惯性度量以及对新样本的簇分配。固定 ``random_state`` 后结果完全确定，
便于单元测试与复现。
"""
from __future__ import annotations

import math
import random
from typing import List, Optional, Sequence

Point = Sequence[float]


def squared_distance(a: Point, b: Point) -> float:
    """两点的平方欧氏距离；维度不一致时抛出 ``ValueError``。"""
    if len(a) != len(b):
        raise ValueError(
            f"point dimensions differ: {len(a)} != {len(b)}"
        )
    return sum((x - y) * (x - y) for x, y in zip(a, b))


def euclidean_distance(a: Point, b: Point) -> float:
    """两点的欧氏距离。"""
    return math.sqrt(squared_distance(a, b))


def mean_point(points: Sequence[Point], n_features: int) -> List[float]:
    """求一组点的逐维算术平均（调用方需保证 ``points`` 非空）。"""
    size = len(points)
    return [
        sum(point[j] for point in points) / size
        for j in range(n_features)
    ]


class KMeans:
    """K-means 聚类器。

    Parameters
    ----------
    n_clusters:
        簇数 k，必须为正整数且不超过样本数。
    init:
        ``"k-means++"``（默认，加权概率初始化）或 ``"random"``（均匀随机选 k 个样本）。
    n_init:
        独立运行的次数，最终保留惯性最小的一次结果。
    max_iter:
        单次运行的最大迭代轮数（硬上限）。
    tol:
        收敛阈值；一轮更新后所有质心位移的平方和小于该值即判定收敛。
    random_state:
        随机种子，传入整数可获得确定性结果。
    """

    def __init__(
        self,
        n_clusters: int = 8,
        init: str = "k-means++",
        n_init: int = 10,
        max_iter: int = 300,
        tol: float = 1e-4,
        random_state: Optional[int] = None,
    ) -> None:
        if not isinstance(n_clusters, int) or n_clusters <= 0:
            raise ValueError("n_clusters must be a positive integer")
        if init not in ("k-means++", "random"):
            raise ValueError("init must be 'k-means++' or 'random'")
        if not isinstance(n_init, int) or n_init <= 0:
            raise ValueError("n_init must be a positive integer")
        if not isinstance(max_iter, int) or max_iter <= 0:
            raise ValueError("max_iter must be a positive integer")
        if tol < 0:
            raise ValueError("tol must be non-negative")

        self.n_clusters = n_clusters
        self.init = init
        self.n_init = n_init
        self.max_iter = max_iter
        self.tol = tol
        self.random_state = random_state

        self.cluster_centers_: Optional[List[List[float]]] = None
        self.labels_: Optional[List[int]] = None
        self.inertia_: Optional[float] = None
        self.n_iter_: Optional[int] = None

    # ------------------------------------------------------------------
    # 数据校验与初始化
    # ------------------------------------------------------------------
    @staticmethod
    def _validate_data(X: Sequence[Point]) -> int:
        if not X:
            raise ValueError("input X must contain at least one sample")
        n_features = len(X[0])
        if n_features == 0:
            raise ValueError("samples must have at least one feature")
        for index, point in enumerate(X):
            if len(point) != n_features:
                raise ValueError(
                    f"sample {index} has dimension {len(point)}, "
                    f"expected {n_features}"
                )
        return n_features

    def _random_init(
        self, X: Sequence[Point], rng: random.Random
    ) -> List[List[float]]:
        chosen = rng.sample(range(len(X)), self.n_clusters)
        return [list(X[i]) for i in chosen]

    def _kmeans_plusplus(
        self, X: Sequence[Point], rng: random.Random
    ) -> List[List[float]]:
        first = rng.randrange(len(X))
        centers: List[List[float]] = [list(X[first])]
        # 每个样本到当前已选质心集合的最小平方距离
        closest_sq = [squared_distance(point, centers[0]) for point in X]

        for _ in range(1, self.n_clusters):
            total = sum(closest_sq)
            if total == 0.0:
                # 所有样本与已选质心重合，退化为任选一个样本
                available = [
                    i for i in range(len(X))
                    if all(squared_distance(X[i], c) > 0.0 for c in centers)
                ]
                if not available:
                    available = list(range(len(X)))
                idx = rng.choice(available)
            else:
                target = rng.random() * total
                cumulative = 0.0
                idx = len(X) - 1
                for i, weight in enumerate(closest_sq):
                    cumulative += weight
                    if cumulative >= target:
                        idx = i
                        break
            centers.append(list(X[idx]))
            newest = centers[-1]
            closest_sq = [
                min(old, squared_distance(X[i], newest))
                for i, old in enumerate(closest_sq)
            ]
        return centers

    # ------------------------------------------------------------------
    # 核心迭代
    # ------------------------------------------------------------------
    def _assign(
        self, X: Sequence[Point], centers: Sequence[Point]
    ) -> tuple[List[int], List[float]]:
        labels: List[int] = []
        closest_sq: List[float] = []
        for point in X:
            distances = [
                squared_distance(point, center) for center in centers
            ]
            label = min(range(len(centers)), key=lambda c: distances[c])
            labels.append(label)
            closest_sq.append(distances[label])
        return labels, closest_sq

    def _fit_once(
        self,
        X: Sequence[Point],
        n_features: int,
        rng: random.Random,
    ) -> tuple[List[List[float]], List[int], float, int]:
        if self.init == "k-means++":
            centers = self._kmeans_plusplus(X, rng)
        else:
            centers = self._random_init(X, rng)

        n_samples = len(X)
        labels: List[int] = []
        closest_sq: List[float] = [0.0] * n_samples
        iteration = 0

        for iteration in range(1, self.max_iter + 1):
            labels, closest_sq = self._assign(X, centers)
            new_centers: List[List[float]] = []
            # 复制一份距离，空簇重置时把被占用点的距离清零避免重复选择
            reusable = list(closest_sq)
            for cluster in range(self.n_clusters):
                members = [X[i] for i in range(n_samples) if labels[i] == cluster]
                if members:
                    new_centers.append(mean_point(members, n_features))
                else:
                    # 空簇兜底：把质心重置为当前 SSE 贡献最大的样本
                    far_idx = max(
                        range(n_samples), key=lambda i: reusable[i]
                    )
                    new_centers.append(list(X[far_idx]))
                    reusable[far_idx] = 0.0

            shift = sum(
                squared_distance(new_centers[c], centers[c])
                for c in range(self.n_clusters)
            )
            centers = new_centers
            if shift < self.tol:
                labels, closest_sq = self._assign(X, centers)
                break

        inertia = sum(closest_sq)
        return centers, labels, inertia, iteration

    # ------------------------------------------------------------------
    # 对外接口
    # ------------------------------------------------------------------
    def fit(self, X: Sequence[Point]) -> "KMeans":
        n_features = self._validate_data(X)
        if self.n_clusters > len(X):
            raise ValueError(
                f"n_clusters ({self.n_clusters}) cannot exceed "
                f"number of samples ({len(X)})"
            )

        rng = random.Random(self.random_state)
        best: Optional[tuple] = None
        for _ in range(self.n_init):
            result = self._fit_once(X, n_features, rng)
            if best is None or result[2] < best[2]:
                best = result

        assert best is not None
        self.cluster_centers_, self.labels_, self.inertia_, self.n_iter_ = best
        return self

    def fit_predict(self, X: Sequence[Point]) -> List[int]:
        self.fit(X)
        return list(self.labels_)  # type: ignore[arg-type]

    def predict(self, X: Sequence[Point]) -> List[int]:
        if self.cluster_centers_ is None:
            raise RuntimeError("model is not fitted; call fit() first")
        self._validate_data(X)
        labels, _ = self._assign(X, self.cluster_centers_)
        return labels
