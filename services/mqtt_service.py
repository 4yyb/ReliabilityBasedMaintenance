import time
from datetime import datetime

import paho.mqtt.client as mqtt

from utils.database import update_daily_db

try:
    import streamlit as st
except Exception:
    st = None


# ================= KONFIGURASI MQTT =================
MQTT_BROKER = "10.14.41.225"
MQTT_PORT = 1773
MQTT_TOPIC = "iot-pergudangan/RnD/MaintenanceScheduling/+"
MQTT_USERNAME = "admin"
MQTT_PASSWORD = "password@123"


class WeigherState:
    def __init__(self):
        self.data = {
            "Line A": {"value": 0.0, "time": "Waiting..."},
            "Line B": {"value": 0.0, "time": "Waiting..."},
            "Line C": {"value": 0.0, "time": "Waiting..."},
            "Line D": {"value": 0.0, "time": "Waiting..."},
        }
        self.connection_status = "Connecting..."
        self.last_weight_state = {
            "Line A": "EMPTY",
            "Line B": "EMPTY",
            "Line C": "EMPTY",
            "Line D": "EMPTY",
        }
        self.minute_buffer = {
            "Line A": {"current_minute": None, "count": 0, "is_running_logged": False},
            "Line B": {"current_minute": None, "count": 0, "is_running_logged": False},
            "Line C": {"current_minute": None, "count": 0, "is_running_logged": False},
            "Line D": {"current_minute": None, "count": 0, "is_running_logged": False},
        }


def _process_message(state, payload, topic, write_to_db):
    parts = topic.split("/")
    if not parts:
        return

    line_name = parts[-1]

    if line_name not in state.data:
        if ":" in payload:
            line_name, val_str = payload.split(":", 1)
        else:
            return
    else:
        val_str = payload

    if ":" in payload:
        _, val_str = payload.split(":", 1)

    try:
        val = float(val_str)
    except ValueError:
        return

    if line_name not in state.data:
        return

    state.data[line_name]["value"] = val
    state.data[line_name]["time"] = datetime.now().strftime("%H:%M:%S")

    prev = state.last_weight_state[line_name]
    curr = "FULL" if val >= 45.0 else ("EMPTY" if val <= 2.0 else prev)

    if prev == "EMPTY" and curr == "FULL":
        state.last_weight_state[line_name] = "FULL"
        now_min = datetime.now().strftime("%H:%M")
        buf = state.minute_buffer[line_name]

        if buf["current_minute"] != now_min:
            buf.update({"current_minute": now_min, "count": 1, "is_running_logged": False})
            if write_to_db:
                update_daily_db(line_name, False)
        else:
            buf["count"] += 1
            if buf["count"] > 1 and not buf["is_running_logged"]:
                buf["is_running_logged"] = True
                if write_to_db:
                    update_daily_db(line_name, True)
    elif curr == "EMPTY":
        state.last_weight_state[line_name] = "EMPTY"


def _build_client(state, write_to_db):
    def on_connect(client, userdata, flags, rc, properties=None):
        if rc == 0:
            state.connection_status = "Connected"
            client.subscribe(MQTT_TOPIC, qos=0)
        else:
            state.connection_status = f"Error: {rc}"

    def on_message(client, userdata, msg):
        try:
            payload = msg.payload.decode()
            _process_message(state, payload, msg.topic, write_to_db)
        except Exception as exc:
            print(f"MQTT message error: {exc}")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if MQTT_USERNAME:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    try:
        client.max_inflight_messages_set(20)
        client.max_queued_messages_set(100)
    except Exception:
        pass
    return client


if st is not None:
    @st.cache_resource
    def start_mqtt_client(write_to_db=False):
        state = WeigherState()
        client = _build_client(state, write_to_db=write_to_db)
        try:
            client.connect(MQTT_BROKER, MQTT_PORT, keepalive=30)
            client.loop_start()
        except Exception:
            state.connection_status = "Disconnected"
        return state
else:
    def start_mqtt_client(write_to_db=False):
        state = WeigherState()
        client = _build_client(state, write_to_db=write_to_db)
        try:
            client.connect(MQTT_BROKER, MQTT_PORT, keepalive=30)
            client.loop_start()
        except Exception:
            state.connection_status = "Disconnected"
        return state


def run_collector_forever(reconnect_delay_sec=5):
    state = WeigherState()
    while True:
        client = _build_client(state, write_to_db=True)
        try:
            print(f"[collector] connecting to MQTT {MQTT_BROKER}:{MQTT_PORT}")
            client.connect(MQTT_BROKER, MQTT_PORT, keepalive=30)
            client.loop_forever()
        except KeyboardInterrupt:
            print("[collector] stopped by user")
            break
        except Exception as exc:
            print(f"[collector] connection error: {exc}")
            time.sleep(reconnect_delay_sec)
