"""restoration_plan领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class RestorationPlanService(BaseModuleService):
    MODULE = "restoration_plan"
    ENTITY = "\u65b9\u6848"
    OPERATION_TERM = "\u5ba1\u6279\u65b9\u6848"
    LIST_FIELDS = ["\u65b9\u6848\u7f16\u53f7", "\u6587\u7269\u540d\u79f0", "\u4fee\u590d\u76ee\u6807", "\u91c7\u7528\u6280\u672f", "\u9884\u8ba1\u5de5\u671f", "\u65b9\u6848\u7f16\u5236", "\u65b9\u6848\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u65b9\u6848\u7f16\u53f7", "\u6587\u7269\u540d\u79f0", "\u4fee\u590d\u76ee\u6807"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6279", "\u5df2\u6279\u51c6", "\u5df2\u7ec8\u6b62"]
    ACTION_RULES = {"\u5ba1\u6279\u65b9\u6848": "\u5df2\u6279\u51c6", "\u8c03\u6574\u65b9\u6848": "\u5f85\u5ba1\u6279", "\u7ec8\u6b62\u65b9\u6848": "\u5df2\u7ec8\u6b62"}
    NEGATIVE_ACTIONS = []

    def get_plans_by_relic(self, relic_name: str) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("文物名称") == relic_name]

    def get_approved_plans(self) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("status") == "已批准"]

    def technology_breakdown(self) -> dict[str, int]:
        rows = store.rows(self.MODULE)
        bd: dict[str, int] = {}
        for row in rows:
            t = row.get("采用技术", "未指定")
            bd[t] = bd.get(t, 0) + 1
        return dict(sorted(bd.items(), key=lambda kv: -kv[1]))

    def suggest_material_requisition(self, relic_name: str) -> dict[str, Any]:
        plans = self.get_plans_by_relic(relic_name)
        approved = [p for p in plans if p.get("status") == "已批准"]
        if not approved:
            return {"status": "no_plan", "message": f"文物「{relic_name}」无已批准的修复方案"}
        eval_rows = store.rows("condition_eval")
        evals = [e for e in eval_rows if e.get("文物名称") == relic_name and e.get("status") == "已确认"]
        disease_types = list(set(e.get("病害类型") for e in evals))
        return {"status": "ready", "relic": relic_name, "disease_types": disease_types,
                "suggested_materials": [f"{t}专用修复材料" for t in disease_types],
                "plan_id": approved[0].get("id")}

    def run_action(self, entry_id: int, action: str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "审批方案":
            relic_name = entry.get("文物名称", "")
            eval_rows = store.rows("condition_eval")
            confirmed = [e for e in eval_rows if e.get("文物名称") == relic_name and e.get("status") == "已确认"]
            if not confirmed:
                return None, f"文物「{relic_name}」尚无已确认的病害评估，方案不能审批"
        target = self.ACTION_RULES.get(action)
        if target is None:
            return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"] = target
        entry["pending"] = target != self.STATUS_ORDER[-1]
        entry["abnormal"] = action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
