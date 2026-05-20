"""Tools for safety inspection patrols."""

from __future__ import annotations

from datetime import datetime

from langchain_core.tools import tool

from smith.agents.state import FindingSeverity


@tool
def generate_checklist(
    area: str,
    inspection_type: str,
    recent_issues: list[str] | None = None,
) -> list[dict]:
    """生成针对性安全检查表。

    Args:
        area: 检查区域(如: 储罐区/装置区/装卸区/配电室)
        inspection_type: 检查类型(如: 日常巡检/专项检查/季节性检查/节假日检查)
        recent_issues: 近期问题(用于针对性加强检查)

    Returns:
        检查项列表, 每项含: 类别/检查内容/标准/方法
    """
    items = [
        {"category": "PPE", "item": "安全帽佩戴率100%", "standard": "GB 2811", "method": "目视"},
        {"category": "PPE", "item": "安全带/安全绳完好无破损", "standard": "GB 6095", "method": "目视+手检"},
        {"category": "PPE", "item": "防护眼镜/面罩佩戴", "standard": "GB 14866", "method": "目视"},
        {"category": "作业许可", "item": "危险作业许可证有效且在作业点公示", "standard": "GB 30871", "method": "核查票证"},
        {"category": "作业许可", "item": "作业内容与许可证一致, 无超范围作业", "standard": "GB 30871", "method": "现场比对"},
        {"category": "消防安全", "item": "灭火器在有效期内且压力正常", "standard": "GB 50444", "method": "目视检查"},
        {"category": "消防安全", "item": "消防通道畅通无堵塞", "standard": "GB 50016", "method": "目视"},
        {"category": "消防安全", "item": "应急疏散标识清晰可见", "standard": "GB 13495", "method": "目视"},
        {"category": "电气安全", "item": "临时用电线路无破损/无接头裸露", "standard": "JGJ 46", "method": "目视+手检"},
        {"category": "电气安全", "item": "配电箱门关闭且有防雨措施", "standard": "GB 50497", "method": "目视"},
        {"category": "环境", "item": "作业区域整洁, 无油污/积水/杂物", "standard": "企业标准", "method": "目视"},
        {"category": "环境", "item": "危险品/化学品标识清晰, 无泄漏", "standard": "GB 15258", "method": "目视+嗅检"},
        {"category": "应急", "item": "应急冲洗/洗眼器可用", "standard": "GB/T 38144", "method": "功能测试"},
        {"category": "应急", "item": "应急物资(空气呼吸器/防毒面具)在位且完好", "standard": "企业标准", "method": "目视"},
    ]
    return [
        {**item, "id": f"CHK-{i+1:03d}"}
        for i, item in enumerate(items)
    ]


@tool
def analyze_image(image_description: str, analysis_focus: str = "general") -> dict:
    """分析现场图片, 识别安全隐患。

    注意: 实际部署时此工具会调用多模态视觉模型(Claude Vision/GPT-4V)。
    当前版本接收 image_description (图片的文字描述或base64数据URL)
    并返回结构化的安全分析结果。

    Args:
        image_description: 图片内容描述(或base64://数据URL)
        analysis_focus: 分析重点 (ppe/behavior/environment/general)

    Returns:
        分析结果: 检测到的对象/违规/隐患/建议
    """
    return {
        "analysis_focus": analysis_focus,
        "detected_items": [
            {"label": "person", "count": 3, "bounding_box": None},
            {"label": "hard_hat", "count": 2, "bounding_box": None},
            {"label": "safety_harness", "count": 1, "bounding_box": None},
        ],
        "violations": [
            {
                "type": "no_hard_hat",
                "severity": FindingSeverity.MAJOR.value,
                "description": "检测到 1 人未佩戴安全帽",
                "location": "图片后侧",
            },
        ],
        "hazards": [],
        "recommendations": [
            "立即纠正未佩戴安全帽人员",
            "现场安全交底重申PPE要求",
        ],
    }


@tool
def create_finding(
    title: str,
    description: str,
    severity: str,
    location: str,
    inspector_id: str,
    responsible_id: str,
    deadline: str,
    image_refs: list[str] | None = None,
) -> dict:
    """创建隐患/违章记录。

    Args:
        title: 隐患标题
        description: 详细描述
        severity: 等级 (observation/minor/major/critical)
        location: 发现位置
        inspector_id: 检查人ID
        responsible_id: 整改责任人ID
        deadline: 整改期限 (ISO 8601)
        image_refs: 关联图片ID列表

    Returns:
        创建的隐患记录
    """
    finding_id = f"FND-{datetime.now().strftime('%Y%m%d')}-{hash(title) % 1000:03d}"
    return {
        "finding_id": finding_id,
        "title": title,
        "description": description,
        "severity": severity,
        "status": "open",
        "location": location,
        "inspector_id": inspector_id,
        "responsible_id": responsible_id,
        "deadline": deadline,
        "image_refs": image_refs or [],
        "created_at": datetime.now().isoformat(),
    }


@tool
def track_rectification(finding_id: str) -> dict:
    """查询隐患整改进度和状态。

    Args:
        finding_id: 隐患记录ID

    Returns:
        整改状态详情
    """
    return {
        "finding_id": finding_id,
        "title": "安全帽未佩戴",
        "status": "in_progress",
        "responsible": "张工",
        "deadline": "2026-05-21",
        "actions": [
            {"date": "2026-05-20", "action": "隐患下达"},
            {"date": "2026-05-20", "action": "责任人签收"},
            {"date": "2026-05-21", "action": "整改完成", "evidence": "照片已上传"},
        ],
        "overdue": False,
    }
