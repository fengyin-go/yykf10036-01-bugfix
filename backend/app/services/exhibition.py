"""exhibition领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class ExhibitionService(BaseModuleService):
    MODULE = "exhibition"
    ENTITY = "\u5c55\u54c1"
    OPERATION_TERM = "\u5ba1\u6279\u5c55\u51fa"
    LIST_FIELDS = ["\u5c55\u54c1\u540d\u79f0", "\u5c55\u51fa\u5730\u70b9", "\u8d77\u6b62\u65e5\u671f", "\u5c55\u5385\u6761\u4ef6", "\u8d23\u4efb\u4eba", "\u8fd0\u8f93\u65b9\u5f0f", "\u5c55\u51fa\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u5c55\u54c1\u540d\u79f0", "\u5c55\u51fa\u5730\u70b9", "\u8d77\u6b62\u65e5\u671f"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6279", "\u5c55\u51fa\u4e2d", "\u5df2\u64a4\u5c55"]
    ACTION_RULES = {"\u5ba1\u6279\u5c55\u51fa": "\u5c55\u51fa\u4e2d", "\u8c03\u6574\u6761\u4ef6": "\u8349\u7a3f", "\u6267\u884c\u64a4\u5c55": "\u5df2\u64a4\u5c55"}
    NEGATIVE_ACTIONS = []

    def venue_summary(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        s: dict[str,int] = {}
        for row in rows:
            v = row.get("展出地点","未指定"); s[v] = s.get(v,0)+1
        return dict(sorted(s.items(),key=lambda kv:-kv[1]))

    def active_exhibits(self) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("status")=="展出中"]

    def check_transport_ready(self, exhibit_id:int) -> dict[str,Any]:
        entry = store.find(self.MODULE, exhibit_id)
        if entry is None: return {"ok":False}
        relic = entry.get("展品名称","")
        trans_rows = store.rows("transportation")
        matched = [t for t in trans_rows if t.get("文物名称")==relic and t.get("status")=="已送达"]
        return {"ok":len(matched)>0,"transport_count":len(matched),"relic":relic}

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "审批展出":
            transport = self.check_transport_ready(entry_id)
            if not transport["ok"]: return None, f"展品「{transport['relic']}」运输尚未确认送达不能展出"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"] = target; entry["pending"] = target != self.STATUS_ORDER[-1]
        entry["abnormal"] = action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
