from flask import Flask, Response
from sensors.sht31 import read_sensor
from leds.led_controller import (
    green_on,
    red_on,
    yellow_on,
    blue_on,
    all_off
)

import time
import requests
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

import socket
import subprocess

app = Flask(__name__)

FW_VERSION = "rp_20261201"
NETWORK_TEST_HOST = "8.8.8.8"
NETWORK_TEST_PORT = 53

DEVICE_ID = None
TEMP_SENSOR_ID = None
HUM_SENSOR_ID = None

BACKEND_URL = "https://api.crowedu.de/api/v1/health"

BOOT_TIME = datetime.now(
    ZoneInfo("Europe/Berlin")
)

LAST_REBOOT = BOOT_TIME.strftime(
    "%Y-%m-%d %H:%M:%S"
)
NODE_STATUS = "starting"
NETWORK_STATUS = "unknown"
BACKEND_STATUS = "unknown"

SENSOR_STATUS = "unknown"

WARNING_ACTIVE = False

def get_serial_number():
    try:
        with open("/proc/cpuinfo", "r") as f:
            for line in f:
                if line.startswith("Serial"):
                    return line.split(":")[1].strip()
    except Exception:
        return "unknown"

    return "unknown"

SERIAL_NUMBER = get_serial_number()

def get_uptime_seconds():
    return int(
        (
            datetime.now(
                ZoneInfo("Europe/Berlin")
            ) - BOOT_TIME
        ).total_seconds()
    )


def get_wifi_rssi():
    try:
        result = subprocess.check_output(
            [
                "bash",
                "-c",
                "iwconfig wlan0 | grep 'Signal level'"
            ],
            text=True
        )

        return int(
            result.split("Signal level=")[1]
            .split(" ")[0]
        )

    except Exception:
        return -999


@app.route("/metrics")
def metrics():

    try:
        temperature, humidity = read_sensor()

        timestamp = datetime.now(
            ZoneInfo("Europe/Berlin")
        ).isoformat()

        data = f"""temperature_celsius {round(temperature, 2)}
humidity_percent {round(humidity, 2)}

node_status "{NODE_STATUS}"
network_test_host "{NETWORK_TEST_HOST}"
network_test_port {NETWORK_TEST_PORT}
network_status "{NETWORK_STATUS}"

backend_url "{BACKEND_URL}"
backend_status "{BACKEND_STATUS}"

serial_number "{SERIAL_NUMBER}"
node_name "{socket.gethostname()}"
fw_version "{FW_VERSION}"
node_uptime_seconds {get_uptime_seconds()}
wifi_rssi {get_wifi_rssi()}
last_reboot "{LAST_REBOOT}"
timestamp "{timestamp}"
"""

        return Response(
            data,
            mimetype="text/plain"
        )

    except Exception as e:

        timestamp = datetime.now(
            ZoneInfo("Europe/Berlin")
        ).isoformat()

        data = f"""node_name "{socket.gethostname()}"
fw_version "{FW_VERSION}"
error "{str(e)}"
timestamp "{timestamp}"
"""

        return Response(
            data,
            status=500,
            mimetype="text/plain"
        )



def boot_test():
    """LED-Test beim Einschalten"""

    all_off()

    red_on()
    time.sleep(0.5)

    yellow_on()
    time.sleep(0.5)

    green_on()
    time.sleep(0.5)

    blue_on()
    time.sleep(0.5)

    all_off()


def network_available():
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        return True
    except OSError:
        return False


def backend_available():

    try:

        response = requests.get(
            BACKEND_URL,
            timeout=5
        )

        if response.status_code == 200:

            data = response.json()

            return data.get("status") == "ok"

        return False

    except Exception as e:

        print("BACKEND ERROR:", e)

        return False

def set_red():
    all_off()
    red_on()


def set_red_blue():
    all_off()
    red_on()
    blue_on()


def set_green_blue():
    all_off()
    green_on()
    blue_on()


def wait_for_network():
    """Rot + blinkendes Blau"""
    global NETWORK_STATUS

    NETWORK_STATUS = "disconnected"

    red_on()

    state = False

    while not network_available():

        if state:
            blue_on()
        else:
            all_off()
            red_on()

        state = not state
        time.sleep(0.5)

    NETWORK_STATUS = "connected"
    set_red_blue()


def wait_for_backend():
    """Rot + Blau bis Backend OK"""
    global BACKEND_STATUS

    BACKEND_STATUS = "disconnected"

    set_red_blue()

    while not backend_available():
        time.sleep(2)

    BACKEND_STATUS = "connected"
    set_green_blue()

def state_network_lost():
    all_off()
    red_on()

def state_backend_lost():

    global BACKEND_STATUS

    BACKEND_STATUS = "disconnected"

    all_off()
    red_on()
    blue_on()

def state_online():

    global NODE_STATUS
    global BACKEND_STATUS
    global WARNING_ACTIVE

    NODE_STATUS = "online"
    BACKEND_STATUS = "connected"

    all_off()

    green_on()
    blue_on()

    if WARNING_ACTIVE:
        yellow_on()

