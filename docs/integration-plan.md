# SMITH 与传统 IT 系统集成方案

## 总体思路

**SMITH 作为"智能壳"套在现有系统外面，不推倒重来。**

现有系统的数据库、爬虫数据、人工录入记录保持不变，SMITH 通过工具层（Tool Layer）和服务层（Service Layer）统一对接，Agent 逻辑和前端无需改动。

## 三层集成架构

```
┌─────────────────────────────────────────┐
│         SMITH Agent (智能壳)             │
│  对话 → 路由 → 工具调用 → 汇总回复       │
└──────────────┬──────────────────────────┘
               │ 工具层调用
┌──────────────▼──────────────────────────┐
│         Service Layer (新增)             │
│  统一数据服务，屏蔽底层数据源差异         │
└──────┬────────────┬────────────┬─────────┘
       │            │            │
┌──────▼──┐  ┌──────▼──┐  ┌──────▼────────┐
│ 爬虫数据 │  │ 人工录入 │  │ 现有业务数据库  │
│ (自动)   │  │ (手动)   │  │ (Oracle/MSSQL) │
└─────────┘  └─────────┘  └───────────────┘
```

## 第一层：工具对接现有数据

### 原则

当前 SMITH 的 `src/smith/tools/` 目录下所有工具返回的是硬编码模拟数据。对接时只需修改工具内部实现，改为调用真实的 Service，**接口签名不变，前端和 Agent 逻辑不变**。

### 示例：传感器数据查询

```python
# 现在（模拟数据）
@tool
def query_sensor_data(sensor_id: str | None = None, area: str = "") -> dict:
    return {"sensors": [硬编码列表...]}

# 之后（真实对接）
@tool
def query_sensor_data(sensor_id: str | None = None, area: str = "") -> dict:
    return sensor_service.query(sensor_id, area)
```

### 各工具对接目标

| 工具 | 对接数据源 | 说明 |
|------|-----------|------|
| `query_sensor_data` | 现有传感器数据库 / IoT 平台 API | 气体浓度、温度、压力等实时数据 |
| `check_threshold` | 同上 + 阈值配置表 | 基于真实阈值做告警判定 |
| `track_personnel` | 人员定位系统 | UWB/蓝牙/GPS 定位数据 |
| `geofence_check` | 电子围栏配置 + 人员定位 | 越界检测 |
| `create_permit` | 许可管理系统数据库 | 真实创建作业票 |
| `approve_permit` | 许可审批流程引擎 | 触发审批流转 |
| `check_personnel_cert` | 人员资质数据库 / HR 系统 | 特种作业证校验 |
| `generate_checklist` | 巡检标准库 | 按区域/类型生成检查表 |
| `create_finding` | 隐患管理系统 | 创建真实隐患记录 |
| `track_rectification` | 整改跟踪系统 | 查询真实整改进度 |

## 第二层：历史数据喂给知识库

### 数据分类与处理

| 数据类型 | 处理方式 | 用途 |
|----------|----------|------|
| 爬虫数据（法规更新、行业事故、天气/环境） | ETL → ChromaDB 向量库 | RAG 知识检索 |
| 人工录入（巡检记录、隐患台账、培训档案） | 结构化清洗 → SQL + 向量双写 | 趋势分析 + 相似案例匹配 |
| 业务数据库（许可记录、人员档案、传感器历史） | 直接查询，不做搬运 | 工具层实时读取 |

### 关键原则

> 能直查就不搬运，避免数据双写带来的一致性问题。

对于需要语义检索的数据（法规、案例、SOP），导入 ChromaDB 做向量化。对于需要精确查询的数据（许可状态、人员信息），通过 Service Layer 直连业务数据库。

### 向量化入库流程

```
历史数据 → 清洗去重 → 切片分段 → Embedding → ChromaDB
   │                      │
   ├── 爬虫：法规PDF     ├── 每段 500-1000 字
   ├── 人工：巡检记录     ├── 保留元数据（来源、日期、分类）
   └── 系统：事故报告     └── 定期增量更新
```

