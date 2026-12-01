from flask import Blueprint, request, jsonify

from services.device_service import (
    register_device,
    get_device_details,
    get_devices_service
)

devices_bp = Blueprint(
    "devices",
    __name__
)

@devices_bp.route(
    "/devices/register",
    methods=["POST"]
)
def device_register():

    data = request.get_json()

    result = register_device(data)

    return jsonify(result)


@devices_bp.route(
    "/devices/<int:device_id>",
    methods=["GET"]
)
def device_details(device_id):

    result = get_device_details(
        device_id
    )

    result["last_seen"] = result[
        "last_seen"
    ].strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    result["last_reboot"] = result[
        "last_reboot"
    ].strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    return jsonify(result)

@devices_bp.route(
    "/devices",
    methods=["GET"]
)
def devices():

    return jsonify(
        get_devices_service()
    )