"""loan_manage领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class LoanManageService(BaseModuleService):
    MODULE = "loan_manage"
    ENTITY = "\u501f\u5c55\u5355"
    OPERATION_TERM = "\u5ba1\u6279\u501f\u5c55"
    LIST_FIELDS = ["\u501f\u5c55\u5355\u4f4d", "\u501f\u5c55\u6587\u7269", "\u501f\u5c55\u671f\u9650", "\u5f52\u8fd8\u65e5\u671f", "\u5ba1\u6279\u4eba\u5458", "\u5c55\u540e\u72b6\u6001", "\u501f\u5c55\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u501f\u5c55\u5355\u4f4d", "\u501f\u5c55\u6587\u7269", "\u501f\u5c55\u671f\u9650"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6279", "\u501f\u51fa\u4e2d", "\u5df2\u5f52\u8fd8"]
    ACTION_RULES = {"\u5ba1\u6279\u501f\u5c55": "\u501f\u51fa\u4e2d", "\u5ef6\u671f\u5904\u7406": "\u5f85\u5ba1\u6279", "\u786e\u8ba4\u5f52\u8fd8": "\u5df2\u5f52\u8fd8"}
    NEGATIVE_ACTIONS = []

    def overdue_loans(self) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        overdue = []
        for row in rows:
            if row.get("status")=="借出中":
                overdue.append({"id":row["id"],"relic":row.get("借展文物"),"return_date":row.get("归还日期","")})
        return overdue

    def unit_summary(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        s: dict[str,int] = {}
        for row in rows:
            u = row.get("借展单位","未知"); s[u]=s.get(u,0)+1
        return dict(sorted(s.items(),key=lambda kv:-kv[1]))

    def check_insurance_active(self, relic_name:str) -> bool:
        ins_rows = store.rows("insurance")
        return any(row.get("承保文物")==relic_name and row.get("status")=="已投保" for row in ins_rows)

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "审批借展":
            relic = entry.get("借展文物","")
            if not self.check_insurance_active(relic):
                return None, f"文物「{relic}」尚未投保请先在保险登记模块完成投保后再审批借展"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"]=target; entry["pending"]=target!=self.STATUS_ORDER[-1]
        entry["abnormal"]=action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