## 第三层：人工录入智能化改造

现有流程中需要人工手动录入的数据，SMITH 可以在三个环节介入：

### 录入前 —— 智能提示

- 打开录入表单时，Agent 根据上下文（区域、作业类型、历史数据）自动提示相关风险
- 例："该区域上个月出现过同类隐患，请注意检查"

### 录入中 —— 实时校验

- 检测输入内容的完整性和合理性
- 勾选"已整改"时检查是否有照片/签名等佐证材料，缺失则提醒
- 隐患等级与描述是否匹配（如"地面油污"不应标为"低风险"）

### 录入后 —— 自动分析

- 每周自动汇总人工录入数据，生成趋势报告
- 识别高频隐患类型、高发区域、整改周期异常
- 推送至安全管理人员

## Service Layer 代码建议

```
src/smith/services/
├── __init__.py
├── permit_service.py       # 已有：许可业务逻辑
├── inspection_service.py   # 已有：巡检业务逻辑
├── vision_service.py       # 已有：视觉分析
├── rag_service.py          # 已有：知识库检索
├── sensor_service.py       # 新增：对接传感器/IoT平台
├── personnel_service.py    # 新增：对接人员定位系统
├── knowledge_import.py     # 新增：历史数据导入工具
├── ruoyi_client.py         # 新增：若依 API 统一调用封装
└── data_source.py          # 新增：统一数据源配置
```

## 若依框架 + MySQL 对接策略

### 现状分析

现有系统基于若依（RuoYi）框架，数据库为 MySQL。若依框架自带：

- **REST API 自动生成** — 通过代码生成器，每张业务表已有标准 CRUD 接口（`/system/xxx/list`、`/system/xxx/{id}` 等）
- **权限体系** — `sys_user`、`sys_role`、`sys_dept` 与业务表关联
- **数据字典** — `sys_dict_data` 统管枚举值
- **统一的响应格式** — `{code: 200, data: {...}, msg: "操作成功"}`

### 对接方式：优先 API，备选直连

```
                 SMITH Service Layer
                        │
              ┌─────────┴─────────┐
              ▼                   ▼
       若依 REST API          MySQL 直连 (只读)
    (优先、低侵入)           (复杂查询备选)
```

| 场景 | 推荐方式 | 原因 |
|------|----------|------|
| 查询人员资质 | 调若依 API `GET /system/user/list` | 已有接口，带权限过滤 |
| 查询许可记录 | 调若依 API `GET /biz/permit/list` | 代码生成器已生成 |
| 统计近3年隐患趋势 | MySQL 直连 `SELECT ... GROUP BY` | 若依 API 不支持复杂聚合 |
| 查询部门树 | 调若依 API `GET /system/dept/list` | 若依已内置 |
| 批量导入历史数据 | MySQL 直连 + 分批读取 | 避免 API 超时 |

### ruoyi_client.py 示例

```python
# src/smith/services/ruoyi_client.py
import httpx
from smith.config import get_settings

class RuoYiClient:
    """若依框架 REST API 统一调用封装"""

    def __init__(self):
        settings = get_settings()
        self.base_url = settings.ruoyi_api_url  # 例: http://10.0.1.5:8080
        self.client = httpx.Client(timeout=30)
        # 若依需要登录态，通过 Header 传递或先调 /login
        self.token: str = ""

    def _get(self, path: str, params: dict | None = None) -> dict:
        resp = self.client.get(
            f"{self.base_url}{path}",
            params=params,
            headers={"Authorization": f"Bearer {self.token}"},
        )
        return resp.json()

    # ── 人员相关 ──
    def get_user_by_id(self, user_id: str) -> dict:
        """查人员信息 + 部门"""
        return self._get(f"/system/user/{user_id}")

    def list_users_by_dept(self, dept_id: str) -> list[dict]:
        """查某部门下所有人员"""
        r = self._get("/system/user/list", {"deptId": dept_id})
        return r.get("rows", [])

    # ── 许可相关 ──
    def list_permits(self, **filters) -> list[dict]:
        """查许可证列表（状态/类型/区域筛选）"""
        return self._get("/biz/permit/list", filters).get("rows", [])

    def get_permit(self, permit_id: str) -> dict:
        return self._get(f"/biz/permit/{permit_id}").get("data", {})

    # ── 巡检相关 ──
    def list_findings(self, **filters) -> list[dict]:
        """查隐患记录"""
        return self._get("/biz/finding/list", filters).get("rows", [])

    # ── 字典 ──
    def get_dict(self, dict_type: str) -> dict[str, str]:
        """获取若依数据字典（如隐患等级、作业类型）"""
        r = self._get(f"/system/dict/data/type/{dict_type}")
        return {d["dictValue"]: d["dictLabel"] for d in r.get("data", [])}
```

