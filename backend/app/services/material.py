"""material领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class MaterialService(BaseModuleService):
    MODULE = "material"
    ENTITY = "\u6750\u6599"
    OPERATION_TERM = "\u5ba1\u6838\u9886\u7528"
    LIST_FIELDS = ["\u6750\u6599\u540d\u79f0", "\u89c4\u683c\u578b\u53f7", "\u4f9b\u5e94\u5546", "\u6279\u6b21\u53f7", "\u5165\u5e93\u65e5\u671f", "\u73b0\u5b58\u6570\u91cf", "\u6750\u6599\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u6750\u6599\u540d\u79f0", "\u89c4\u683c\u578b\u53f7", "\u4f9b\u5e94\u5546"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u5ba1\u6838", "\u5df2\u5165\u5e93", "\u5df2\u9886\u7528"]
    ACTION_RULES = {"\u5ba1\u6838\u9886\u7528": "\u5df2\u5165\u5e93", "\u9000\u5e93\u5904\u7406": "\u8349\u7a3f", "\u6807\u8bb0\u6d88\u8017": "\u5df2\u9886\u7528"}
    NEGATIVE_ACTIONS = []

    LOW_STOCK_THRESHOLD = 5

    def check_low_stock(self) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("status")=="已入库" and int(row.get("现存数量",0))<self.LOW_STOCK_THRESHOLD]

    def vendor_breakdown(self) -> dict[str, int]:
        rows = store.rows(self.MODULE)
        bd: dict[str,int] = {}
        for row in rows:
            v = row.get("供应商","未知"); bd[v] = bd.get(v,0)+1
        return dict(sorted(bd.items(),key=lambda kv:-kv[1]))

    def consume_material(self, entry_id:int, quantity:int) -> dict[str,Any]:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return {"ok":False,"message":f"材料{entry_id}不存在"}
        if entry.get("status")!="已入库": return {"ok":False,"message":"材料未入库不能消耗"}
        current = int(entry.get("现存数量",0))
        if current < quantity: return {"ok":False,"message":f"储量不足:{current}<{quantity}"}
        entry["现存数量"] = current - quantity
        if current-quantity < self.LOW_STOCK_THRESHOLD: entry["abnormal"] = True
        return {"ok":True,"consumed":quantity,"remaining":current-quantity}

    def get_materials_for_plan(self, relic_name:str) -> dict[str,Any]:
        plan_rows = store.rows("restoration_plan")
        approved = [p for p in plan_rows if p.get("文物名称")==relic_name and p.get("status")=="已批准"]
        if not approved: return {"status":"no_approved_plan","materials":[]}
        mat_rows = store.rows(self.MODULE)
        available = [m for m in mat_rows if m.get("status")=="已入库"]
        return {"status":"available","plan":approved[0].get("方案编号"),
                "materials":[(m.get("材料名称"),int(m.get("现存数量",0))) for m in available]}

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "标记消耗":
            if int(entry.get("现存数量",0)) <= 0: return None, "材料储量为零不能标记消耗"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"] = target; entry["pending"] = target != self.STATUS_ORDER[-1]
        entry["abnormal"] = action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
