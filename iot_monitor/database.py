from datetime import datetime, timezone

import psycopg
from psycopg.rows import dict_row

from iot_monitor.config import CURRENT_LIMIT_A, DATABASE_URL, DEVICE_ID, TEMPERATURE_LIMIT_C
from iot_monitor.schemas import TelemetryMessage

DDL = """
CREATE TABLE IF NOT EXISTS equipment (
    device_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT 'Demo bench',
    state TEXT NOT NULL DEFAULT 'unknown',
    last_seen TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS measurements (
    id BIGSERIAL PRIMARY KEY,
    device_id TEXT NOT NULL REFERENCES equipment(device_id),
    observed_at TIMESTAMPTZ NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    sequence BIGINT NOT NULL,
    temperature_c DOUBLE PRECISION NOT NULL,
    current_a DOUBLE PRECISION NOT NULL,
    state TEXT NOT NULL,
    UNIQUE(device_id, sequence)
);
CREATE INDEX IF NOT EXISTS idx_measurements_device_time ON measurements(device_id, observed_at DESC);
CREATE TABLE IF NOT EXISTS alerts (
    id BIGSERIAL PRIMARY KEY,
    device_id TEXT NOT NULL REFERENCES equipment(device_id),
    metric TEXT NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    threshold DOUBLE PRECISION NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'acknowledged')),
    opened_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    acknowledged_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_alerts_status_time ON alerts(status, opened_at DESC);
"""


def connect():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=5)


def init_database() -> None:
    with connect() as connection:
        connection.execute(DDL)
        connection.execute(
            "INSERT INTO equipment(device_id, name) VALUES (%s, %s) ON CONFLICT (device_id) DO NOTHING",
            (DEVICE_ID, "Motor de demonstração"),
        )


def save_telemetry(message: TelemetryMessage) -> bool:
    values = message.measurements
    with connect() as connection:
        equipment = connection.execute(
            "SELECT device_id FROM equipment WHERE device_id = %s FOR UPDATE", (message.deviceId,)
        ).fetchone()
        if equipment is None:
            connection.execute(
                "INSERT INTO equipment(device_id, name) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                (message.deviceId, message.deviceId),
            )
        inserted = connection.execute(
            """INSERT INTO measurements(device_id, observed_at, sequence, temperature_c, current_a, state)
               VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT(device_id, sequence) DO NOTHING RETURNING id""",
            (message.deviceId, message.observedAt, message.sequence, values.temperatureC, values.currentA, values.state),
        ).fetchone()
        if inserted is None:
            return False
        connection.execute(
            "UPDATE equipment SET state = %s, last_seen = now() WHERE device_id = %s",
            (values.state, message.deviceId),
        )
        _record_alert(connection, message.deviceId, "temperatureC", values.temperatureC, TEMPERATURE_LIMIT_C, values.temperatureC > TEMPERATURE_LIMIT_C)
        _record_alert(connection, message.deviceId, "currentA", values.currentA, CURRENT_LIMIT_A, values.currentA > CURRENT_LIMIT_A)
        return True


def _record_alert(connection, device_id: str, metric: str, value: float, threshold: float, violated: bool) -> None:
    existing = connection.execute(
        "SELECT id FROM alerts WHERE device_id = %s AND metric = %s AND status = 'open' LIMIT 1",
        (device_id, metric),
    ).fetchone()
    if violated and existing is None:
        connection.execute(
            "INSERT INTO alerts(device_id, metric, value, threshold) VALUES (%s, %s, %s, %s)",
            (device_id, metric, value, threshold),
        )


def acknowledge_alert(alert_id: int) -> bool:
    with connect() as connection:
        result = connection.execute(
            "UPDATE alerts SET status = 'acknowledged', acknowledged_at = %s WHERE id = %s AND status = 'open' RETURNING id",
            (datetime.now(timezone.utc), alert_id),
        ).fetchone()
        return result is not None
