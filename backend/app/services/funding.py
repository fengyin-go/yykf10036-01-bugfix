"""funding领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class FundingService(BaseModuleService):
    MODULE = "funding"
    ENTITY = "\u8d44\u91d1\u5355"
    OPERATION_TERM = "\u5ba1\u6279\u62e8\u4ed8"
    LIST_FIELDS = ["\u8d44\u91d1\u7f16\u53f7", "\u8d44\u91d1\u6765\u6e90", "\u62e8\u4ed8\u91d1\u989d", "\u4f7f\u7528\u9879\u76ee", "\u62e8\u4ed8\u65e5\u671f", "\u7ed3\u4f59\u60c5\u51b5", "\u8d44\u91d1\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u8d44\u91d1\u7f16\u53f7", "\u8d44\u91d1\u6765\u6e90", "\u62e8\u4ed8\u91d1\u989d"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6279", "\u5df2\u62e8\u4ed8", "\u5df2\u7ed3\u7b97"]
    ACTION_RULES = {"\u5ba1\u6279\u62e8\u4ed8": "\u5df2\u62e8\u4ed8", "\u51bb\u7ed3\u8d44\u91d1": "\u8349\u7a3f", "\u7ed3\u7b97\u5173\u95ed": "\u5df2\u7ed3\u7b97"}
    NEGATIVE_ACTIONS = ["\u51bb\u7ed3\u8d44\u91d1"]

    def total_allocated(self) -> dict[str,Any]:
        rows = store.rows(self.MODULE)
        total = len(rows)
        allocated = sum(1 for row in rows if row.get("status")=="已拨付")
        total_amount = sum(float(row.get("拨付金额",0)) for row in rows if row.get("status")=="已拨付")
        return {"total_funds":total,"allocated_count":allocated,"total_amount":total_amount}

    def by_source(self, source:str) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if source in str(row.get("资金来源",""))]

    def get_funds_for_project(self, project:str) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if project in str(row.get("使用项目",""))]

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "审批拨付":
            if float(entry.get("拨付金额",0)) <= 0:
                return None, "拨付金额必须大于零才能审批"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"]=target; entry["pending"]=target!=self.STATUS_ORDER[-1]
        entry["abnormal"]=action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
