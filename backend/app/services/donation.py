"""donation领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class DonationService(BaseModuleService):
    MODULE = "donation"
    ENTITY = "\u6350\u8d60\u5355"
    OPERATION_TERM = "\u5ba1\u6838\u63a5\u6536"
    LIST_FIELDS = ["\u6350\u8d60\u65b9", "\u6350\u8d60\u6587\u7269", "\u8bc4\u4f30\u4ef7\u503c", "\u6350\u8d60\u65e5\u671f", "\u63a5\u6536\u5355\u4f4d", "\u4f7f\u7528\u65b9\u5411", "\u6350\u8d60\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u6350\u8d60\u65b9", "\u6350\u8d60\u6587\u7269", "\u8bc4\u4f30\u4ef7\u503c"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6838", "\u5df2\u63a5\u6536", "\u5df2\u516c\u793a"]
    ACTION_RULES = {"\u5ba1\u6838\u63a5\u6536": "\u5df2\u63a5\u6536", "\u9000\u56de\u6838\u5b9e": "\u8349\u7a3f", "\u516c\u793a\u8bb0\u5f55": "\u5df2\u516c\u793a"}
    NEGATIVE_ACTIONS = []

    def total_valuation(self) -> dict[str,Any]:
        rows = store.rows(self.MODULE)
        total = len(rows)
        received = sum(1 for row in rows if row.get("status") in ("已接收","已公示"))
        total_value = sum(float(row.get("评估价值",0)) for row in rows if row.get("status") in ("已接收","已公示"))
        return {"total_donations":total,"received":received,"total_value":total_value}

    def donor_summary(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        s: dict[str,int] = {}
        for row in rows:
            d = row.get("捐赠方","未知"); s[d]=s.get(d,0)+1
        return dict(sorted(s.items(),key=lambda kv:-kv[1]))

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "审核接收":
            if float(entry.get("评估价值",0)) <= 0:
                return None, "评估价值必须大于零才能接收"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"]=target; entry["pending"]=target!=self.STATUS_ORDER[-1]
        entry["abnormal"]=action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
