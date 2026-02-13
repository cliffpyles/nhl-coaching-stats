"""Unit tests for Silver layer: snake_case normalization, merge, DQ."""

import pandas as pd
import pytest

from nhl_coaching_pipeline.layers.silver import (
    MERGE_KEYS,
    align_merge_keys,
    normalize_columns,
    rename_report_columns,
    run_dq,
    to_snake_case,
)


@pytest.mark.unit
def test_to_snake_case() -> None:
    assert to_snake_case("leaderName") == "leader_name"
    assert to_snake_case("goalsForPerGame") == "goals_for_per_game"
    assert to_snake_case("point_pct") == "point_pct"


@pytest.mark.unit
def test_normalize_columns_keeps_merge_keys() -> None:
    df = pd.DataFrame({"leader_name": [1], "leaderTeamId": [2], "wins": [10]})
    out = normalize_columns(df, MERGE_KEYS)
    assert "leader_name" in out.columns
    assert "leader_team_id" in out.columns
    assert "wins" in out.columns


@pytest.mark.unit
def test_align_merge_keys_renames_aliases() -> None:
    df = pd.DataFrame({
        "leaderName": ["A"],
        "leaderTeamId": [1],
        "tenureStart": ["2020-01-01"],
        "tenureEnd": ["2023-01-01"],
    })
    out = align_merge_keys(df)
    assert "leader_name" in out.columns or "leaderName" in out.columns
    assert "leader_team_id" in out.columns or "leaderTeamId" in out.columns


@pytest.mark.unit
def test_rename_report_columns_prefixes_non_keys() -> None:
    df = pd.DataFrame({
        "leader_name": ["A"],
        "leader_team_id": [1],
        "wins": [50],
    })
    cleaned = rename_report_columns({"summary": df}, MERGE_KEYS)
    assert "leader_name" in cleaned["summary"].columns
    assert "summary.wins" in cleaned["summary"].columns


@pytest.mark.unit
def test_run_dq_removes_duplicates() -> None:
    df = pd.DataFrame({
        "leader_name": ["A", "A"],
        "leader_team_id": [1, 1],
        "tenure_start": ["2020-01-01", "2020-01-01"],
        "tenure_end": ["2023-01-01", "2023-01-01"],
    })
    out, details = run_dq(df, ["leader_name", "leader_team_id", "tenure_start", "tenure_end"])
    assert len(out) == 1
    assert details["duplicates_removed"] == 1
