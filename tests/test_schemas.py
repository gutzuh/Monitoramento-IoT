from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from iot_monitor.schemas import TelemetryMessage


def valid_payload() -> dict:
    return {
        "schemaVersion": 1,
        "deviceId": "motor-demo-01",
        "observedAt": datetime.now(timezone.utc).isoformat(),
        "sequence": 1,
        "measurements": {"temperatureC": 22.5, "currentA": 1.1, "state": "running"},
    }


def test_accepts_valid_telemetry() -> None:
    telemetry = TelemetryMessage.model_validate(valid_payload())
    assert telemetry.measurements.temperatureC == 22.5


def test_rejects_out_of_range_temperature() -> None:
    payload = valid_payload()
    payload["measurements"]["temperatureC"] = 999
    with pytest.raises(ValidationError):
        TelemetryMessage.model_validate(payload)


def test_rejects_unexpected_fields() -> None:
    payload = valid_payload()
    payload["admin"] = True
    with pytest.raises(ValidationError):
        TelemetryMessage.model_validate(payload)
