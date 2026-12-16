import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://iot:iot_local@localhost:5437/iot")
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")
DEVICE_ID = os.getenv("DEVICE_ID", "motor-demo-01")
TEMPERATURE_LIMIT_C = float(os.getenv("TEMPERATURE_LIMIT_C", "75"))
CURRENT_LIMIT_A = float(os.getenv("CURRENT_LIMIT_A", "8"))
