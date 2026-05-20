"""Tools for real-time risk monitoring and alerting."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from langchain_core.tools import tool

# ── Internal helpers ─────────────────────────────────────────────────────────


def _sensor_registry() -> list[dict[str, Any]]:
    return [
        {"id": "GAS-A1-001", "type": "可燃气体", "location": "储罐区A1", "value": 3.2, "unit": "%LEL", "threshold_hi": 25, "threshold_hihi": 50, "timestamp": datetime.now().isoformat()},
        {"id": "GAS-A1-002", "type": "H₂S", "location": "储罐区A1", "value": 1.5, "unit": "ppm", "threshold_hi": 10, "threshold_hihi": 20, "timestamp": datetime.now().isoformat()},
        {"id": "GAS-A2-001", "type": "可燃气体", "location": "反应釜区A2", "value": 45.0, "unit": "%LEL", "threshold_hi": 25, "threshold_hihi": 50, "timestamp": datetime.now().isoformat()},
        {"id": "TEMP-B1", "type": "温度", "location": "反应釜R101", "value": 185.0, "unit": "℃", "threshold_hi": 200, "threshold_hihi": 250, "timestamp": datetime.now().isoformat()},
        {"id": "PRESS-B1", "type": "压力", "location": "反应釜R101", "value": 1.2, "unit": "MPa", "threshold_hi": 1.6, "threshold_hihi": 2.0, "timestamp": datetime.now().isoformat()},
    ]


def _query_sensors(sensor_id: str | None = None, area: str = "") -> list[dict[str, Any]]:
    """Shared query logic — plain function, callable from other tools."""
    sensors = _sensor_registry()
    if sensor_id:
        return [s for s in sensors if s["id"] == sensor_id]
    if area:
        return [s for s in sensors if area in s["location"]]
    return sensors


def _alert_recommendation(level: str, sensor_type: str) -> str:
    if level == "normal":
        return "数值正常, 持续监测"
    if level == "warning":
        return f"{sensor_type}浓度接近报警阈值, 建议现场确认并加强通风"
    return f"{sensor_type}浓度已达危险水平, 立即停止作业并疏散人员"


# ── Tools ────────────────────────────────────────────────────────────────────


@tool
def query_sensor_data(sensor_id: str | None = None, area: str = "") -> dict:
    """查询传感器实时/历史数据。

    Args:
        sensor_id: 传感器ID(留空则返回area下所有传感器)
        area: 区域筛选(如: 储罐区/反应釜区)

    Returns:
        传感器数据列表
    """
    return {"sensors": _query_sensors(sensor_id, area)}


@tool
def check_threshold(sensor_id: str) -> dict:
    """检查传感器是否超阈值, 返回告警状态。

    Args:
        sensor_id: 传感器ID

    Returns:
        阈值检查结果
    """
    data = _query_sensors(sensor_id=sensor_id)
    if not data:
        return {"error": f"Sensor {sensor_id} not found"}
    sensor = data[0]
    value = sensor["value"]
    level = "normal"
    if value >= sensor.get("threshold_hihi", float("inf")):
        level = "critical"
    elif value >= sensor.get("threshold_hi", float("inf")):
        level = "warning"
    return {
        "sensor_id": sensor_id,
        "current_value": value,
        "unit": sensor["unit"],
        "threshold_hi": sensor["threshold_hi"],
        "threshold_hihi": sensor["threshold_hihi"],
        "level": level,
        "recommendation": _alert_recommendation(level, sensor["type"]),
    }


@tool
def create_alert(
    source: str,
    level: str,  # info/warning/critical
    message: str,
    location: str = "",
    suggested_action: str = "",
) -> dict:
    """创建一条实时告警。

    Args:
        source: 告警源(传感器ID/电子围栏区域/手动)
        level: 告警级别(info/warning/critical)
        message: 告警内容
        location: 告警位置
        suggested_action: 建议措施

    Returns:
        创建的告警对象
    """
    alert_id = f"ALT-{datetime.now().strftime('%Y%m%d%H%M%S')}-{hash(message) % 1000:03d}"
    return {
        "alert_id": alert_id,
        "source": source,
        "level": level,
        "message": message,
        "location": location,
        "suggested_action": suggested_action,
        "created_at": datetime.now().isoformat(),
        "acknowledged": False,
    }


@tool
def ack_alert(alert_id: str, operator_id: str, notes: str = "") -> dict:
    """确认/关闭告警。

    Args:
        alert_id: 告警ID
        operator_id: 操作员ID
        notes: 处理备注

    Returns:
        确认结果
    """
    return {
        "alert_id": alert_id,
        "acknowledged": True,
        "acknowledged_by": operator_id,
        "acknowledged_at": datetime.now().isoformat(),
        "notes": notes,
    }
