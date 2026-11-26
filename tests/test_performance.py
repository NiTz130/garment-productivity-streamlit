"""Giới hạn thời gian thô: chỉ bắt lần chậm bất thường, không đo chính xác.

Ngưỡng ~10 lần số đo trong README (predict ~5 ms, recommend ~44 ms, train ~1,7 s)
để tránh fail do máy chậm hay tải CPU.
"""
from __future__ import annotations

import statistics
import time

import pytest

import model
import services
from data import read_workbook

PREDICT_MEDIAN_S = 0.05
RECOMMEND_MEDIAN_S = 0.5
DASHBOARD_MEDIAN_S = 1.0
TRAIN_S = 20.0


def _median_seconds(fn, runs):
    fn()  # warm-up: lần đầu nạp cache dữ liệu và model
    samples = []
    for _ in range(runs):
        start = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - start)
    return statistics.median(samples)


@pytest.fixture(scope="module")
def frame():
    return read_workbook()


@pytest.fixture(scope="module")
def bundle(frame):
    start = time.perf_counter()
    result = model.train(frame)
    result["_train_seconds"] = time.perf_counter() - start
    return result


@pytest.fixture
def facade(bundle, monkeypatch):
    # Dùng model vừa huấn luyện thay cho runtime/model.joblib (git không lưu tệp này).
    monkeypatch.setattr(services, "_get_model", lambda data, path=None: bundle)
    services.clear_caches()
    yield
    services.clear_caches()


@pytest.fixture
def inputs(facade):
    item = services.get_catalog()["items"][0]
    return {"target": 0.8, "smv": item["smv"], "workers": 30.5,
            "overtime": 60, "bonus": 10000, "idle": 0}


def test_train_finishes_within_budget(bundle):
    assert bundle["_train_seconds"] < TRAIN_S


def test_predict_shift_median_within_budget(inputs):
    assert _median_seconds(lambda: services.predict_shift(inputs), 30) < PREDICT_MEDIAN_S


def test_recommend_options_median_within_budget(inputs):
    assert _median_seconds(lambda: services.recommend_options(inputs), 5) < RECOMMEND_MEDIAN_S


def test_management_dashboard_median_within_budget(facade):
    assert _median_seconds(services.get_management_dashboard, 5) < DASHBOARD_MEDIAN_S
