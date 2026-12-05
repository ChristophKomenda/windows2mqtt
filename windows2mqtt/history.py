"""Optional bounded endpoint observation history.

Stores derived diagnostic states and collection durations.
Does not store credentials, raw provider payloads, network
addresses, process lists or hardware serial numbers.
"""

import re
import sqlite3
import stat

from statistics import median

from .intelligence import numeric
from .providers import Sensor


NAMES = {
    "history_quality": (
        "Historical observation quality"
    ),
    "history_samples": (
        "Historical observation count"
    ),
    "attention_share": (
        "Observed attention share"
    ),
    "health_recoveries": (
        "Observed health recoveries"
    ),
    "collection_duration": (
        "Collection duration"
    ),
    "collection_baseline": (
        "Collection duration baseline"
    ),
    "collection_assessment": (
        "Collection duration assessment"
    ),
}


def defaults(quality="disabled"):
    return {
        "history_quality": quality,
        "history_samples": None,
        "attention_share": None,
        "health_recoveries": None,
        "collection_duration": None,
        "collection_baseline": None,
        "collection_assessment": "unknown",
    }


def safe_database_path(path):
    """Reject unexpected file types and Windows reparse points.

    The containing directory must still be trusted and
    protected by operating-system permissions.
    """
    if not path.parent.is_dir():
        return False

    candidates = [
        path,
        path.with_name(path.name + "-journal"),
        path.with_name(path.name + "-wal"),
        path.with_name(path.name + "-shm"),
    ]

    try:
        for candidate in candidates:
            try:
                info = candidate.lstat()
            except FileNotFoundError:
                continue

            if not stat.S_ISREG(info.st_mode):
                return False

            if info.st_nlink != 1:
                return False

            attributes = getattr(
                info, "st_file_attributes", 0
            )

            reparse = getattr(
                stat,
                "FILE_ATTRIBUTE_REPARSE_POINT",
                0x400,
            )

            if attributes & reparse:
                return False

        return True

    except OSError:
        return False


def record(
    path,
    identity,
    session,
    health,
    now,
    collection_ms,
    max_gap=300,
    retention_days=7,
    max_samples=50000,
):
    """Record a bounded observation and return advisory metrics."""

    result = defaults("unknown")

    now = numeric(now, 0, 1e15)

    collection_ms = numeric(
        collection_ms, 0, 86400000
    )

    max_gap = numeric(max_gap, 15, 259200)

    if not (
        isinstance(identity, str)
        and re.fullmatch(
            r"[a-zA-Z0-9_-]{8,64}",
            identity,
        )
        and isinstance(session, str)
        and re.fullmatch(
            r"[a-zA-Z0-9_-]{8,64}",
            session,
        )
        and health in (
            "attention",
            "no_issue_observed",
            "unknown",
        )
        and now is not None
        and collection_ms is not None
        and max_gap is not None
        and type(retention_days) is int
        and 1 <= retention_days <= 30
        and type(max_samples) is int
        and 60 <= max_samples <= 100000
    ):
        return result

    result["collection_duration"] = round(
        collection_ms, 2
    )

    connection = None

    try:
        # The database belongs in the existing protected
        # agent configuration directory.
        if not safe_database_path(path):
            return defaults("unavailable")

        connection = sqlite3.connect(
            path,
            timeout=2,
        )

        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS
                endpoint_observations_v1 (
                    identity TEXT NOT NULL,
                    session TEXT NOT NULL,
                    observed_at REAL NOT NULL,
                    health TEXT NOT NULL,
                    collection_ms REAL NOT NULL,
                    recovery INTEGER NOT NULL,
                    PRIMARY KEY (
                        identity,
                        observed_at
                    )
                )
                """
            )

            previous = connection.execute(
                """
                SELECT observed_at, health, session
                FROM endpoint_observations_v1
                WHERE identity = ?
                ORDER BY observed_at DESC
                LIMIT 1
                """,
                (identity,),
            ).fetchone()

            # A backwards wall clock must not generate
            # misleading historical observations.
            if previous and now <= previous[0]:
                return result

            baseline_values = [
                row[0]
                for row in connection.execute(
                    """
                    SELECT collection_ms
                    FROM endpoint_observations_v1
                    WHERE identity = ?
                    AND observed_at >= ?
                    AND observed_at < ?
                    ORDER BY observed_at DESC
                    LIMIT 120
                    """,
                    (
                        identity,
                        now - 86400,
                        now,
                    ),
                )
            ]

            baseline_values = [
                validated
                for item in baseline_values
                if (
                    validated := numeric(
                        item, 0, 86400000
                    )
                ) is not None
            ]

            if len(baseline_values) >= 20:
                baseline = median(baseline_values)

                result["collection_baseline"] = round(
                    baseline, 2
                )

                threshold = max(
                    baseline * 3,
                    baseline + 250,
                )

                result["collection_assessment"] = (
                    "elevated_duration"
                    if collection_ms > threshold
                    else "no_elevated_duration_observed"
                )

                result["history_quality"] = (
                    "baseline_ready"
                )

            else:
                result["history_quality"] = "learning"
                result["collection_assessment"] = "learning"

            # A recovery is only inferred within the
            # same uninterrupted observation session.
            recovery = int(
                previous is not None
                and previous[2] == session
                and 0 < now - previous[0] <= max_gap
                and previous[1] == "attention"
                and health == "no_issue_observed"
            )

            connection.execute(
                """
                INSERT INTO endpoint_observations_v1
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    identity,
                    session,
                    now,
                    health,
                    collection_ms,
                    recovery,
                ),
            )

            connection.execute(
                """
                DELETE FROM endpoint_observations_v1
                WHERE observed_at < ?
                """,
                (
                    now - retention_days * 86400,
                ),
            )

            connection.execute(
                """
                DELETE FROM endpoint_observations_v1
                WHERE rowid IN (
                    SELECT rowid
                    FROM endpoint_observations_v1
                    ORDER BY observed_at DESC, rowid DESC
                    LIMIT -1 OFFSET ?
                )
                """,
                (max_samples,),
            )

            row = connection.execute(
                """
                SELECT
                    COUNT(*),
                    SUM(
                        CASE WHEN health = 'attention'
                        THEN 1 ELSE 0 END
                    ),
                    SUM(
                        CASE WHEN health != 'unknown'
                        THEN 1 ELSE 0 END
                    ),
                    SUM(recovery)
                FROM endpoint_observations_v1
                WHERE identity = ?
                AND observed_at >= ?
                AND observed_at <= ?
                """,
                (
                    identity,
                    now - 86400,
                    now,
                ),
            ).fetchone()

            total, attention, assessed, recoveries = row

            result["history_samples"] = total
            result["health_recoveries"] = recoveries or 0

            if assessed:
                result["attention_share"] = round(
                    attention / assessed * 100,
                    2,
                )

        return result

    except (sqlite3.Error, OSError):
        # Optional historical diagnostics must not stop
        # normal hardware telemetry.
        return defaults("unavailable")

    finally:
        if connection is not None:
            connection.close()


def sensors(result):
    units = {
        "attention_share": "%",
        "collection_duration": "ms",
        "collection_baseline": "ms",
    }

    return [
        Sensor(
            "intelligence_" + key,
            name,
            result[key],
            units.get(key),
        )
        for key, name in NAMES.items()
    ]