def state_sensor_lost():

    global SENSOR_STATUS

    SENSOR_STATUS = "error"

    all_off()
    red_on()

def monitor_loop():

    blink_state = False

    while True:

        if SENSOR_STATUS == "error":

            state_sensor_lost()

        elif not network_available():

            if blink_state:

                all_off()
                red_on()
                blue_on()

            else:

                all_off()
                red_on()

            blink_state = not blink_state

        elif not backend_available():

            state_backend_lost()

        else:

            state_online()

        time.sleep(1)

def heartbeat_loop():

    while True:

        try:

            requests.post(
                "https://api.crowedu.de/api/v1/heartbeat",
                json={
                    "device_name": socket.gethostname()
                },
                timeout=5
            )

        except Exception as e:

            print(f"Heartbeat-Fehler: {e}")

        time.sleep(60)

def telemetry_loop():
    global WARNING_ACTIVE
    
    while True:

        try:

            response = requests.post(
                "https://api.crowedu.de/api/v1/telemetry",
                json={
                    "serial_number": SERIAL_NUMBER,
                    "node_name": socket.gethostname(),
                    "node_status": NODE_STATUS,
                    "network_status": NETWORK_STATUS,
                    "backend_status": BACKEND_STATUS,
                    "sensor_status": SENSOR_STATUS,
                    "fw_version": FW_VERSION,
                    "node_uptime_seconds": get_uptime_seconds(),
                    "last_reboot": LAST_REBOOT
                },
                timeout=5
            )

            data = response.json()

            WARNING_ACTIVE = data.get(
                "warning_active",
                False
            )

            print(
                "Warning active:",
                WARNING_ACTIVE
            )

        except Exception as e:

            print(
                f"Telemetry-Fehler: {e}"
            )

        time.sleep(60)

def register_node():

    try:
        response = requests.post(
            "https://api.crowedu.de/api/v1/devices/register",
            json={
                "name": socket.gethostname(),
                "serial_number": SERIAL_NUMBER,
                "device_type_id": 1
            },
            timeout=5
        )

        data = response.json()

        print(
            "Device registered:",
            data
        )

        return data["device_id"]

    except Exception as e:

        print(
            f"Device Registration Fehler: {e}"
        )

        return None

def register_sensor(
    device_id,
    name,
    sensor_type_id,
    unit_id
):

    try:

        response = requests.post(
            "https://api.crowedu.de/api/v1/sensors/register",
            json={
                "device_id": device_id,
                "name": name,
                "sensor_type_id": sensor_type_id,
                "unit_id": unit_id
            },
            timeout=5
        )

        data = response.json()

        print(
            "Sensor registered:",
            data
        )

        return data["sensor_id"]

    except Exception as e:

        print(
            f"Sensor Registration Fehler: {e}"
        )

        return None


def measurement_loop():

    global SENSOR_STATUS

    while True:

        if TEMP_SENSOR_ID is None:
            time.sleep(30)
            continue

        if HUM_SENSOR_ID is None:
            time.sleep(30)
            continue

        try:

            temperature, humidity = read_sensor()

            SENSOR_STATUS = "online"

            requests.post(
                "https://api.crowedu.de/api/v1/measurements",
                json={
                    "sensor_id": TEMP_SENSOR_ID,
                    "value": round(temperature, 2)
                },
                timeout=5
            )

            requests.post(
                "https://api.crowedu.de/api/v1/measurements",
                json={
                    "sensor_id": HUM_SENSOR_ID,
                    "value": round(humidity, 2)
                },
                timeout=5
            )

        except Exception:

            SENSOR_STATUS = "error"

        time.sleep(30)


if __name__ == "__main__":

    print("CrowEDU Boot Sequence")

    boot_test()

    print("Waiting for network...")
    wait_for_network()

    print("Waiting for backend...")
    wait_for_backend()

    DEVICE_ID = register_node()

    print("DEVICE ID:", DEVICE_ID)

    TEMP_SENSOR_ID = register_sensor(
        DEVICE_ID,
        "temperature",
        1,
        1
    )

    HUM_SENSOR_ID = register_sensor(
        DEVICE_ID,
        "humidity",
        2,
        2
    )

    print(
        "TEMP SENSOR ID:",
        TEMP_SENSOR_ID
    )

    print(
        "HUM SENSOR ID:",
        HUM_SENSOR_ID
    )

    print("Node online.")


    threading.Thread(
        target=telemetry_loop,
        daemon=True
    ).start()

    try:
        threading.Thread(
            target=monitor_loop,
            daemon=True
        ).start()

    except Exception as e:
        print("Monitor-Thread Fehler:", e)

    threading.Thread(
        target=measurement_loop,
        daemon=True
    ).start()

    threading.Thread(
        target=heartbeat_loop,
        daemon=True
    ).start()

    app.run(host="0.0.0.0", port=5000)