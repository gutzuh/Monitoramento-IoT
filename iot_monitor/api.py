from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, HTTPException, Query

from iot_monitor.database import acknowledge_alert, connect, init_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_database()
    yield


app = FastAPI(title="Industrial IoT Monitor", version="0.1.0", lifespan=lifespan)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/health/ready")
def readiness():
    try:
        with connect() as connection:
            connection.execute("SELECT 1")
    except Exception as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    return {"status": "ready"}


@app.get("/api/equipment")
def equipment():
    with connect() as connection:
        return connection.execute("SELECT device_id, name, location, state, last_seen FROM equipment ORDER BY name").fetchall()


@app.get("/api/equipment/{device_id}/latest")
def latest(device_id: str):
    with connect() as connection:
        row = connection.execute(
            "SELECT * FROM measurements WHERE device_id = %s ORDER BY observed_at DESC, sequence DESC LIMIT 1", (device_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="No telemetry for device")
    return row


@app.get("/api/equipment/{device_id}/measurements")
def measurements(
    device_id: str,
    start: datetime | None = Query(default=None, alias="from"),
    end: datetime | None = Query(default=None, alias="to"),
    limit: int = Query(default=100, ge=1, le=1000),
):
    end = end or datetime.now(timezone.utc)
    start = start or end - timedelta(hours=24)
    if start >= end:
        raise HTTPException(status_code=422, detail="from must be earlier than to")
    with connect() as connection:
        return connection.execute(
            """SELECT observed_at, sequence, temperature_c, current_a, state FROM measurements
               WHERE device_id = %s AND observed_at >= %s AND observed_at <= %s
               ORDER BY observed_at DESC LIMIT %s""",
            (device_id, start, end, limit),
        ).fetchall()


@app.get("/api/alerts")
def alerts(status: str = Query(default="open", pattern="^(open|acknowledged|all)$")):
    with connect() as connection:
        if status == "all":
            return connection.execute("SELECT * FROM alerts ORDER BY opened_at DESC LIMIT 200").fetchall()
        return connection.execute("SELECT * FROM alerts WHERE status = %s ORDER BY opened_at DESC LIMIT 200", (status,)).fetchall()


@app.post("/api/alerts/{alert_id}/acknowledge")
def acknowledge(alert_id: int):
    if not acknowledge_alert(alert_id):
        raise HTTPException(status_code=404, detail="Open alert not found")
    return {"status": "acknowledged", "id": alert_id}
