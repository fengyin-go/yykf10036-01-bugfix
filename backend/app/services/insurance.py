"""insurance领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class InsuranceService(BaseModuleService):
    MODULE = "insurance"
    ENTITY = "\u4fdd\u9669\u5355"
    OPERATION_TERM = "\u786e\u8ba4\u6295\u4fdd"
    LIST_FIELDS = ["\u4fdd\u9669\u5355\u53f7", "\u627f\u4fdd\u6587\u7269", "\u4fdd\u989d", "\u4fdd\u9669\u671f\u9650", "\u627f\u4fdd\u516c\u53f8", "\u767b\u8bb0\u65e5\u671f", "\u4fdd\u9669\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u4fdd\u9669\u5355\u53f7", "\u627f\u4fdd\u6587\u7269", "\u4fdd\u989d"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u786e\u8ba4", "\u5df2\u6295\u4fdd", "\u5df2\u5230\u671f"]
    ACTION_RULES = {"\u786e\u8ba4\u6295\u4fdd": "\u5df2\u6295\u4fdd", "\u7eed\u4fdd\u529e\u7406": "\u8349\u7a3f", "\u7ec8\u6b62\u4fdd\u9669": "\u5df2\u5230\u671f"}
    NEGATIVE_ACTIONS = []

    def get_insurances_by_relic(self, relic_name:str) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("承保文物")==relic_name]

    def total_coverage(self) -> dict[str,Any]:
        rows = store.rows(self.MODULE)
        total = len(rows); active = sum(1 for row in rows if row.get("status")=="已投保")
        total_amount = sum(float(row.get("保额",0)) for row in rows)
        return {"total_policies":total,"active":active,"total_coverage":total_amount}

    def check_expiring(self) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        warning = []
        for row in rows:
            if row.get("status")=="已投保":
                period = str(row.get("保险期限",""))
                warning.append({"id":row["id"],"relic":row.get("承保文物"),"period":period})
        return warning

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "确认投保":
            relic_name = entry.get("承保文物","")
            reg_rows = store.rows("relic_registry")
            if not any(r.get("文物名称")==relic_name and r.get("status")=="已登记" for r in reg_rows):
                return None, f"文物「{relic_name}」尚未完成登记必须是已登记文物才能投保"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"] = target; entry["pending"] = target != self.STATUS_ORDER[-1]
        entry["abnormal"] = action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
