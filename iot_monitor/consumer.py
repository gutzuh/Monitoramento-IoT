import json
import logging
import time

import paho.mqtt.client as mqtt
from pydantic import ValidationError

from iot_monitor.config import DEVICE_ID, MQTT_HOST, MQTT_PASSWORD, MQTT_PORT, MQTT_USERNAME
from iot_monitor.database import init_database, save_telemetry
from iot_monitor.schemas import TelemetryMessage

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("telemetry-consumer")


def main() -> None:
    while True:
        try:
            init_database()
            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="iot-consumer")
            if MQTT_USERNAME:
                client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

            def on_connect(client, _userdata, _flags, reason_code, _properties):
                if reason_code == 0:
                    client.subscribe("telemetry/+", qos=1)
                    logger.info("Connected; subscribed to telemetry/+")
                else:
                    logger.error("MQTT connect failed: %s", reason_code)

            def on_message(_client, _userdata, message):
                try:
                    payload = json.loads(message.payload)
                    telemetry = TelemetryMessage.model_validate(payload)
                    topic_device = message.topic.split("/", 1)[1]
                    if topic_device != telemetry.deviceId:
                        logger.warning("Topic device and payload device do not match")
                        return
                    if save_telemetry(telemetry):
                        logger.info("Stored telemetry from %s sequence=%s", telemetry.deviceId, telemetry.sequence)
                except (json.JSONDecodeError, ValidationError, ValueError) as error:
                    logger.warning("Rejected invalid telemetry: %s", error)
                except Exception:
                    logger.exception("Could not persist telemetry")

            client.on_connect = on_connect
            client.on_message = on_message
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=30)
            client.loop_forever(retry_first_connection=True)
        except Exception:
            logger.exception("Consumer connection failed; retrying soon")
            time.sleep(3)


if __name__ == "__main__":
    main()
