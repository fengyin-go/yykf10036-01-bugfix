"""expert_review领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class ExpertReviewService(BaseModuleService):
    MODULE = "expert_review"
    ENTITY = "\u4f1a\u5ba1\u8bb0\u5f55"
    OPERATION_TERM = "\u843d\u5b9e\u51b3\u8bae"
    LIST_FIELDS = ["\u4f1a\u5ba1\u4e3b\u9898", "\u53c2\u4e0e\u4e13\u5bb6", "\u4f1a\u5ba1\u65e5\u671f", "\u4f1a\u5ba1\u7ed3\u8bba", "\u5f85\u51b3\u4e8b\u9879", "\u8bb0\u5f55\u4eba\u5458", "\u4f1a\u5ba1\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u4f1a\u5ba1\u4e3b\u9898", "\u53c2\u4e0e\u4e13\u5bb6", "\u4f1a\u5ba1\u7ed3\u8bba"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u843d\u5b9e", "\u843d\u5b9e\u4e2d", "\u5df2\u843d\u5b9e"]
    ACTION_RULES = {"\u843d\u5b9e\u51b3\u8bae": "\u843d\u5b9e\u4e2d", "\u7533\u8bf7\u590d\u8bae": "\u5f85\u843d\u5b9e", "\u786e\u8ba4\u5b8c\u6210": "\u5df2\u843d\u5b9e"}
    NEGATIVE_ACTIONS = ["\u7533\u8bf7\u590d\u8bae"]

    def pending_resolutions(self) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("status")=="待落实"]

    def topic_breakdown(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        bd: dict[str,int] = {}
        for row in rows:
            t = row.get("会审主题","未命名"); bd[t]=bd.get(t,0)+1
        return dict(sorted(bd.items(),key=lambda kv:-kv[1]))

    def suggest_plan_revision(self, relic_name:str) -> dict[str,Any]:
        review_rows = store.rows(self.MODULE)
        relevant = [r for r in review_rows if relic_name in str(r.get("会审主题",""))]
        plan_rows = store.rows("restoration_plan")
        plans = [p for p in plan_rows if p.get("文物名称")==relic_name]
        return {"relic":relic_name,"pending_reviews":len(relevant),"active_plans":len(plans),
                "recommendation":"需依据会审结论调整修复方案" if relevant else "无需额外审查"}

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "落实决议":
            if not entry.get("会审结论") or not entry.get("待决事项"):
                return None, "会审结论和待决事项不能为空请完善会审信息后再落实"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"]=target; entry["pending"]=target!=self.STATUS_ORDER[-1]
        entry["abnormal"]=action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
