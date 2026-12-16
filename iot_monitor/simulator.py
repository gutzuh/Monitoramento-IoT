import json
import math
import os
import random
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

from iot_monitor.config import DEVICE_ID, MQTT_HOST, MQTT_PASSWORD, MQTT_PORT, MQTT_USERNAME


def main() -> None:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="iot-demo-simulator")
    if MQTT_USERNAME:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=30)
            client.loop_start()
            break
        except OSError:
            print("Waiting for MQTT broker...")
            time.sleep(2)

    sequence = int(os.getenv("START_SEQUENCE", "0"))
    print(f"Publishing demo telemetry for {DEVICE_ID}; Ctrl+C to stop")
    try:
        while True:
            sequence += 1
            # Deterministic cycles occasionally cross demo thresholds to showcase alerts.
            temperature = 59 + 5 * math.sin(sequence / 8) + (18 if sequence % 45 in range(0, 7) else 0)
            current = 3.2 + 0.8 * math.sin(sequence / 5) + (6 if sequence % 60 in range(0, 5) else 0)
            payload = {
                "schemaVersion": 1,
                "deviceId": DEVICE_ID,
                "observedAt": datetime.now(timezone.utc).isoformat(),
                "sequence": sequence,
                "measurements": {
                    "temperatureC": round(temperature + random.uniform(-0.4, 0.4), 2),
                    "currentA": round(max(0, current + random.uniform(-0.15, 0.15)), 2),
                    "state": "running",
                },
            }
            client.publish(f"telemetry/{DEVICE_ID}", json.dumps(payload), qos=1)
            print(json.dumps(payload))
            time.sleep(2)
    except KeyboardInterrupt:
        pass
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
