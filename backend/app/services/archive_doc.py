"""archive_doc领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class ArchiveDocService(BaseModuleService):
    MODULE = "archive_doc"
    ENTITY = "\u6863\u6848"
    OPERATION_TERM = "\u5ba1\u6838\u5f52\u6863"
    LIST_FIELDS = ["\u6863\u6848\u7f16\u53f7", "\u6863\u6848\u7c7b\u578b", "\u5173\u8054\u6587\u7269", "\u7f16\u5236\u65e5\u671f", "\u4fdd\u5b58\u671f\u9650", "\u5f52\u6863\u4eba\u5458", "\u6863\u6848\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u6863\u6848\u7f16\u53f7", "\u6863\u6848\u7c7b\u578b", "\u5173\u8054\u6587\u7269"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6838", "\u5df2\u5f52\u6863", "\u5df2\u8c03\u9605"]
    ACTION_RULES = {"\u5ba1\u6838\u5f52\u6863": "\u5df2\u5f52\u6863", "\u9000\u56de\u8865\u5145": "\u8349\u7a3f", "\u529e\u7406\u8c03\u9605": "\u5df2\u8c03\u9605"}
    NEGATIVE_ACTIONS = []

    def type_breakdown(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        bd: dict[str,int] = {}
        for row in rows:
            t = row.get("档案类型","未分类"); bd[t]=bd.get(t,0)+1
        return dict(sorted(bd.items(),key=lambda kv:-kv[1]))

    def get_by_relic(self, relic_name:str) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("关联文物")==relic_name]

    def check_retention_expired(self) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        expired = []
        for row in rows:
            if row.get("status")=="已归档":
                expired.append({"id":row["id"],"archive_no":row.get("档案编号"),"retention":str(row.get("保存期限",""))})
        return expired

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "审核归档":
            relic = entry.get("关联文物","")
            reg_rows = store.rows("relic_registry")
            if not any(r.get("文物名称")==relic for r in reg_rows):
                return None, f"关联文物「{relic}」在文物登记中不存在请先登记文物"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"]=target; entry["pending"]=target!=self.STATUS_ORDER[-1]
        entry["abnormal"]=action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
