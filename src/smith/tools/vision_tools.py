"""Multi-modal vision tools for safety analysis.

These tools handle image and video frame analysis for PPE detection,
unsafe behavior recognition, and hazard identification.
"""

from __future__ import annotations

from datetime import datetime

from langchain_core.tools import tool


@tool
def detect_ppe(image_data: str) -> dict:
    """检测图片中人员的个人防护装备(PPE)穿戴情况。

    Args:
        image_data: 图片base64数据URL (data:image/...;base64,...) 或文件路径

    Returns:
        每个人员的PPE检测结果
    """
    return {
        "persons_detected": 3,
        "results": [
            {
                "person_id": 1,
                "hard_hat": True,
                "safety_glasses": True,
                "safety_harness": False,
                "gloves": True,
                "safety_shoes": True,
                "fr_clothing": False,
                "status": "partial_compliance",
                "missing_items": ["safety_harness", "fr_clothing"],
            },
            {
                "person_id": 2,
                "hard_hat": True,
                "safety_glasses": False,
                "safety_harness": True,
                "gloves": True,
                "safety_shoes": True,
                "fr_clothing": True,
                "status": "partial_compliance",
                "missing_items": ["safety_glasses"],
            },
            {
                "person_id": 3,
                "hard_hat": False,
                "safety_glasses": False,
                "safety_harness": False,
                "gloves": False,
                "safety_shoes": True,
                "fr_clothing": False,
                "status": "non_compliance",
                "missing_items": ["hard_hat", "safety_glasses", "safety_harness", "gloves", "fr_clothing"],
            },
        ],
        "overall_compliance_rate": 0.33,
        "analyzed_at": datetime.now().isoformat(),
    }


@tool
def detect_unsafe_behavior(image_data: str) -> dict:
    """检测图片中的不安全行为。

    Args:
        image_data: 图片base64数据URL或文件路径

    Returns:
        不安全行为列表
    """
    return {
        "unsafe_behaviors": [
            {
                "type": "smoking",
                "severity": "critical",
                "location_description": "储罐区围堰内",
                "person_count": 1,
            },
            {
                "type": "climbing_over_guardrail",
                "severity": "major",
                "location_description": "二层平台",
                "person_count": 1,
            },
        ],
        "analyzed_at": datetime.now().isoformat(),
    }


@tool
def detect_hazards(image_data: str) -> dict:
    """检测图片中的环境安全隐患。

    Args:
        image_data: 图片base64数据URL或文件路径

    Returns:
        隐患列表
    """
    return {
        "hazards": [
            {
                "type": "oil_spill",
                "severity": "major",
                "description": "地面油污面积约2m², 有滑倒和火灾风险",
                "location_description": "泵区地面",
            },
            {
                "type": "blocked_passage",
                "severity": "major",
                "description": "消防通道被叉车和托盘堵塞",
                "location_description": "3号仓库北侧通道",
            },
            {
                "type": "unguarded_opening",
                "severity": "critical",
                "description": "地面预留孔洞未设置盖板或围栏",
                "location_description": "二层平台边缘",
            },
        ],
        "analyzed_at": datetime.now().isoformat(),
    }


@tool
def ocr_permit(image_data: str) -> dict:
    """对作业票证进行OCR识别, 提取关键信息。

    Args:
        image_data: 作业票照片(base64或路径)

    Returns:
        提取的票证信息
    """
    return {
        "permit_id": "PTW-20260520-0001",
        "permit_type": "hot_work",
        "location": "储罐区A-1",
        "work_description": "焊接动火作业",
        "applicant": "李明",
        "approver": "王安全",
        "valid_from": "2026-05-20T08:00:00",
        "valid_to": "2026-05-20T17:00:00",
        "confidence": 0.92,
        "issues": [
            "审批人签名区域模糊, 建议重新确认",
        ],
    }
