"""condition_eval领域服务"""
from __future__ import annotations
from datetime import datetime
from itertools import count
from typing import Any
from app.services.base import BaseModuleService
from app.store import store


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


# 确认依据的全局序号：服务注册表里可能有多个实例，序号必须共用。
_CONFIRMATION_SEQ = count(1)


class ConditionEvalService(BaseModuleService):
    MODULE = "condition_eval"
    ENTITY = "评估单"
    OPERATION_TERM = "确认评估"
    LIST_FIELDS = ["文物名称", "病害类型", "受损程度", "检测方法", "评估日期", "评估人员", "评估状态", "备注说明"]
    REQUIRED_FIELDS = ["文物名称", "病害类型", "受损程度"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已过期"]
    ACTION_RULES = {"确认评估": "已确认", "补充检测": "草稿", "标记过期": "已过期"}
    NEGATIVE_ACTIONS = []

    SEVERITY_MAP = {"轻微": 1, "中度": 2, "严重": 3, "危急": 4}
    CRITICAL = "危急"

    def __init__(self) -> None:
        self._prepare_seed_rows()

    # ------------------------------------------------------------------
    # 确认依据：评估单确认时生成不可变的结论快照，修复方案审批只认它。
    # ------------------------------------------------------------------
    def _prepare_seed_rows(self) -> None:
        with store.lock:
            for row in store.rows(self.MODULE):
                if not row.get("评估编号"):
                    row["评估编号"] = f"EVAL-{int(row.get('id', 0)):04d}"
                row.setdefault("confirmations", [])
                row.setdefault("confirmation_version", 0)
                row.setdefault("危急", row.get("受损程度") == self.CRITICAL)
                if row.get("status") == "已确认" and not self.active_confirmation(row):
                    confirmation = self._new_confirmation(row, source="历史确认")
                    row["confirmations"].append(confirmation)
                    row["confirmation_version"] = confirmation["version"]

    def _new_confirmation(self, row: dict[str, Any], *, source: str) -> dict[str, Any]:
        version = int(row.get("confirmation_version", 0)) + 1
        return {
            "confirmation_id": f"CONF-{int(row.get('id', 0)):04d}-{version}",
            "eval_id": int(row.get("id", 0)),
            "评估编号": row.get("评估编号"),
            "version": version,
            "seq": next(_CONFIRMATION_SEQ),
            "文物名称": row.get("文物名称", ""),
            "病害类型": row.get("病害类型", ""),
            "受损程度": row.get("受损程度", ""),
            "危急": row.get("受损程度") == self.CRITICAL,
            "source": source,
            "confirmed_at": _now(),
            "valid": True,
            "invalidated_at": None,
            "invalidated_by": None,
        }

    def _invalidate_active(self, row: dict[str, Any], reason: str) -> int:
        invalidated = 0
        for confirmation in row.get("confirmations", []):
            if confirmation.get("valid"):
                confirmation["valid"] = False
                confirmation["invalidated_at"] = _now()
                confirmation["invalidated_by"] = reason
                invalidated += 1
        return invalidated

    def active_confirmation(self, row: dict[str, Any] | None) -> dict[str, Any] | None:
        """返回评估单当前有效的确认依据；草稿/已过期或已被补充检测退回时为空。"""
        if row is None or row.get("status") != "已确认":
            return None
        valid = [
            confirmation for confirmation in row.get("confirmations", [])
            if confirmation.get("valid")
        ]
        if not valid:
            return None
        return max(valid, key=lambda item: int(item.get("seq", 0)))

    def confirmation_for_relic(self, relic_name: str) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        """同一份确认依据供方案审批、评估待办和跨模块统计共同使用。"""
        pairs: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for row in self.get_evals_by_relic(relic_name):
            confirmation = self.active_confirmation(row)
            if confirmation is not None:
                pairs.append((row, confirmation))
        return sorted(pairs, key=lambda pair: int(pair[1].get("seq", 0)), reverse=True)

    def has_valid_confirmation(self, relic_name: str) -> bool:
        return bool(self.confirmation_for_relic(relic_name))

    def latest_invalidated_eval(self, relic_name: str) -> dict[str, Any] | None:
        """找出同一文物最近一份被补充检测/过期退回的评估，供审批回执指路。"""
        candidates = [
            row for row in self.get_evals_by_relic(relic_name)
            if any(not item.get("valid") for item in row.get("confirmations", []))
        ]
        if not candidates:
            return None

        def sort_key(row: dict[str, Any]) -> int:
            return max(
                (int(item.get("seq", 0)) for item in row.get("confirmations", [])),
                default=0,
            )

        return max(candidates, key=sort_key)

    # ------------------------------------------------------------------
    # 查询与动作
    # ------------------------------------------------------------------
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
        return [row for row in rows if self.active_confirmation(row) is not None]

    def view_entry(self, entry: dict[str, Any] | None) -> dict[str, Any] | None:
        if entry is None:
            return None
        view = dict(entry)
        active = self.active_confirmation(entry)
        view["有效确认"] = active
        view["确认有效"] = active is not None
        return view

    def create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        with store.lock:
            entry, missing = super().create_entry(values)
            if entry is not None:
                entry["评估编号"] = f"EVAL-{int(entry['id']):04d}"
                entry["confirmations"] = []
                entry["confirmation_version"] = 0
                entry["危急"] = entry.get("受损程度") == self.CRITICAL
            return entry, missing

    def run_action(self, entry_id: int, action: str) -> tuple:
        with store.lock:
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"

            if action == "确认评估":
                # 危急评估确认后仍保留危急标记；普通程度沿用通用确认规则。
                critical = entry.get("受损程度") == self.CRITICAL
                self._invalidate_active(entry, "重新确认")
                confirmation = self._new_confirmation(entry, source="确认评估")
                entry.setdefault("confirmations", []).append(confirmation)
                entry["confirmation_version"] = confirmation["version"]
                entry["status"] = "已确认"
                # 危急评估确认后仍保留危急标记；普通程度沿用通用的确认规则
                # （pending 由状态顺序决定，abnormal 只跟否定动作走）。
                if critical:
                    entry["pending"] = True
                    entry["abnormal"] = True
                    entry["危急"] = True
                    return entry, (
                        f"危急病害评估已确认（{entry.get('评估编号')}，受损程度：{entry.get('受损程度')}），"
                        "请立即生成修复方案并触发风险防控通知"
                    )
                entry["pending"] = "已确认" != self.STATUS_ORDER[-1]
                entry["abnormal"] = False
                return entry, (
                    f"评估单已确认（{entry.get('评估编号')}，受损程度：{entry.get('受损程度')}）"
                )

            if action == "补充检测":
                invalidated = self._invalidate_active(entry, "补充检测")
                entry["status"] = "草稿"
                entry["pending"] = True
                entry["abnormal"] = False
                # 危急标记属于评估结论本身，补充检测只让确认依据失效，不摘掉危急属性。
                suffix = "，原确认依据已失效" if invalidated else ""
                return entry, f"{self.ENTITY}已补充检测{suffix}"

            if action == "标记过期":
                self._invalidate_active(entry, "标记过期")

            target = self.ACTION_RULES.get(action)
            if target is None:
                return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
            entry["status"] = target
            entry["pending"] = target != self.STATUS_ORDER[-1]
            entry["abnormal"] = action in self.NEGATIVE_ACTIONS
            return entry, f"{self.ENTITY}已{action}"
