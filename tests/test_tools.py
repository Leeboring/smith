"""Test each tool in isolation — no LLM needed."""

from __future__ import annotations

import pytest

from smith.tools.permit_tools import (
    approve_permit,
    assess_risk,
    check_personnel_cert,
    close_permit,
    create_permit,
    recommend_controls,
)
from smith.tools.inspection_tools import (
    analyze_image,
    create_finding,
    generate_checklist,
    track_rectification,
)
from smith.tools.monitoring_tools import (
    ack_alert,
    check_threshold,
    create_alert,
    query_sensor_data,
)
from smith.tools.location_tools import (
    geofence_check,
    get_area_safety_status,
    track_personnel,
)
from smith.tools.vision_tools import detect_hazards, detect_ppe, detect_unsafe_behavior, ocr_permit


class TestPermitTools:
    def test_create_permit_returns_valid_structure(self):
        result = create_permit.invoke({
            "permit_type": "hot_work",
            "work_description": "管道焊接",
            "location": "储罐区A1",
            "applicant_id": "W001",
            "planned_start": "2026-05-20T08:00:00",
            "planned_end": "2026-05-20T17:00:00",
        })
        assert result["permit_id"].startswith("PTW-")
        assert result["status"] == "draft"
        assert len(result["required_approvals"]) >= 2

    def test_assess_risk_gen3_hazards(self):
        result = assess_risk.invoke({
            "permit_type": "confined_space",
            "work_steps": ["气体检测", "进入罐内", "清理作业"],
        })
        assert len(result["hazards"]) > 0
        assert any("缺氧" in h["hazard"] for h in result["hazards"])

    def test_recommend_controls_includes_ppe(self):
        result = recommend_controls.invoke({
            "permit_type": "hot_work",
            "identified_hazards": ["火花飞溅", "高温"],
        })
        assert "安全帽" in result["ppe"]

    def test_approve_permit(self):
        result = approve_permit.invoke({
            "permit_id": "PTW-20260520-0001",
            "approver_id": "APP001",
            "decision": "approved",
            "comments": "措施已落实，同意作业",
        })
        assert result["status"] == "approved"

    def test_close_permit(self):
        result = close_permit.invoke({
            "permit_id": "PTW-20260520-0001",
            "site_restored": True,
            "gas_test_result": "可燃气体 0%LEL",
        })
        assert result["status"] == "closed"

    def test_check_personnel_cert(self):
        result = check_personnel_cert.invoke({
            "worker_id": "W001",
            "required_certs": ["焊接与热切割", "高处作业"],
        })
        assert result["all_valid"] is True


class TestInspectionTools:
    def test_generate_checklist_has_14_items(self):
        result = generate_checklist.invoke({
            "area": "储罐区",
            "inspection_type": "日常巡检",
        })
        assert len(result) == 14
        assert all("category" in item for item in result)

    def test_analyze_image_detects_ppe_violation(self):
        result = analyze_image.invoke({
            "image_description": "现场3名工人, 其中1人未戴安全帽",
            "analysis_focus": "ppe",
        })
        assert len(result["violations"]) > 0

    def test_create_finding(self):
        result = create_finding.invoke({
            "title": "消防通道堵塞",
            "description": "3号仓库北侧消防通道被托盘堵塞",
            "severity": "major",
            "location": "3号仓库",
            "inspector_id": "INS001",
            "responsible_id": "W003",
            "deadline": "2026-05-21T17:00:00",
        })
        assert result["finding_id"].startswith("FND-")
        assert result["status"] == "open"

    def test_track_rectification(self):
        result = track_rectification.invoke({"finding_id": "FND-20260520-001"})
        assert not result["overdue"]


class TestMonitoringTools:
    def test_query_sensor_data_all(self):
        result = query_sensor_data.invoke({"area": ""})
        assert len(result["sensors"]) >= 4

    def test_query_sensor_data_by_id(self):
        result = query_sensor_data.invoke({"sensor_id": "GAS-A2-001"})
        assert result["sensors"][0]["type"] == "可燃气体"

    def test_check_threshold_normal(self):
        result = check_threshold.invoke({"sensor_id": "GAS-A1-001"})
        assert result["level"] == "normal"

    def test_check_threshold_warning(self):
        result = check_threshold.invoke({"sensor_id": "GAS-A2-001"})
        assert result["level"] == "warning"

    def test_create_and_ack_alert(self):
        alert = create_alert.invoke({
            "source": "GAS-A2-001",
            "level": "warning",
            "message": "可燃气体浓度 45%LEL",
            "location": "反应釜区A2",
        })
        assert alert["alert_id"].startswith("ALT-")

        ack = ack_alert.invoke({
            "alert_id": alert["alert_id"],
            "operator_id": "OPS001",
        })
        assert ack["acknowledged"] is True


class TestLocationTools:
    def test_track_personnel_all(self):
        result = track_personnel.invoke({"area": "", "worker_id": ""})
        assert result["total_count"] == 4

    def test_track_personnel_by_area(self):
        result = track_personnel.invoke({"area": "储罐区"})
        assert result["total_count"] == 2

    def test_geofence_detects_intrusion(self):
        result = geofence_check.invoke({"check_type": "all"})
        haz_zone = [z for z in result["zones"] if z["zone_id"] == "HAZ-ZONE-01"][0]
        assert len(haz_zone["intruders"]) > 0

    def test_get_area_safety_status(self):
        result = get_area_safety_status.invoke({"area": "储罐区A1"})
        assert result["risk_level"] == "high"


class TestVisionTools:
    def test_detect_ppe(self):
        result = detect_ppe.invoke({"image_data": "fake_base64"})
        assert result["persons_detected"] == 3
        assert result["overall_compliance_rate"] < 1.0

    def test_detect_unsafe_behavior(self):
        result = detect_unsafe_behavior.invoke({"image_data": "fake_base64"})
        assert len(result["unsafe_behaviors"]) == 2

    def test_detect_hazards(self):
        result = detect_hazards.invoke({"image_data": "fake_base64"})
        assert len(result["hazards"]) == 3

    def test_ocr_permit(self):
        result = ocr_permit.invoke({"image_data": "fake_base64"})
        assert result["permit_id"].startswith("PTW-")
        assert result["confidence"] > 0.9
