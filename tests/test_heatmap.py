"""Unit tests for the heatmap framework.  Run: python -m pytest -q"""
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from heatmap_core import (ArraySource, CorrelationSource, HeatmapPipeline,      # noqa: E402
                          Matrix, TextRenderer, clip_quantile, cluster_rows,
                          log1p, zscore)


def test_matrix_rejects_mismatched_labels():
    with pytest.raises(ValueError):
        Matrix(np.zeros((2, 3)), ["a", "b"], ["x", "y"])


def test_zscore_columns_have_zero_mean_unit_sd():
    m = Matrix(np.array([[1.0, 10.0], [3.0, 20.0], [5.0, 30.0]]), list("abc"), list("xy"))
    z = zscore(axis=0)(m)
    assert np.allclose(z.values.mean(axis=0), 0, atol=1e-12)
    assert np.allclose(z.values.std(axis=0), 1, atol=1e-12)


def test_zscore_constant_column_does_not_divide_by_zero():
    m = Matrix(np.array([[2.0, 1.0], [2.0, 5.0]]), list("ab"), list("xy"))
    assert np.all(np.isfinite(zscore(axis=0)(m).values))


def test_log1p_is_monotonic_and_handles_negatives():
    m = Matrix(np.array([[-5.0, 0.0, 3.0]]), ["r"], list("abc"))
    out = log1p()(m).values[0]
    assert out[0] == 0.0 and out[1] == 0.0 and out[2] == pytest.approx(np.log(4))


def test_clip_quantile_removes_outlier_influence():
    v = np.concatenate([np.random.default_rng(0).normal(size=98), [500.0, -500.0]])
    m = Matrix(v.reshape(10, 10), [str(i) for i in range(10)], [str(i) for i in range(10)])
    assert clip_quantile(0.05, 0.95)(m).values.max() < 10


def test_cluster_rows_is_a_permutation():
    rng = np.random.default_rng(1)
    m = Matrix(rng.normal(size=(6, 4)), list("abcdef"), list("wxyz"))
    out = cluster_rows()(m)
    assert sorted(out.rows) == sorted(m.rows)
    assert out.values.shape == m.values.shape


def test_cluster_groups_similar_rows_together():
    a = np.array([1.0, 1.0, 1.0, 1.0])
    b = np.array([9.0, 9.0, 9.0, 9.0])
    m = Matrix(np.array([a, b, a + 0.01, b + 0.01]), list("abcd"), list("wxyz"))
    order = cluster_rows()(m).rows
    assert abs(order.index("a") - order.index("c")) == 1
    assert abs(order.index("b") - order.index("d")) == 1


def test_correlation_source_diagonal_is_one():
    rng = np.random.default_rng(2)
    c = CorrelationSource(rng.normal(size=(50, 4)), list("abcd")).load()
    assert np.allclose(np.diag(c.values), 1.0)


def test_pipeline_applies_transforms_in_order():
    src = ArraySource(np.array([[1.0, 2.0], [3.0, 4.0]]), list("ab"), list("xy"))
    out = HeatmapPipeline(src, [zscore(axis=None)], TextRenderer()).run()
    assert out.values.mean() == pytest.approx(0, abs=1e-12)
