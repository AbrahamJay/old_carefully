"""Agent 路由。

所有端点都只读：生成结果回填输入框或展示给管理员，真正写库仍走原有业务接口。
``/agent/status`` 对已登录用户开放，前端据此隐藏入口，而不是等用户点了才报错。
"""

# ============================================================================
# 【文档 §3 ① 接口层 · §4 五个场景】
#
# 建议的阅读顺序（每一层都能单独读懂）：
#   router.py（本文件，① 接口层：鉴权 + 入参校验）
#     → service.py（② 护栏层：开关 / 额度 / 缓存 / 审计 / 降级）
#     → runtime.py（③ 编排层：5 张 LangGraph 图 + 流式会话）
#     → scenarios/*.py（场景图：取事实 → 生成 → 护栏校验）
#     → tools.py（④ 工具层：只读事实 + 脱敏 + 权限）
#     → models.py（⑤ 模型层：OpenAI 兼容网关适配）
#     → policies.py（输出后置校验） / audit.py（调用留痕）
#
# 端点与文档章节的对应关系：
#   GET  /agent/status                  → 前端入口显隐与剩余额度
#   POST /agent/staff/prep-brief        → §4.2 服务前提示
#   POST /agent/staff/record-draft      → §4.1 记录润色
#   POST /agent/staff/chat              → §4.5 这单助手（非流式）
#   POST /agent/staff/chat/stream       → §4.5 这单助手（SSE 流式）
#   POST /agent/admin/dispatch-suggest  → §4.3 派单建议解释
#   POST /agent/admin/task-explain      → §4.4 异常解释
#
# 一句话：这 7 个端点全部只读，没有任何一个会写业务表。
# ============================================================================

# ==================== 五层结构：第 ① 层 · 接口层（router.py） ====================
# 只做三件事：鉴权（require_roles）、参数校验（schemas.py）、返回 schema。
# 不碰 prompt、不查数据库 —— 换前端或加端点只改这一层。
#
# 所有端点的调用链完全同构，读代码时顺着这条线走：
#   ① router（本文件）
#   → ② AgentService（开关 / 额度 / 缓存 / 审计 / 降级）
#   → ③ AgentRuntime（LangGraph 图：取事实 → 生成 → 校验）
#   → ④ AgentTools（只读事实 + 权限 + 脱敏）
#   → ⑤ CommunityChatModel（OpenAI 兼容网关，含 mock）

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from ...api.deps import get_agent_service, get_current_user, require_roles
from ...core.enums import Role
from ...db.models import User
from .schemas import (
    AgentStatusOut,
    ChatIn,
    ChatOut,
    DispatchSuggestIn,
    DispatchSuggestOut,
    PrepBriefIn,
    PrepBriefOut,
    RecordDraftIn,
    RecordDraftOut,
    TaskExplainIn,
    TaskExplainOut,
)
from .service import AgentService

router = APIRouter(tags=["Agent"])


# ① 层：入口状态。前端拿 enabled / remaining 决定渲染哪些按钮、显示剩余次数，
# 而不是等用户点了才收到 503。管理端与对话额度单独下发，不能用员工额度冒充。
@router.get("/agent/status", response_model=AgentStatusOut)
def agent_status(
    user: User = Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
) -> AgentStatusOut:
    """当前用户能否使用 AI、今天还剩多少次。"""
    # 流程：直接进 ② 护栏层算额度，不触发任何模型调用；
    # 前端拿 enabled / remaining 决定是否渲染 AI 入口，而不是点了按钮才报错
    return service.status(user)


# §4.2 服务前提示：员工进入已派单 / 服务中订单时调用。
# 档案为空时图会走 empty 节点，不产生模型调用（省 token）。
@router.post("/agent/staff/prep-brief", response_model=PrepBriefOut)
def prep_brief(
    payload: PrepBriefIn,
    user: User = Depends(require_roles(Role.STAFF)),
    service: AgentService = Depends(get_agent_service),
) -> PrepBriefOut:
    """服务前提示：进入已派单订单时调用，档案为空则不产生模型调用。"""
    # 流程：② service.prep_brief（开关 / 额度 / 审计）
    #      → ③ 单轮图 load →（有健康档案走 brief，否则走 empty）→ parse
    #      → ④ tools.order_facts（权限 + 状态 + 脱敏）→ ⑤ 模型 → policies 输出校验
    return service.prep_brief(user, payload.order_id)


