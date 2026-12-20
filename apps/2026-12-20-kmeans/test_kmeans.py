"""test_kmeans.py — kmeans.py 的 unittest 覆盖，仅用标准库。

运行：python -m unittest test_kmeans -v
"""
import unittest

from kmeans import (
    KMeans,
    euclidean_distance,
    mean_point,
    squared_distance,
)


# 三个彼此分离、内部紧凑的真实簇
CLUSTER_A = [(0, 0), (0, 1), (1, 0), (1, 1)]
CLUSTER_B = [(20, 20), (20, 21), (21, 20), (21, 21)]
CLUSTER_C = [(-20, 20), (-20, 21), (-19, 20), (-19, 21)]
WELL_SEPARATED = CLUSTER_A + CLUSTER_B + CLUSTER_C


class TestDistanceHelpers(unittest.TestCase):
    def test_squared_distance_known_value(self):
        self.assertEqual(squared_distance((0, 0), (3, 4)), 25.0)
        self.assertEqual(squared_distance((1, 2, 3), (1, 2, 3)), 0.0)

    def test_euclidean_distance(self):
        self.assertAlmostEqual(euclidean_distance((0, 0), (3, 4)), 5.0)

    def test_dimension_mismatch_raises(self):
        with self.assertRaises(ValueError):
            squared_distance((1, 2), (1, 2, 3))

    def test_mean_point(self):
        self.assertEqual(mean_point([(0, 10), (2, 20)], 2), [1.0, 15.0])


class TestConstructorValidation(unittest.TestCase):
    def test_invalid_n_clusters(self):
        with self.assertRaises(ValueError):
            KMeans(n_clusters=0)
        with self.assertRaises(ValueError):
            KMeans(n_clusters=-1)

    def test_invalid_init(self):
        with self.assertRaises(ValueError):
            KMeans(n_clusters=2, init="bogus")

    def test_invalid_n_init_and_max_iter(self):
        with self.assertRaises(ValueError):
            KMeans(n_clusters=2, n_init=0)
        with self.assertRaises(ValueError):
            KMeans(n_clusters=2, max_iter=-3)

    def test_negative_tol(self):
        with self.assertRaises(ValueError):
            KMeans(n_clusters=2, tol=-1.0)


class TestDataValidation(unittest.TestCase):
    def test_empty_data(self):
        with self.assertRaises(ValueError):
            KMeans(n_clusters=2).fit([])

    def test_zero_feature_sample(self):
        with self.assertRaises(ValueError):
            KMeans(n_clusters=1).fit([(), ()])

    def test_ragged_dimensions(self):
        with self.assertRaises(ValueError):
            KMeans(n_clusters=2).fit([(0, 0), (1, 0, 2)])

    def test_k_exceeds_samples(self):
        with self.assertRaises(ValueError):
            KMeans(n_clusters=5).fit([(0, 0), (1, 1)])

    def test_predict_before_fit(self):
        with self.assertRaises(RuntimeError):
            KMeans(n_clusters=2).predict([(0, 0)])


