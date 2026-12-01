from flask import Blueprint, jsonify, request

from services.dashboard_service import (
    get_dashboard,
    get_history
)

dashboard_bp = Blueprint(
    "dashboard",
    __name__
)


@dashboard_bp.route(
    "/dashboard",
    methods=["GET"]
)
def dashboard():

    device_id = request.args.get(
        "device_id",
        "all"
    )

    return jsonify(
        get_dashboard(
            device_id
        )
    )

@dashboard_bp.route(
    "/history",
    methods=["GET"]
)
def history():

    days = int(
        request.args.get(
            "days",
            1
        )
    )

    device_id = request.args.get(
        "device_id",
        "all"
    )

    return jsonify(
        get_history(
            days,
            device_id
        )
    )
