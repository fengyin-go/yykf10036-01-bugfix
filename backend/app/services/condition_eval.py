"""condition_eval领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class ConditionEvalService(BaseModuleService):
    MODULE = "condition_eval"
    ENTITY = "\u8bc4\u4f30\u5355"
    OPERATION_TERM = "\u786e\u8ba4\u8bc4\u4f30"
    LIST_FIELDS = ["\u6587\u7269\u540d\u79f0", "\u75c5\u5bb3\u7c7b\u578b", "\u53d7\u635f\u7a0b\u5ea6", "\u68c0\u6d4b\u65b9\u6cd5", "\u8bc4\u4f30\u65e5\u671f", "\u8bc4\u4f30\u4eba\u5458", "\u8bc4\u4f30\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u6587\u7269\u540d\u79f0", "\u75c5\u5bb3\u7c7b\u578b", "\u53d7\u635f\u7a0b\u5ea6"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u786e\u8ba4", "\u5df2\u786e\u8ba4", "\u5df2\u8fc7\u671f"]
    ACTION_RULES = {"\u786e\u8ba4\u8bc4\u4f30": "\u5df2\u786e\u8ba4", "\u8865\u5145\u68c0\u6d4b": "\u8349\u7a3f", "\u6807\u8bb0\u8fc7\u671f": "\u5df2\u8fc7\u671f"}
    NEGATIVE_ACTIONS = []

    SEVERITY_MAP = {"轻微": 1, "中度": 2, "严重": 3, "危急": 4}

    def severity_score(self, entry_id: int) -> int:
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return 0
        return self.SEVERITY_MAP.get(entry.get("受损程度", ""), 0)

    def disease_type_breakdown(self) -> dict[str, int]:
        rows = store.rows(self.MODULE)
        bd: dict[str, int] = {}
        for row in rows:
            d = row.get("病害类型", "其他")
            bd[d] = bd.get(d, 0) + 1
        return dict(sorted(bd.items(), key=lambda kv: -kv[1]))

    def get_evals_by_relic(self, relic_name: str) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("文物名称") == relic_name]

    def get_confirmed_evals(self) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("status") == "已确认"]

    def run_action(self, entry_id: int, action: str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "确认评估" and entry.get("受损程度") == "危急":
            entry["pending"] = True; entry["abnormal"] = True
            return entry, "危急病害评估已确认，请立即生成修复方案并触发风险防控通知"
        target = self.ACTION_RULES.get(action)
        if target is None:
            return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"] = target
        entry["pending"] = target != self.STATUS_ORDER[-1]
        entry["abnormal"] = action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
