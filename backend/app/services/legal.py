"""legal领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class LegalService(BaseModuleService):
    MODULE = "legal"
    ENTITY = "\u6cd5\u89c4"
    OPERATION_TERM = "\u8bc4\u4f30\u5f71\u54cd"
    LIST_FIELDS = ["\u6cd5\u89c4\u540d\u79f0", "\u53d1\u5e03\u673a\u6784", "\u751f\u6548\u65e5\u671f", "\u6d89\u53ca\u6761\u6b3e", "\u5f71\u54cd\u8bc4\u4f30", "\u8ffd\u8e2a\u4eba\u5458", "\u6cd5\u89c4\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u6cd5\u89c4\u540d\u79f0", "\u53d1\u5e03\u673a\u6784", "\u6d89\u53ca\u6761\u6b3e"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u8bc4\u4f30", "\u5df2\u8bc4\u4f30", "\u5df2\u843d\u5b9e"]
    ACTION_RULES = {"\u8bc4\u4f30\u5f71\u54cd": "\u5df2\u8bc4\u4f30", "\u843d\u5b9e\u63aa\u65bd": "\u5f85\u8bc4\u4f30", "\u5173\u95ed\u8ffd\u8e2a": "\u5df2\u843d\u5b9e"}
    NEGATIVE_ACTIONS = []

    def agency_summary(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        s: dict[str,int] = {}
        for row in rows:
            a = row.get("发布机构","未知"); s[a]=s.get(a,0)+1
        return dict(sorted(s.items(),key=lambda kv:-kv[1]))

    def impacts_on_module(self, module_name:str) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if module_name in str(row.get("涉及条款",""))]

    def get_assessed_regulations(self) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("status")=="已评估"]

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "评估影响":
            if not entry.get("影响评估") or entry.get("影响评估")=="待评估":
                return None, "尚未完成影响评估分析请先评估再提交"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"]=target; entry["pending"]=target!=self.STATUS_ORDER[-1]
        entry["abnormal"]=action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
