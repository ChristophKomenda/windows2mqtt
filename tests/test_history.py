import sqlite3

import pytest

from windows2mqtt.history import (
    NAMES,
    defaults,
    record,
    sensors,
)


IDENTITY = "test-endpoint"
SESSION = "test-session"


def observe(path, now=1000, **changes):
    values = {
        "identity": IDENTITY,
        "session": SESSION,
        "health": "no_issue_observed",
        "now": now,
        "collection_ms": 100,
    }

    values.update(changes)

    return record(path, **values)


def test_disabled_defaults():
    result = defaults()

    assert result["history_quality"] == "disabled"
    assert result["history_samples"] is None


def test_first_observation(tmp_path):
    result = observe(tmp_path / "history.sqlite3")

    assert result["history_samples"] == 1
    assert result["history_quality"] == "learning"
    assert result["attention_share"] == 0


def test_persistent_history(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path)

    result = observe(path, 1060)

    assert result["history_samples"] == 2


def test_baseline_requires_twenty_prior_samples(tmp_path):
    path = tmp_path / "history.sqlite3"

    for index in range(20):
        result = observe(path, 1000 + index * 60)

    assert result["history_quality"] == "learning"

    result = observe(path, 2200)

    assert result["history_quality"] == "baseline_ready"
    assert result["collection_baseline"] == 100


def test_current_sample_excluded_from_baseline(tmp_path):
    path = tmp_path / "history.sqlite3"

    for index in range(20):
        observe(path, 1000 + index * 60)

    result = observe(
        path, 2200, collection_ms=1000
    )

    assert result["collection_baseline"] == 100

    assert result["collection_assessment"] == (
        "elevated_duration"
    )


def test_normal_collection_duration(tmp_path):
    path = tmp_path / "history.sqlite3"

    for index in range(20):
        observe(path, 1000 + index * 60)

    result = observe(
        path, 2200, collection_ms=150
    )

    assert result["collection_assessment"] == (
        "no_elevated_duration_observed"
    )


def test_attention_share(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path, health="attention")

    result = observe(path, 1060)

    assert result["attention_share"] == 50


def test_unknown_excluded_from_attention_denominator(
    tmp_path
):
    path = tmp_path / "history.sqlite3"

    observe(path, health="attention")

    result = observe(
        path, 1060, health="unknown"
    )

    assert result["history_samples"] == 2
    assert result["attention_share"] == 100


def test_only_unknown_observations(tmp_path):
    result = observe(
        tmp_path / "history.sqlite3",
        health="unknown",
    )

    assert result["attention_share"] is None


def test_observed_recovery(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path, health="attention")

    result = observe(path, 1060)

    assert result["health_recoveries"] == 1


def test_session_change_is_not_recovery(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path, health="attention")

    result = observe(
        path, 1060,
        session="new-session",
    )

    assert result["health_recoveries"] == 0


def test_long_gap_is_not_recovery(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path, health="attention")

    result = observe(path, 1400)

    assert result["health_recoveries"] == 0


def test_unknown_interrupts_recovery(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path, health="attention")

    observe(
        path, 1060, health="unknown"
    )

    result = observe(path, 1120)

    assert result["health_recoveries"] == 0


def test_identity_isolation(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path, health="attention")

    result = observe(
        path, 1060,
        identity="other-endpoint",
    )

    assert result["history_samples"] == 1
    assert result["attention_share"] == 0
    assert result["health_recoveries"] == 0


def test_backward_clock(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path)

    result = observe(path, 900)

    assert result["history_quality"] == "unknown"


def test_duplicate_timestamp(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path)

    result = observe(path)

    assert result["history_quality"] == "unknown"


def test_retention(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path)

    observe(
        path, 1000 + 8 * 86400
    )

    with sqlite3.connect(path) as connection:
        count = connection.execute(
            """
            SELECT COUNT(*)
            FROM endpoint_observations_v1
            """
        ).fetchone()[0]

    assert count == 1


def test_maximum_row_count(tmp_path):
    path = tmp_path / "history.sqlite3"

    for index in range(65):
        result = observe(
            path,
            1000 + index * 60,
            max_samples=60,
        )

    assert result["history_samples"] == 60


def test_last_twenty_four_hours(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path)

    result = observe(
        path, 1000 + 86401
    )

    assert result["history_samples"] == 1


def test_corrupt_database_fails_softly(tmp_path):
    path = tmp_path / "history.sqlite3"

    path.write_bytes(b"not a database")

    result = observe(path)

    assert result["history_quality"] == "unavailable"


def test_missing_parent_fails_softly(tmp_path):
    result = observe(
        tmp_path / "missing" / "history.sqlite3"
    )

    assert result["history_quality"] == "unavailable"


@pytest.mark.parametrize(
    "changes",
    [
        {"collection_ms": float("nan")},
        {"collection_ms": float("inf")},
        {"collection_ms": -1},
        {"collection_ms": True},
        {"collection_ms": 10**400},
        {"identity": "invalid/identity"},
        {"session": ""},
        {"health": "invalid"},
        {"retention_days": 0},
        {"max_samples": 1},
        {"max_gap": 0},
    ],
)
def test_invalid_observations(tmp_path, changes):
    path = tmp_path / "history.sqlite3"

    result = observe(path, **changes)

    assert result["history_quality"] == "unknown"
    assert not path.exists()


def test_sqlite_integrity(tmp_path):
    path = tmp_path / "history.sqlite3"

    observe(path)

    with sqlite3.connect(path) as connection:
        result = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

    assert result == "ok"


def test_history_sensor_identities():
    values = sensors(defaults())

    assert len(values) == len(NAMES) == 7

    assert len({
        sensor.key for sensor in values
    }) == 7

    assert all(
        sensor.key.startswith("intelligence_")
        for sensor in values
    )
