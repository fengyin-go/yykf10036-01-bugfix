"""treatment领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class TreatmentService(BaseModuleService):
    MODULE = "treatment"
    ENTITY = "\u5b9e\u65bd\u8bb0\u5f55"
    OPERATION_TERM = "\u9a8c\u6536\u8bb0\u5f55"
    LIST_FIELDS = ["\u4fee\u590d\u90e8\u4f4d", "\u5904\u7406\u5de5\u827a", "\u4f7f\u7528\u6750\u6599", "\u64cd\u4f5c\u4eba\u5458", "\u64cd\u4f5c\u65e5\u671f", "\u524d\u540e\u5bf9\u6bd4", "\u5b9e\u65bd\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u4fee\u590d\u90e8\u4f4d", "\u5904\u7406\u5de5\u827a", "\u4f7f\u7528\u6750\u6599"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u8fdb\u884c\u4e2d", "\u5f85\u9a8c\u6536", "\u5df2\u9a8c\u6536"]
    ACTION_RULES = {"\u9a8c\u6536\u8bb0\u5f55": "\u5df2\u9a8c\u6536", "\u8fd4\u5de5\u8981\u6c42": "\u8fdb\u884c\u4e2d", "\u786e\u8ba4\u5b8c\u6210": "\u5df2\u9a8c\u6536"}
    NEGATIVE_ACTIONS = []

    def get_by_process(self, process: str) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if process in str(row.get("处理工艺", ""))]

    def get_material_usage(self, material_name: str) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if material_name in str(row.get("使用材料", ""))]

    def completion_rate(self) -> dict[str, Any]:
        rows = store.rows(self.MODULE)
        total = len(rows)
        completed = sum(1 for row in rows if row.get("status") == "已验收")
        return {"total": total, "completed": completed, "rate": round(completed/total*100, 1) if total else 0}

    def validate_materials_available(self, treatment_id: int) -> dict[str, Any]:
        entry = store.find(self.MODULE, treatment_id)
        if entry is None:
            return {"ok": False, "message": "实施记录不存在"}
        material = entry.get("使用材料", "")
        mat_rows = store.rows("material")
        matched = [m for m in mat_rows if material in str(m.get("材料名称","")) and m.get("status")=="已入库"]
        quantity = sum(int(m.get("现存数量",0)) for m in matched)
        return {"ok": quantity > 0, "available_quantity": quantity, "material": material}

    def run_action(self, entry_id: int, action: str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "验收记录":
            v = self.validate_materials_available(entry_id)
            if not v["ok"]:
                return None, f"材料储量不足无法验收：{v['material']} 可用量={v['available_quantity']}"
        target = self.ACTION_RULES.get(action)
        if target is None:
            return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"] = target
        entry["pending"] = target != self.STATUS_ORDER[-1]
        entry["abnormal"] = action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
