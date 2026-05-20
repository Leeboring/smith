"""Tools for work permit lifecycle management.

Each tool is a LangChain @tool so the LLM can invoke it directly.
In production these would call a real backend service; here we provide
functional stubs that return structured results for the LLM to reason over.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from langchain_core.tools import tool

from smith.agents.state import PermitStatus, PermitType, RiskLevel


@tool
def create_permit(
    permit_type: str,
    work_description: str,
    location: str,
    applicant_id: str,
    planned_start: str,  # ISO 8601 datetime
    planned_end: str,    # ISO 8601 datetime
) -> dict:
    """创建一张危险作业许可证。

    Args:
        permit_type: 作业类型 (hot_work/confined_space/height_work/electrical/excavation/blind_plate/lifting)
        work_description: 作业内容描述
        location: 作业区域/装置
        applicant_id: 申请人ID
        planned_start: 计划开始时间 (ISO 8601)
        planned_end: 计划结束时间 (ISO 8601)

    Returns:
        创建的许可证对象
    """
    # stub implementation
    permit_id = f"PTW-{datetime.now().strftime('%Y%m%d')}-{hash(work_description) % 10000:04d}"
    return {
        "permit_id": permit_id,
        "permit_type": permit_type,
        "status": PermitStatus.DRAFT.value,
        "work_description": work_description,
        "location": location,
        "applicant_id": applicant_id,
        "planned_start": planned_start,
        "planned_end": planned_end,
        "created_at": datetime.now().isoformat(),
        "required_approvals": _default_approvers(permit_type),
    }


@tool
def assess_risk(
    permit_type: str,
    work_steps: list[str],
    location_conditions: str = "",
) -> dict:
    """对作业进行JSA(Job Safety Analysis)风险研判。

    Args:
        permit_type: 作业类型
        work_steps: 作业步骤列表
        location_conditions: 现场条件描述(如: 存在可燃气体管道、通风不良等)

    Returns:
        JSA结果: 每个步骤的危险因素、风险等级、现有控制措施
    """
    risk_matrix = {
        "hot_work": [
            ("火花/熔渣飞溅", RiskLevel.HIGH, ["防火毯铺设", "灭火器就位", "可燃物清理"]),
            ("可燃气体聚集", RiskLevel.CRITICAL, ["气体检测(连续)", "通风措施", "防爆工具"]),
            ("烫伤/灼伤", RiskLevel.MEDIUM, ["PPE(焊接面罩/手套)", "警示标识"]),
        ],
        "confined_space": [
            ("缺氧/中毒", RiskLevel.CRITICAL, ["O₂/H₂S/CO检测(连续)", "强制通风", "救援三脚架"]),
            ("淹溺/掩埋", RiskLevel.HIGH, ["隔离上锁(LOTO)", "专人监护", "通讯设备"]),
            ("照明不足", RiskLevel.MEDIUM, ["防爆照明(≤12V)", "应急照明"]),
        ],
        "height_work": [
            ("坠落", RiskLevel.CRITICAL, ["安全带(100%系挂)", "生命线", "安全网"]),
            ("工具掉落", RiskLevel.HIGH, ["工具系绳", "隔离区/警示带", "下方禁止站人"]),
            ("脚手架坍塌", RiskLevel.CRITICAL, ["搭设验收", "限载标识", "每日检查"]),
        ],
    }
    steps_analysis = risk_matrix.get(permit_type, [
        ("通用风险", RiskLevel.MEDIUM, ["风险评估", "PPE", "监护人"]),
    ])
    return {
        "permit_type": permit_type,
        "work_steps": work_steps,
        "hazards": [
            {"step": f"步骤{i+1}: {step}", "hazard": h, "risk_level": rl.value, "controls": c}
            for i, step in enumerate(work_steps)
            for h, rl, c in [steps_analysis[min(i, len(steps_analysis)-1)]]
        ],
        "overall_risk": RiskLevel.HIGH.value,
        "assessed_at": datetime.now().isoformat(),
    }


@tool
def recommend_controls(permit_type: str, identified_hazards: list[str]) -> dict:
    """根据作业类型和已识别危险因素推荐安全控制措施。

    Args:
        permit_type: 作业类型
        identified_hazards: 已识别的危险因素列表

    Returns:
        分类控制措施(工程控制/管理控制/个人防护)
    """
    return {
        "engineering": [
            "气体检测仪连续监测",
            "强制通风/排风装置",
            "防火毯/防火屏障",
            "设备隔离上锁(LOTO)",
        ],
        "administrative": [
            "作业许可审批",
            "班前安全交底",
            "专人监护(不得离岗)",
            "每2小时气体复测",
            "应急响应预案就位",
        ],
        "ppe": [
            "安全帽",
            "防护眼镜/面罩",
            "阻燃工作服",
            "防砸安全鞋",
            "防毒面具(视风险)",
            "安全带(高处作业)",
        ],
    }


@tool
def approve_permit(permit_id: str, approver_id: str, decision: str, comments: str = "") -> dict:
    """审批作业许可证。

    Args:
        permit_id: 许可证ID
        approver_id: 审批人ID
        decision: 审批决定 (approved/rejected)
        comments: 审批意见

    Returns:
        审批结果
    """
    return {
        "permit_id": permit_id,
        "status": PermitStatus.APPROVED.value if decision == "approved" else PermitStatus.REJECTED.value,
        "approver_id": approver_id,
        "decision": decision,
        "comments": comments,
        "approved_at": datetime.now().isoformat(),
        "valid_until": (datetime.now() + timedelta(hours=8)).isoformat(),
        "conditions": [
            "作业前气体检测合格",
            "监护人全程在岗",
            "每2小时安全巡检",
        ],
    }


@tool
def close_permit(permit_id: str, site_restored: bool, gas_test_result: str = "", remarks: str = "") -> dict:
    """关闭/验收作业许可证。

    Args:
        permit_id: 许可证ID
        site_restored: 现场是否已恢复
        gas_test_result: 关闭前气体检测结果(如适用)
        remarks: 验收备注

    Returns:
        关闭结果
    """
    return {
        "permit_id": permit_id,
        "status": PermitStatus.CLOSED.value,
        "site_restored": site_restored,
        "gas_test_result": gas_test_result,
        "remarks": remarks,
        "closed_at": datetime.now().isoformat(),
        "closed_by": "system",
    }


# Simulated personnel certification database
_CERT_DB: dict[str, dict] = {
    "W001": {
        "name": "李明",
        "certs": {
            "焊接与热切割": "2027-06-15",
            "高处作业": "2026-12-01",
            "受限空间作业": "2027-03-20",
        },
    },
    "W002": {
        "name": "张强",
        "certs": {
            "受限空间作业": "2025-02-10",  # expired
            "气体检测": "2027-08-05",
        },
    },
    "W003": {
        "name": "王刚",
        "certs": {
            "电工进网作业": "2028-01-15",
            "高处作业": "2027-06-30",
        },
    },
}


@tool
def check_personnel_cert(worker_id: str, required_certs: list[str]) -> dict:
    """校验作业人员资质(特种作业操作证)。

    Args:
        worker_id: 人员ID
        required_certs: 所需资质列表(如: 焊接与热切割、高处作业、受限空间作业)

    Returns:
        资质校验结果（包含是否持证、是否过期、缺失证书等）
    """
    from datetime import datetime

    worker = _CERT_DB.get(worker_id)
    if worker is None:
        return {
            "worker_id": worker_id,
            "found": False,
            "error": f"人员 {worker_id} 不存在于系统中",
            "certs_held": [],
            "certs_required": required_certs,
            "all_valid": False,
            "missing_certs": required_certs,
            "expired_certs": [],
            "suggestion": "请核实人员ID是否正确，或为该人员建立资质档案",
        }

    held = worker["certs"]
    today = datetime.now().date()
    missing = [c for c in required_certs if c not in held]
    expired = [
        c for c in required_certs
        if c in held and datetime.strptime(held[c], "%Y-%m-%d").date() < today
    ]
    valid = [
        c for c in required_certs
        if c in held and datetime.strptime(held[c], "%Y-%m-%d").date() >= today
    ]

    return {
        "worker_id": worker_id,
        "worker_name": worker["name"],
        "found": True,
        "certs_held": list(held.keys()),
        "certs_required": required_certs,
        "all_valid": len(missing) == 0 and len(expired) == 0,
        "missing_certs": missing,
        "expired_certs": expired,
        "valid_certs": valid,
        "expiry_dates": held,
        "suggestion": (
            "资质合格，可进行作业" if (len(missing) == 0 and len(expired) == 0)
            else f"缺少证书: {missing}，过期证书: {expired}" if (missing and expired)
            else f"缺少证书: {missing}" if missing
            else f"证书已过期: {expired}"
        ),
    }


def _default_approvers(permit_type: str) -> list[dict]:
    match permit_type:
        case "hot_work":
            return [
                {"role": "area_owner", "name": "区域负责人"},
                {"role": "safety_officer", "name": "安全工程师"},
                {"role": "fire_watch", "name": "消防监护人"},
            ]
        case "confined_space":
            return [
                {"role": "area_owner", "name": "区域负责人"},
                {"role": "safety_officer", "name": "安全工程师"},
                {"role": "rescue_team", "name": "应急救援负责人"},
            ]
        case _:
            return [
                {"role": "area_owner", "name": "区域负责人"},
                {"role": "safety_officer", "name": "安全工程师"},
            ]