class TestFitting(unittest.TestCase):
    def test_single_cluster_is_global_mean(self):
        model = KMeans(n_clusters=1, random_state=0).fit(WELL_SEPARATED)
        expected = mean_point(WELL_SEPARATED, 2)
        self.assertEqual(len(model.cluster_centers_), 1)
        for got, want in zip(model.cluster_centers_[0], expected):
            self.assertAlmostEqual(got, want)
        self.assertTrue(all(label == 0 for label in model.labels_))

    def test_two_points_two_clusters(self):
        model = KMeans(n_clusters=2, random_state=1).fit([(0, 0), (10, 10)])
        self.assertEqual(model.inertia_, 0.0)
        self.assertEqual(len(set(model.labels_)), 2)

    def test_well_separated_three_clusters(self):
        model = KMeans(n_clusters=3, random_state=42).fit(WELL_SEPARATED)
        labels = model.labels_
        # 每个真实簇内部应被分到同一个簇，且三个真实簇标签互不相同
        label_a = set(labels[0:4])
        label_b = set(labels[4:8])
        label_c = set(labels[8:12])
        self.assertEqual(len(label_a), 1)
        self.assertEqual(len(label_b), 1)
        self.assertEqual(len(label_c), 1)
        self.assertEqual(len({next(iter(label_a)), next(iter(label_b)),
                              next(iter(label_c))}), 3)

    def test_centers_have_correct_dimension(self):
        model = KMeans(n_clusters=3, random_state=42).fit(WELL_SEPARATED)
        self.assertEqual(len(model.cluster_centers_), 3)
        for center in model.cluster_centers_:
            self.assertEqual(len(center), 2)

    def test_kmeans_plusplus_centers_from_samples(self):
        model = KMeans(n_clusters=3, init="k-means++", random_state=7)
        centers = model._kmeans_plusplus(WELL_SEPARATED,
                                        __import__("random").Random(7))
        sample_set = {tuple(point) for point in WELL_SEPARATED}
        self.assertEqual(len(centers), 3)
        for center in centers:
            self.assertIn(tuple(center), sample_set)

    def test_random_init_centers_from_samples(self):
        import random
        model = KMeans(n_clusters=3, init="random", random_state=7)
        centers = model._random_init(WELL_SEPARATED, random.Random(7))
        sample_set = {tuple(point) for point in WELL_SEPARATED}
        for center in centers:
            self.assertIn(tuple(center), sample_set)

    def test_predict_matches_training_labels(self):
        model = KMeans(n_clusters=3, random_state=42).fit(WELL_SEPARATED)
        self.assertEqual(model.predict(WELL_SEPARATED), model.labels_)

    def test_predict_new_points_join_nearest_cluster(self):
        model = KMeans(n_clusters=3, random_state=42).fit(WELL_SEPARATED)
        labels = model.labels_
        self.assertEqual(model.predict([(0, 0)])[0], labels[0])
        self.assertEqual(model.predict([(20, 20)])[0], labels[4])
        self.assertEqual(model.predict([(-20, 20)])[0], labels[8])

    def test_fit_predict_equivalent(self):
        model = KMeans(n_clusters=3, random_state=42)
        direct = model.fit_predict(WELL_SEPARATED)
        self.assertEqual(direct, model.labels_)

    def test_inertia_is_manual_sse(self):
        model = KMeans(n_clusters=3, random_state=42).fit(WELL_SEPARATED)
        manual = 0.0
        for point, label in zip(WELL_SEPARATED, model.labels_):
            manual += squared_distance(point, model.cluster_centers_[label])
        self.assertAlmostEqual(model.inertia_, manual)
        self.assertGreaterEqual(model.inertia_, 0.0)

    def test_deterministic_with_same_seed(self):
        m1 = KMeans(n_clusters=3, random_state=99).fit(WELL_SEPARATED)
        m2 = KMeans(n_clusters=3, random_state=99).fit(WELL_SEPARATED)
        self.assertEqual(m1.cluster_centers_, m2.cluster_centers_)
        self.assertEqual(m1.labels_, m2.labels_)
        self.assertEqual(m1.inertia_, m2.inertia_)

    def test_empty_cluster_recovery(self):
        # 只有两个不同位置，k=3 必然产生空簇，应被兜底逻辑修复而不报错
        data = [(0, 0), (0, 0), (10, 10), (10, 10)]
        model = KMeans(n_clusters=3, init="random",
                       random_state=2, n_init=1).fit(data)
        self.assertEqual(len(model.cluster_centers_), 3)
        self.assertEqual(len(model.labels_), 4)
        # 数据只有两个不同位置，最终实际使用的标签至多两个，但所有标签必须合法
        self.assertTrue(all(0 <= label < 3 for label in model.labels_))

    def test_n_iter_respects_max_iter(self):
        model = KMeans(n_clusters=3, max_iter=5, random_state=42,
                       n_init=1).fit(WELL_SEPARATED)
        self.assertLessEqual(model.n_iter_, 5)
        self.assertGreaterEqual(model.n_iter_, 1)

    def test_three_dimensional_data(self):
        data = [(0, 0, 0), (0, 1, 0), (1, 0, 1),
                (30, 30, 30), (30, 31, 30), (31, 30, 31)]
        model = KMeans(n_clusters=2, random_state=3).fit(data)
        self.assertEqual(len(set(model.labels_)), 2)
        for center in model.cluster_centers_:
            self.assertEqual(len(center), 3)


if __name__ == "__main__":
    unittest.main()
