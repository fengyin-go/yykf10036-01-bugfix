"""research领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class ResearchService(BaseModuleService):
    MODULE = "research"
    ENTITY = "\u7814\u7a76\u8bfe\u9898"
    OPERATION_TERM = "\u5ba1\u6838\u7acb\u9879"
    LIST_FIELDS = ["\u7814\u7a76\u8bfe\u9898", "\u7814\u7a76\u6587\u7269", "\u7814\u7a76\u4eba\u5458", "\u7814\u7a76\u65b9\u6cd5", "\u8d77\u6b62\u65e5\u671f", "\u53d1\u8868\u60c5\u51b5", "\u7814\u7a76\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u7814\u7a76\u8bfe\u9898", "\u7814\u7a76\u6587\u7269", "\u7814\u7a76\u65b9\u6cd5"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6838", "\u5df2\u7acb\u9879", "\u5df2\u7ed3\u9898"]
    ACTION_RULES = {"\u5ba1\u6838\u7acb\u9879": "\u5df2\u7acb\u9879", "\u9000\u56de\u4fee\u6539": "\u8349\u7a3f", "\u7ed3\u9898\u5f52\u6863": "\u5df2\u7ed3\u9898"}
    NEGATIVE_ACTIONS = []

    def get_by_relic(self, relic_name:str) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("研究文物")==relic_name]

    def published_ratio(self) -> dict[str,Any]:
        rows = store.rows(self.MODULE)
        total = len(rows)
        published = sum(1 for row in rows if row.get("发表情况") and row.get("发表情况")!="未发表")
        return {"total":total,"published":published,"ratio":round(published/total*100,1) if total else 0}

    def method_usage(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        u: dict[str,int] = {}
        for row in rows:
            m = row.get("研究方法","未标注"); u[m]=u.get(m,0)+1
        return dict(sorted(u.items(),key=lambda kv:-kv[1]))

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "结题归档":
            if entry.get("发表情况") and entry.get("发表情况")=="未发表":
                return None, "课题发表情况未填写完整请先填写发表信息后再结题"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"]=target; entry["pending"]=target!=self.STATUS_ORDER[-1]
        entry["abnormal"]=action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
