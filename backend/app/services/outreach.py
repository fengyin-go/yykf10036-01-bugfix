"""outreach领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class OutreachService(BaseModuleService):
    MODULE = "outreach"
    ENTITY = "\u6d3b\u52a8"
    OPERATION_TERM = "\u5ba1\u6279\u6d3b\u52a8"
    LIST_FIELDS = ["\u6d3b\u52a8\u4e3b\u9898", "\u53d7\u4f17\u7fa4\u4f53", "\u6d3b\u52a8\u5f62\u5f0f", "\u4e3e\u529e\u65e5\u671f", "\u53c2\u4e0e\u4eba\u6570", "\u5ba3\u4f20\u6e20\u9053", "\u6d3b\u52a8\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u6d3b\u52a8\u4e3b\u9898", "\u53d7\u4f17\u7fa4\u4f53", "\u6d3b\u52a8\u5f62\u5f0f"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6279", "\u5df2\u5f00\u5c55", "\u5df2\u603b\u7ed3"]
    ACTION_RULES = {"\u5ba1\u6279\u6d3b\u52a8": "\u5df2\u5f00\u5c55", "\u8c03\u6574\u65b9\u6848": "\u8349\u7a3f", "\u603b\u7ed3\u5f52\u6863": "\u5df2\u603b\u7ed3"}
    NEGATIVE_ACTIONS = []

    def total_audience(self) -> dict[str,Any]:
        rows = store.rows(self.MODULE)
        conducted = [row for row in rows if row.get("status")=="已开展"]
        total = len(rows)
        audience = sum(int(row.get("参与人数",0)) for row in rows)
        return {"total_events":total,"conducted":len(conducted),"total_audience":audience}

    def channel_breakdown(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        bd: dict[str,int] = {}
        for row in rows:
            c = row.get("宣传渠道","未知"); bd[c]=bd.get(c,0)+1
        return dict(sorted(bd.items(),key=lambda kv:-kv[1]))

    def audience_distribution(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        d: dict[str,int] = {}
        for row in rows:
            a = row.get("受众群体","未知"); d[a]=d.get(a,0)+1
        return dict(sorted(d.items(),key=lambda kv:-kv[1]))

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "总结归档":
            if not entry.get("参与人数") or int(entry.get("参与人数",0)) <= 0:
                return None, "参与人数不能为空或为零请填写实际参与情况后总结"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"]=target; entry["pending"]=target!=self.STATUS_ORDER[-1]
        entry["abnormal"]=action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
