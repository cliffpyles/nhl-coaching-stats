"""Unit tests for Bronze layer: NDJSON serialization, path partitioning, dedup logic."""

import pytest

from nhl_coaching_pipeline.clients.gcp import bronze_path
from nhl_coaching_pipeline.layers.bronze import _extract_rows, _payload_hash


@pytest.mark.unit
def test_bronze_path_partitioning() -> None:
    p = bronze_path("2025-02-13", "leadership")
    assert "run_date=2025-02-13" in p
    assert "entity_type=leadership" in p
    assert p.endswith("data.ndjson")


@pytest.mark.unit
def test_payload_hash_deterministic() -> None:
    obj = {"a": 1, "b": 2}
    assert _payload_hash(obj) == _payload_hash(obj)
    assert _payload_hash({"b": 2, "a": 1}) == _payload_hash(obj)


@pytest.mark.unit
def test_extract_rows_from_list() -> None:
    data = [{"x": 1}, {"x": 2}]
    assert _extract_rows(data) == data


@pytest.mark.unit
def test_extract_rows_from_data_key() -> None:
    data = {"data": [{"x": 1}]}
    assert _extract_rows(data) == [{"x": 1}]


@pytest.mark.unit
def test_extract_rows_from_single_object() -> None:
    data = {"id": 1}
    assert _extract_rows(data) == [data]


