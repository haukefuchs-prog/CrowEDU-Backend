from repositories.dashboard_repository import (
    get_latest_measurements,
    get_node_count,
    get_online_node_count,
    get_sensor_count,
    get_online_sensor_count,
    get_measurements
)

from repositories.device_repository import (
    get_primary_device
)

from repositories.warning_repository import (
    get_active_warning_count
)

def get_history(
    days=1,
    device_id="all"
):

    if device_id == "all":

        primary_device = get_primary_device()

        device_id = primary_device["device_id"]

    else:

        device_id = int(device_id)

    history = {
        "temperature": get_measurements(
            device_id,
            1,
            days
        ),

        "humidity": get_measurements(
            device_id,
            2,
            days
        )
    }

    return history

def get_dashboard(
    device_id="all"
):
    print(
        f"Dashboard device_id={device_id}"
    )
    device = get_primary_device()

    dashboard = {
        "temperature": None,
        "humidity": None,
        "nodes_online": get_online_node_count(),
        "nodes_total": get_node_count(),
        "sensors_online": get_online_sensor_count(),
        "sensors_total": get_sensor_count(),
        "warnings": get_active_warning_count(),

        "node_status": device["node_status"],
        "network_status": device["network_status"],
        "backend_status": device["backend_status"],
        "sensor_status": device["sensor_status"],

        "fw_version": device["fw_version"],
        "node_uptime_seconds":
            device["node_uptime_seconds"],
        "last_reboot":
            device["last_reboot"]
    }

    if device_id == "all":

        dashboard["temperature"] = None
        dashboard["humidity"] = None

    else:

        device_id = int(device_id)

        measurements = get_latest_measurements(
            device_id
        )

        for measurement in measurements:

            if measurement["sensor_type_id"] == 1:
                dashboard["temperature"] = measurement["value"]

            elif measurement["sensor_type_id"] == 2:
                dashboard["humidity"] = measurement["value"]

    return dashboard