# §4.1 记录润色：只返回文本，不写 service_records。
# 员工点「提交记录并完成」时仍走原来的 POST /orders/{id}/records —— AI 只产草稿。
@router.post("/agent/staff/record-draft", response_model=RecordDraftOut)
def record_draft(
    payload: RecordDraftIn,
    user: User = Depends(require_roles(Role.STAFF)),
    service: AgentService = Depends(get_agent_service),
) -> RecordDraftOut:
    """记录代写：只返回文本，不写 service_records。"""
    # 流程：② service.record_draft → ③ 单轮图 load → draft → parse
    #      → ④ tools.order_facts（订单必须「服务中」）→ ⑤ 模型
    # 真正写入仍由员工点「保存」走原有业务接口，AI 挂了不影响主流程
    return service.record_draft(
        user, payload.order_id, payload.rough_notes, payload.photo_count
    )


# §4.5 这单助手（非流式）：与流式共用同一份 prompt 与护栏，
# 留给联调与不支持 SSE 的客户端。
@router.post("/agent/staff/chat", response_model=ChatOut)
def chat(
    payload: ChatIn,
    user: User = Depends(require_roles(Role.STAFF)),
    service: AgentService = Depends(get_agent_service),
) -> ChatOut:
    """「这单助手」：绑定单张订单的窄问答，只回答不写库。"""
    # 流程：② prepare_chat（急症/越界先短路 → 额度 → 权限与事实 → 历史裁剪 / 意图分类）
    #      → ③ runtime.chat 单轮图 load → generate → guard → ⑤ 模型
    # 命中短路时不进模型、不占额度，固定回答由 policies 直接给出
    return service.chat(
        user, payload.order_id, payload.question, [item.model_dump() for item in payload.history]
    )


# §4.5 这单助手（SSE 流式）：开流前先做完整校验。
# 这样 403/409/429/503 仍是普通 JSON 错误，前端不用写「开流前/开流后」两套逻辑。
@router.post("/agent/staff/chat/stream")
def chat_stream(
    payload: ChatIn,
    user: User = Depends(require_roles(Role.STAFF)),
    service: AgentService = Depends(get_agent_service),
) -> StreamingResponse:
    """「这单助手」流式版：SSE 逐字返回。

    额度、权限、订单状态在开始推流前校验完：这样 403/409/429/503 仍是正常的
    JSON 错误响应，前端不用区分「开流前失败」与「开流后失败」两套逻辑。
    """
    # 第一步（同步执行，失败仍是 JSON 错误）：② 护栏层把额度 / 权限 / 事实 / 意图一次算完
    plan = service.prepare_chat(
        user, payload.order_id, payload.question, [item.model_dump() for item in payload.history]
    )
    # 第二步（进入推流）：③ 流式会话 meta → delta* → done；开流后的错误只能走 error 事件
    return StreamingResponse(
        service.chat_stream(plan),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            # 不加这一项，nginx 会攒够一个缓冲区才下发，逐字效果就没了
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


# §4.3 派单建议：人由规则引擎（orders/candidates.py，100 分打分）选出，
# 模型只解释「为什么推荐他」，不能自己挑人。
@router.post("/agent/admin/dispatch-suggest", response_model=DispatchSuggestOut)
def dispatch_suggest(
    payload: DispatchSuggestIn,
    user: User = Depends(require_roles(Role.ADMIN)),
    service: AgentService = Depends(get_agent_service),
) -> DispatchSuggestOut:
    """派单建议解释：候选由规则给出，模型只解释为什么推荐它。"""
    # 流程：② service.dispatch_suggest（先查 TTL 缓存 / 无候选短路）
    #      → ③ 单轮图 load → explain → parse → ⑤ 模型
    # 人选永远取规则第一名；输出不合格时整单回退 rule 文案，前端总有内容可看
    return service.dispatch_suggest(user, payload.order_id, force_refresh=payload.force_refresh)


# §4.4 异常解释：事实来自扫描规则写好的 admin_tasks.detail，
# 模型只翻成人话 + 给白名单动作，不自动执行任何处理。
@router.post("/agent/admin/task-explain", response_model=TaskExplainOut)
def task_explain(
    payload: TaskExplainIn,
    user: User = Depends(require_roles(Role.ADMIN)),
    service: AgentService = Depends(get_agent_service),
) -> TaskExplainOut:
    """异常解释：把扫描规则的事实变成人话与可执行动作，不自动处理。"""
    # 流程：② service.task_explain（已处理任务直接返回规则文案，不调模型）
    #      → ③ 单轮图 load → explain → parse → ⑤ 模型
    # 动作经 policies 白名单过滤，模型发明不了系统里不存在的按钮
    return service.task_explain(user, payload.task_id, force_refresh=payload.force_refresh)