### MySQL 直连配置

复杂查询场景下直连只读，在 `config.py` 中已有 `SMITH_DATABASE_URL` 配置：

```bash
# .env
SMITH_DATABASE_URL=mysql+pymysql://readonly_user:password@10.0.1.5:3306/hse_db
SMITH_RUOYI_API_URL=http://10.0.1.5:8080
```

```python
# src/smith/storage/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from smith.config import get_settings

_engine = create_engine(get_settings().database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=_engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### 与 SMITH 工具的整合点

对照若依常见的业务表结构，工具对接映射：

| SMITH 工具 | 若依业务表（示例） | 对接方式 |
|------------|-------------------|----------|
| `check_personnel_cert` | `sys_user` + `biz_worker_cert` | API |
| `create_permit` | `biz_work_permit` | API |
| `approve_permit` | `biz_work_permit` + `sys_user` | API |
| `create_finding` | `biz_safety_finding` | API |
| `query_sensor_data` | `iot_sensor_data`（或 IoT 平台 API） | MySQL / 外部 API |
| `track_personnel` | `iot_personnel_location` | MySQL |
| `generate_checklist` | `biz_inspection_template` | API |

### 历史数据入向量库

若依 MySQL 中的历史数据导入 ChromaDB：

```
MySQL 业务表                           ChromaDB
─────────────                         ─────────
biz_safety_finding (隐患台账)    ──→  文档: "2023年储罐区油污隐患..."
biz_work_permit   (历史许可)     ──→  文档: "PTW-2023-xxx 动火作业..."
biz_accident_log  (事故记录)     ──→  文档: "2022年管道泄漏事故..."
sys_oss           (附件/照片)    ──→  待多模态模型支持后使用
```

`knowledge_import.py` 负责从 MySQL 分批读取 → 拼接文本 → Embedding → 写入 ChromaDB，支持增量更新。

每个 Service 封装一种数据源的访问逻辑，内部处理连接池、重试、缓存。工具层只调用 Service，不感知底层数据库类型和表结构。

## 实施顺序

| 阶段 | 内容 | 预期效果 |
|------|------|----------|
| **Week 1** | 对接传感器 + 人员定位，监测Agent跑真实数据 | 演示时可以展示真实的储罐区气体浓度、人员位置 |
| **Week 2** | 历史巡检记录导入 ChromaDB，知识Agent可检索相似案例 | "过去类似的隐患怎么处理的"能得到真实回答 |
| **Week 3** | 对接许可系统数据库，PermitAgent 办真票 | 作业许可全流程在 Agent 中闭环 |
| **后续** | 人工录入助手、周报自动生成、多模态分析 | 锦上添花，持续迭代 |

## 风险与注意事项

1. **数据安全** — Service Layer 对业务数据库只做只读查询，写入操作需经过审批确认
2. **性能** — 向量检索结果建议加 Redis 缓存，减少重复 Embedding 调用
3. **数据一致性** — 业务数据不做搬运，始终读源库，避免双写
4. **隐私保护** — 人员姓名、工号等敏感字段在向量化时做脱敏处理
