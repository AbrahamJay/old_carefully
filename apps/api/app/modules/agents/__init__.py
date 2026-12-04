"""Agent 模块：LLM 辅助能力（记录代写、服务前提示）。

统一底座（阶段五起生效，阶段七复用）：
- ``models.py``：自写 ``BaseChatModel`` 适配 OpenAI 兼容网关，httpx 只出现在这里；
- ``runtime.py``：LangGraph 图编排的唯一入口，单轮场景也是图；
- ``tools.py``：只读事实层，阶段七绑定给模型时复用同一份定义；
- ``policies.py``：脱敏、急症红线、结构校验与医疗措辞后置检查；
- ``audit.py``：每次模型调用写入 ``agent_actions``，失败也留痕；
- ``service.py`` / ``router.py``：开关、配额与 ``/agent/*`` 端点。

图只产出文本，任何写操作仍走原有业务接口，AI 不可用时主流程不受影响。
"""

# ============================================================================
# 【阅读地图】配合 docs/简历项目说明-old_carefully.md 的 §3（五层结构）/ §4（五个场景）
#
# 请求从外到内的顺序（括号里是注释中出现的编号）：
#   router.py    ① 接口层：7 个端点，全部只读，只做鉴权与入参校验
#   service.py   ② 护栏层：开关 / 额度 / 缓存 / 审计 / 降级 / SSE 生成器
#   runtime.py   ③ 编排层：5 张图 + 流式会话的唯一入口
#   scenarios/   ④ 场景图：record_draft(§4.1) / prep_brief(§4.2) /
#                dispatch_suggest(§4.3) / task_explain(§4.4) / chat(§4.5)
#   tools.py     工具层：只读事实 + 权限 + 脱敏，图内拿不到数据库 Session
#   models.py    ⑤ 模型层：OpenAI 兼容网关适配（含 mock 与流式）
#
# 横切关注点：
#   policies.py  输出后置校验：数字溯源、医疗红线、敏感片段截断
#   prompts.py   带版本号的 prompt 模板（改措辞就升版本）
#   audit.py     每次模型调用落一行 agent_actions（独立事务、只存摘要）
#   schemas.py   请求 / 响应的 pydantic 模型
#
# 一句话：模型只在 ⑤ 层出现，其余四层都是工程 —— AI 项目的难点在这里。
# ============================================================================

from __future__ import annotations

import warnings

from langchain_core._api.deprecation import LangChainPendingDeprecationWarning

# 第三方 langgraph 在导入期会抛一条与业务无关的 pending deprecation 警告，
# 每次启动/跑测试都会刷屏，这里只屏蔽这一条，不影响其它告警。
# 必须在导入 langchain_core 之后再注册：它会在自己导入时把该类别恢复为 default。
warnings.filterwarnings(
    "ignore",
    message=r"The default value of `allowed_objects` will change.*",
    category=LangChainPendingDeprecationWarning,
)

from .service import AgentService

__all__ = ["AgentService"]
