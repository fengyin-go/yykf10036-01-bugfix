"""internship领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class InternshipService(BaseModuleService):
    MODULE = "internship"
    ENTITY = "\u5b9e\u8bad\u8bb0\u5f55"
    OPERATION_TERM = "\u786e\u8ba4\u8003\u6838"
    LIST_FIELDS = ["\u5b9e\u8bad\u4e3b\u9898", "\u5b9e\u8bad\u5bf9\u8c61", "\u6307\u5bfc\u6559\u5e08", "\u5b9e\u8bad\u65e5\u671f", "\u5b9e\u8bad\u5185\u5bb9", "\u8003\u6838\u7ed3\u679c", "\u5b9e\u8bad\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u5b9e\u8bad\u4e3b\u9898", "\u5b9e\u8bad\u5bf9\u8c61", "\u6307\u5bfc\u6559\u5e08"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u8003\u6838", "\u5df2\u901a\u8fc7", "\u9700\u91cd\u4fee", "\u5df2\u5b8c\u6210"]
    ACTION_RULES = {"\u786e\u8ba4\u8003\u6838": "\u5df2\u901a\u8fc7", "\u5b89\u6392\u91cd\u4fee": "\u8349\u7a3f", "\u5173\u95ed\u8bb0\u5f55": "\u5df2\u5b8c\u6210"}
    NEGATIVE_ACTIONS = ["\u5b89\u6392\u91cd\u4fee"]

    def pass_rate(self) -> dict[str,Any]:
        rows = store.rows(self.MODULE)
        total = len(rows)
        passed = sum(1 for row in rows if row.get("status")=="已通过")
        retake = sum(1 for row in rows if row.get("status")=="需重修")
        return {"total":total,"passed":passed,"retake":retake,"rate":round(passed/total*100,1) if total else 0}

    def by_mentor(self, mentor:str) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if mentor in str(row.get("指导教师",""))]

    def topic_breakdown(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        bd: dict[str,int] = {}
        for row in rows:
            t = row.get("实训主题","未命名"); bd[t]=bd.get(t,0)+1
        return dict(sorted(bd.items(),key=lambda kv:-kv[1]))

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "确认考核":
            if not entry.get("考核结果") or entry.get("考核结果")=="待考核":
                return None, "考核结果未填写无法确认考核"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"]=target; entry["pending"]=target!=self.STATUS_ORDER[-1]
        entry["abnormal"]=action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
