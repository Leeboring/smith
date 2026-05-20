"""Vector store for HSE knowledge base (regulations, SOPs, cases)."""

from __future__ import annotations

import logging

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_community.vectorstores import Chroma

from smith.config import get_settings

logger = logging.getLogger(__name__)

COLLECTION_NAME = get_settings().chroma_collection_name
PERSIST_DIR = get_settings().chroma_persist_dir


def build_vector_store(embeddings: Embeddings) -> Chroma:
    """Create or load the HSE knowledge vector store.

    Returns a Chroma instance that persists to disk.
    """
    store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=PERSIST_DIR,
    )

    if store._collection.count() == 0:
        logger.info("Vector store is empty, seeding with HSE regulations...")
        _seed_regulations(store)

    return store


_HSE_DOCS = [
    Document(
        page_content=(
            "GB 30871-2022 化学品生产单位特殊作业安全规范。动火作业: 在生产或使用可燃气体/可燃液体的区域, "
            "动火作业前必须进行可燃气体检测, 检测时间距动火开始时间不应超过30分钟。动火作业点周围15米范围内不得有可燃物排放。"
            "受限空间作业: 氧含量应在19.5%~23.5%之间, H₂S浓度不超过10mg/m³(6.6ppm), "
            "CO浓度不超过30mg/m³(24ppm)。作业前30分钟内必须进行气体检测。"
            "高处作业: 作业高度2m及以上为高处作业, 必须系挂安全带, 高挂低用。5级以上大风禁止露天高处作业。"
        ),
        metadata={"source": "GB 30871-2022", "category": "regulation", "type": "特殊作业安全规范"},
    ),
    Document(
        page_content=(
            "JSA (Job Safety Analysis) 工作安全分析: 将作业活动分解为若干个操作步骤, "
            "识别每个步骤中的危险有害因素, 评估风险等级, 制定风险控制措施。"
            "LEC法: D = L × E × C, 其中L为事故发生的可能性(0.1~10), E为暴露于危险环境的频率(0.5~10), "
            "C为发生事故产生的后果(1~100)。D值≥320为极度危险, 160~320为高度危险, 70~160为显著危险, "
            "20~70为一般危险, <20为稍有危险。"
            "3E原则: Engineering(工程技术) → Education(教育培训) → Enforcement(强制管理)。"
        ),
        metadata={"source": "HSE管理手册", "category": "methodology", "type": "风险分析方法"},
    ),
    Document(
        page_content=(
            "事故案例: 2018年某石化装置检修动火作业中, 因未检测可燃气体, 电焊火花引燃地沟内残留油气, "
            "造成3人死亡、2人受伤。教训: (1)动火前必须进行可燃气体检测; (2)地沟/地漏必须用防火毯覆盖;"
            "(3)监护人必须全程在岗并熟知应急预案; (4)作业前安全交底必须到位。"
        ),
        metadata={"source": "事故案例库", "category": "case", "type": "动火爆炸事故"},
    ),
    Document(
        page_content=(
            "ISO 45001:2018 职业健康安全管理体系: 组织应建立、实施并保持一个过程, 用于主动识别危险源、"
            "评价风险和确定控制措施。危险源辨识应考虑: 常规和非常规活动、所有进入工作场所人员(含承包商)、"
            "工作场所外的可能影响人员、工作场所附近由组织控制的作业活动、工作场所基础设施/设备/材料等。"
            "控制措施层级: 消除→替代→工程控制→管理控制→PPE。"
        ),
        metadata={"source": "ISO 45001:2018", "category": "regulation", "type": "管理体系标准"},
    ),
    Document(
        page_content=(
            "受限空间安全作业五条规定: 一、必须严格实行作业审批制度, 严禁擅自进入受限空间; "
            "二、必须做到先通风再检测后作业, 严禁通风检测不合格进入; "
            "三、必须配备个人防中毒窒息等防护装备, 设置安全警示标识, 严禁无防护措施作业; "
            "四、必须对作业人员进行安全培训, 严禁教育培训不合格上岗; "
            "五、必须制定应急措施, 现场配备应急装备, 严禁盲目施救。"
        ),
        metadata={"source": "安监总局令", "category": "regulation", "type": "受限空间作业规范"},
    ),
    Document(
        page_content=(
            "PPE选用标准: 安全帽(GB 2811): 进入施工/生产现场必须佩戴; "
            "安全鞋(GB 21148): 防砸/防刺穿/防静电; "
            "防护手套(GB/T 12624): 焊接使用皮革手套, 化学品使用耐酸碱手套; "
            "防护眼镜(GB 14866): 有飞溅/粉尘/辐射风险的场所; "
            "安全带(GB 6095): 2米以上高处作业必须使用全身式安全带; "
            "阻燃工作服(GB 8965.2): 动火/可能接触火焰的场所。"
        ),
        metadata={"source": "企业PPE管理规范", "category": "standard", "type": "PPE选用标准"},
    ),
    Document(
        page_content=(
            "电子围栏设置规范: 重大危险源区域必须设置电子围栏, 围栏边界距离危险设备至少3米。"
            "电子围栏分三级: 一级(红色-核心区): 仅持特殊作业票人员; "
            "二级(橙色-缓冲区): 仅授权人员; 三级(黄色-警戒区): 需登记进入。"
            "越界报警触发后, (1)系统自动记录越界人员、时间、位置; (2)现场声光报警器启动; "
            "(3)推送告警至安全管理人员; (4)越界人员定位标签振动提醒。"
        ),
        metadata={"source": "企业电子围栏规范", "category": "standard", "type": "电子围栏规范"},
    ),
]


def _seed_regulations(store: Chroma) -> None:
    texts = [doc.page_content for doc in _HSE_DOCS]
    metadatas = [doc.metadata for doc in _HSE_DOCS]
    store.add_texts(texts=texts, metadatas=metadatas)
    logger.info("Seeded %d HSE knowledge documents", len(texts))
