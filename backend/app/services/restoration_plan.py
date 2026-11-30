"""restoration_plan领域服务"""
from __future__ import annotations
from datetime import datetime
from typing import Any
from app.services.base import BaseModuleService
from app.services.condition_eval import ConditionEvalService
from app.store import store


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class RestorationPlanService(BaseModuleService):
    MODULE = "restoration_plan"
    ENTITY = "方案"
    OPERATION_TERM = "审批方案"
    LIST_FIELDS = ["方案编号", "文物名称", "修复目标", "采用技术", "预计工期", "方案编制", "方案状态", "备注说明"]
    REQUIRED_FIELDS = ["方案编号", "文物名称", "修复目标"]
    STATUS_ORDER = ["草稿", "待审批", "已批准", "已终止"]
    ACTION_RULES = {"审批方案": "已批准", "调整方案": "待审批", "终止方案": "已终止"}
    NEGATIVE_ACTIONS = []

    def __init__(self) -> None:
        self.eval_service = ConditionEvalService()
        self._prepare_seed_rows()

    # ------------------------------------------------------------------
    # 审批回执：审批时冻结所依据的确认快照，后续补充检测不改写历史回执。
    # ------------------------------------------------------------------
    def _prepare_seed_rows(self) -> None:
        with store.lock:
            for row in store.rows(self.MODULE):
                row.setdefault("approval_receipts", [])
                row.setdefault("latest_approval_receipt", None)

    def get_plans_by_relic(self, relic_name: str) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("文物名称") == relic_name]

    def get_approved_plans(self) -> list[dict[str, Any]]:
        rows = store.rows(self.MODULE)
        return [row for row in rows if row.get("status") == "已批准"]

    def technology_breakdown(self) -> dict[str, int]:
        rows = store.rows(self.MODULE)
        bd: dict[str, int] = {}
        for row in rows:
            t = row.get("采用技术", "未指定")
            bd[t] = bd.get(t, 0) + 1
        return dict(sorted(bd.items(), key=lambda kv: -kv[1]))

    def suggest_material_requisition(self, relic_name: str) -> dict[str, Any]:
        plans = self.get_plans_by_relic(relic_name)
        approved = [p for p in plans if p.get("status") == "已批准"]
        if not approved:
            return {"status": "no_plan", "message": f"文物「{relic_name}」无已批准的修复方案"}
        disease_types = list(set(
            confirmation.get("病害类型") for _, confirmation
            in self.eval_service.confirmation_for_relic(relic_name)
        ))
        return {"status": "ready", "relic": relic_name, "disease_types": disease_types,
                "suggested_materials": [f"{t}专用修复材料" for t in disease_types],
                "plan_id": approved[0].get("id")}

    def get_receipts(self, plan_id: int) -> list[dict[str, Any]]:
        entry = store.find(self.MODULE, plan_id)
        if entry is None:
            return []
        return list(entry.get("approval_receipts", []))

    def _receipt_basis_valid(self, receipt: dict[str, Any]) -> bool:
        """回执所依据的确认是否仍是该评估当前有效的确认。"""
        eval_entry = self.eval_service.get_entry(int(receipt.get("eval_id") or 0))
        confirmation = self.eval_service.active_confirmation(eval_entry)
        return bool(
            confirmation
            and confirmation.get("confirmation_id") == receipt.get("confirmation_id")
        )

    def receipt_view(self, receipt: dict[str, Any]) -> dict[str, Any]:
        """回执的对外视图：评估编号与受损程度等原文冻结，只旁注依据是否仍有效。"""
        valid = self._receipt_basis_valid(receipt)
        return {
            **receipt,
            "valid": valid,
            "confirmation_valid": valid,
            "status": "有效" if valid else "依据已失效",
            "return_url": f"/condition_eval?eval={receipt.get('eval_id')}",
        }

    def view_entry(self, entry: dict[str, Any] | None) -> dict[str, Any] | None:
        if entry is None:
            return None
        view = dict(entry)
        view["approval_receipts"] = [
            self.receipt_view(receipt) for receipt in entry.get("approval_receipts", [])
        ]
        latest = entry.get("latest_approval_receipt")
        view["latest_approval_receipt"] = self.receipt_view(latest) if latest else None
        return view

    def _make_receipt(self, entry: dict[str, Any], confirmation: dict[str, Any]) -> dict[str, Any]:
        receipts = entry.setdefault("approval_receipts", [])
        sequence = len(receipts) + 1
        return {
            "receipt_id": f"RCPT-{int(entry.get('id', 0)):04d}-{sequence}",
            "plan_id": int(entry.get("id", 0)),
            "方案编号": entry.get("方案编号"),
            "eval_id": confirmation.get("eval_id"),
            "评估编号": confirmation.get("评估编号"),
            "confirmation_id": confirmation.get("confirmation_id"),
            "受损程度": confirmation.get("受损程度"),
            "病害程度": confirmation.get("受损程度"),
            "危急": bool(confirmation.get("危急")),
            "病害类型": confirmation.get("病害类型"),
            "eval_confirmed_at": confirmation.get("confirmed_at"),
            "approved_at": _now(),
            "valid": True,
            "status": "有效",
        }

    def run_action(self, entry_id: int, action: str) -> tuple:
        with store.lock:
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"

            if action == "审批方案":
                # 同一审批在两个窗口重复提交：只保留一份回执，重试返回原回执。
                # 方案已批准时不再新建回执；依据是否仍有效由回执旁注给出，
                # 评估被补充检测退回也不会改写回执正文。
                latest = entry.get("latest_approval_receipt")
                if entry.get("status") == "已批准" and latest:
                    view = self.receipt_view(latest)
                    message = (
                        f"方案已审批，沿用已有回执 {view['receipt_id']}："
                        f"采用评估 {view['评估编号']}（受损程度：{view['受损程度']}）"
                        + ("，该依据已失效，请回到对应评估重新确认"
                           if not view["confirmation_valid"] else "")
                    )
                    return entry, message, {"receipt": view, "duplicate": True}

                relic_name = entry.get("文物名称", "")
                pairs = self.eval_service.confirmation_for_relic(relic_name)
                if not pairs:
                    stale = self.eval_service.latest_invalidated_eval(relic_name)
                    if stale is not None:
                        stale_confirmation = max(
                            stale.get("confirmations", []),
                            key=lambda item: int(item.get("seq", 0)),
                        )
                        reason = stale_confirmation.get("invalidated_by") or "已失效"
                        message = (
                            f"文物「{relic_name}」评估 {stale.get('评估编号')} 的确认依据已因"
                            f"{reason}失效，方案不能审批，请回到该评估补充检测后重新确认"
                        )
                        return None, message, {"related": {
                            "eval_id": int(stale.get("id", 0)),
                            "评估编号": stale.get("评估编号"),
                            "reason": reason,
                            "status": stale.get("status"),
                        }}
                    return None, f"文物「{relic_name}」尚无已确认的病害评估，方案不能审批", {
                        "related": {"eval_id": None, "评估编号": None, "reason": "尚无已确认评估"}
                    }

                _, confirmation = pairs[0]
                receipt = self._make_receipt(entry, confirmation)
                receipt["version"] = int(entry.get("approval_version", 0)) + 1
                entry["approval_version"] = receipt["version"]
                entry.setdefault("approval_receipts", []).append(receipt)
                entry["latest_approval_receipt"] = receipt
                entry["审批回执"] = receipt["receipt_id"]
                entry["依据评估编号"] = receipt["评估编号"]
                entry["审批时受损程度"] = receipt["受损程度"]
                entry["status"] = "已批准"
                entry["pending"] = False
                entry["abnormal"] = False
                cri = "，危急标记：是" if receipt["危急"] else ""
                message = (
                    f"方案已审批，回执 {receipt['receipt_id']}："
                    f"采用评估 {receipt['评估编号']}（受损程度：{receipt['受损程度']}{cri}）"
                )
                return entry, message, {"receipt": self.receipt_view(receipt)}

            target = self.ACTION_RULES.get(action)
            if target is None:
                return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
            entry["status"] = target
            entry["pending"] = target != self.STATUS_ORDER[-1]
            entry["abnormal"] = action in self.NEGATIVE_ACTIONS
            return entry, f"{self.ENTITY}已{action}"
