"""relic_registry领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class RelicRegistryService(BaseModuleService):
    MODULE = "relic_registry"
    ENTITY = "\u6587\u7269"
    OPERATION_TERM = "\u5ba1\u6838\u767b\u8bb0"
    LIST_FIELDS = ["\u6587\u7269\u540d\u79f0", "\u5e74\u4ee3", "\u6750\u8d28", "\u51fa\u571f\u5730\u70b9", "\u6536\u85cf\u5355\u4f4d", "\u6587\u7269\u7ea7\u522b", "\u767b\u8bb0\u65e5\u671f", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u6587\u7269\u540d\u79f0", "\u5e74\u4ee3", "\u6750\u8d28"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6838", "\u5df2\u767b\u8bb0", "\u5df2\u6ce8\u9500"]
    ACTION_RULES = {"\u5ba1\u6838\u767b\u8bb0": "\u5df2\u767b\u8bb0", "\u9000\u56de\u8865\u6b63": "\u8349\u7a3f", "\u6ce8\u9500\u6587\u7269": "\u5df2\u6ce8\u9500"}
    NEGATIVE_ACTIONS = []

    def material_breakdown(self) -> dict[str, int]:
        rows = store.rows(self.MODULE)
        bd: dict[str, int] = {}
        for row in rows:
            m = row.get("材质", "未标注")
            bd[m] = bd.get(m, 0) + 1
        return dict(sorted(bd.items(), key=lambda kv: -kv[1]))

    def era_distribution(self) -> dict[str, int]:
        rows = store.rows(self.MODULE)
        dist: dict[str, int] = {}
        for row in rows:
            e = row.get("年代", "未知")
            dist[e] = dist.get(e, 0) + 1
        return dict(sorted(dist.items(), key=lambda kv: -kv[1]))

    def find_by_material(self, material: str) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if material in str(row.get("材质", ""))]

    def find_by_era(self, era: str) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if era in str(row.get("年代", ""))]

    def run_action(self, entry_id: int, action: str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "审核登记" and entry.get("文物级别") == "一级文物":
            entry["pending"] = True; entry["abnormal"] = True
            return entry, "一级文物须经文物主管和专家组双重审核，已标注为高风险审核对象"
        target = self.ACTION_RULES.get(action)
        if target is None:
            return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"] = target
        entry["pending"] = target != self.STATUS_ORDER[-1]
        entry["abnormal"] = action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
