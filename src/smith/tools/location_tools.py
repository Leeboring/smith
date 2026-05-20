"""Tools for personnel location tracking and geofencing."""

from __future__ import annotations

from datetime import datetime

from langchain_core.tools import tool


@tool
def track_personnel(
    area: str = "",
    worker_id: str = "",
) -> dict:
    """查询现场人员实时位置。

    Args:
        area: 区域名称(留空返回全部区域)
        worker_id: 指定人员ID(留空返回area下所有人员)

    Returns:
        人员位置列表
    """
    all_personnel = [
        {"id": "W001", "name": "李明", "role": "焊工", "area": "储罐区A1", "lat": 30.5123, "lng": 120.3456, "last_seen": datetime.now().isoformat(), "status": "in_zone"},
        {"id": "W002", "name": "张强", "role": "监护人", "area": "储罐区A1", "lat": 30.5125, "lng": 120.3458, "last_seen": datetime.now().isoformat(), "status": "in_zone"},
        {"id": "W003", "name": "王刚", "role": "电工", "area": "配电室B2", "lat": 30.5130, "lng": 120.3450, "last_seen": datetime.now().isoformat(), "status": "in_zone"},
        {"id": "W004", "name": "赵华", "role": "巡检员", "area": "装卸区C1", "lat": 30.5140, "lng": 120.3440, "last_seen": datetime.now().isoformat(), "status": "approaching_danger"},
    ]
    result = all_personnel
    if area:
        result = [p for p in result if area in p["area"]]
    if worker_id:
        result = [p for p in result if p["id"] == worker_id]
    return {
        "personnel": result,
        "total_count": len(result),
        "area_summary": _area_summary(result) if not worker_id else {},
        "queried_at": datetime.now().isoformat(),
    }


@tool
def geofence_check(
    zone_id: str = "",
    check_type: str = "all",  # all / intruders / headcount
) -> dict:
    """电子围栏检查: 检测人员是否进入危险/受限区域。

    Args:
        zone_id: 电子围栏区域ID(留空返回全部围栏状态)
        check_type: 检查类型
            - all: 全部信息
            - intruders: 仅返回未授权进入
            - headcount: 仅返回人数统计

    Returns:
        围栏检查结果
    """
    zones = [
        {
            "zone_id": "HAZ-ZONE-01",
            "name": "储罐区重大危险源",
            "level": "critical",
            "authorized_count": 5,
            "current_count": 6,
            "intruders": [
                {"id": "W004", "name": "赵华", "entered_at": datetime.now().isoformat(), "duration_min": 3},
            ],
            "status": "intrusion",
        },
        {
            "zone_id": "HAZ-ZONE-02",
            "name": "反应釜操作区",
            "level": "critical",
            "authorized_count": 3,
            "current_count": 2,
            "intruders": [],
            "status": "normal",
        },
        {
            "zone_id": "CAUTION-ZONE-01",
            "name": "装卸区限入区",
            "level": "warning",
            "authorized_count": 10,
            "current_count": 8,
            "intruders": [],
            "status": "normal",
        },
    ]
    result = zones
    if zone_id:
        result = [z for z in zones if z["zone_id"] == zone_id]
    if check_type == "intruders":
        return {"zones": [{"zone_id": z["zone_id"], "intruders": z["intruders"]} for z in result]}
    if check_type == "headcount":
        return {"zones": [{"zone_id": z["zone_id"], "current_count": z["current_count"], "authorized_count": z["authorized_count"]} for z in result]}
    return {"zones": result}


@tool
def get_area_safety_status(area: str) -> dict:
    """获取指定区域的安全综合状态(人员+传感器+围栏+票证)。

    Args:
        area: 区域名称

    Returns:
        区域安全综合状态
    """
    return {
        "area": area,
        "personnel_count": 5,
        "active_permits": 2,
        "active_alerts": 1,
        "geofence_status": "intrusion",
        "sensor_status": "warning",  # GAS-A2-001 可燃气体45%LEL
        "risk_level": "high",
        "summary": f"{area}当前存在可燃气体浓度偏高(45%LEL)和1名未授权人员进入, 建议立即核实",
        "checked_at": datetime.now().isoformat(),
    }


def _area_summary(personnel: list[dict]) -> dict:
    areas: dict[str, int] = {}
    for p in personnel:
        areas[p["area"]] = areas.get(p["area"], 0) + 1
    return {a: c for a, c in areas.items()}
