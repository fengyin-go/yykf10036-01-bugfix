"""transportation领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class TransportationService(BaseModuleService):
    MODULE = "transportation"
    ENTITY = "\u8fd0\u8f93\u5355"
    OPERATION_TERM = "\u5ba1\u6838\u8fd0\u8f93"
    LIST_FIELDS = ["\u8fd0\u8f93\u7f16\u53f7", "\u6587\u7269\u540d\u79f0", "\u8d77\u8fd0\u5730\u70b9", "\u76ee\u7684\u5730", "\u8fd0\u8f93\u65b9\u5f0f", "\u62a4\u9001\u4eba\u5458", "\u8fd0\u8f93\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u8fd0\u8f93\u7f16\u53f7", "\u6587\u7269\u540d\u79f0", "\u8d77\u8fd0\u5730\u70b9"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6838", "\u8fd0\u8f93\u4e2d", "\u5df2\u9001\u8fbe"]
    ACTION_RULES = {"\u5ba1\u6838\u8fd0\u8f93": "\u8fd0\u8f93\u4e2d", "\u9014\u4e2d\u62a5\u544a": "\u5f85\u5ba1\u6838", "\u786e\u8ba4\u9001\u8fbe": "\u5df2\u9001\u8fbe"}
    NEGATIVE_ACTIONS = []

    def mode_summary(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        s: dict[str,int] = {}
        for row in rows:
            m = row.get("运输方式","未指定"); s[m] = s.get(m,0)+1
        return dict(sorted(s.items(),key=lambda kv:-kv[1]))

    def active_transports(self) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("status")=="运输中"]

    def delivered_for_relic(self, relic_name:str) -> bool:
        rows = store.rows(self.MODULE)
        return any(row.get("文物名称")==relic_name and row.get("status")=="已送达" for row in rows)

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "确认送达": entry["pending"] = False
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"] = target; entry["pending"] = target != self.STATUS_ORDER[-1]
        entry["abnormal"] = action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
