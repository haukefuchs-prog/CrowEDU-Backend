from config.database import get_connection
from repositories.device_repository import (
    get_primary_device
)


def get_latest_measurements():

    primary_device = get_primary_device()

    if not primary_device:
        return []

    device_id = primary_device["device_id"]

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            s.sensor_type_id,
            m.value
        FROM sensors s

        JOIN measurements m
            ON m.sensor_id = s.sensor_id

        WHERE s.device_id = %s
        AND m.measurement_id IN (

            SELECT MAX(m2.measurement_id)

            FROM measurements m2

            JOIN sensors s2
                ON s2.sensor_id = m2.sensor_id

            WHERE s2.device_id = %s

            GROUP BY s2.sensor_id
        )
        """,
        (
            device_id,
            device_id
        )
    )

    result = cursor.fetchall()

    cursor.close()
    conn.close()

    return result

def get_sensor_count():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM sensors
        """
    )

    result = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    return result

def get_node_count():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM devices
        """
    )

    result = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    return result

def get_online_node_count():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM devices
        WHERE last_seen >= DATE_SUB(
            NOW(),
            INTERVAL 2 MINUTE
        )
        """
    )

    result = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    return result

def get_online_sensor_count():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM sensors
        WHERE last_seen >= DATE_SUB(
            NOW(),
            INTERVAL 2 MINUTE
        )
        """
    )

    result = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    return result

def get_measurements(
    device_id,
    sensor_type_id,
    days=1
):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            m.measured_at,
            m.value
        FROM measurements m

        JOIN sensors s
            ON s.sensor_id = m.sensor_id

        WHERE s.device_id = %s
        AND s.sensor_type_id = %s

        AND m.measured_at >= DATE_SUB(
            NOW(),
            INTERVAL %s DAY
        )

        ORDER BY m.measured_at
        """,
        (
            device_id,
            sensor_type_id,
            days
        )
    )

    result = cursor.fetchall()

    cursor.close()
    conn.close()

    return result