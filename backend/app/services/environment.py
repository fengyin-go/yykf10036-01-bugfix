"""environment领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class EnvironmentService(BaseModuleService):
    MODULE = "environment"
    ENTITY = "\u76d1\u6d4b\u8bb0\u5f55"
    OPERATION_TERM = "\u786e\u8ba4\u8bb0\u5f55"
    LIST_FIELDS = ["\u76d1\u6d4b\u533a\u57df", "\u6e29\u5ea6", "\u6e7f\u5ea6", "\u5149\u7167\u5f3a\u5ea6", "\u6c61\u67d3\u7269", "\u76d1\u6d4b\u65e5\u671f", "\u76d1\u6d4b\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u76d1\u6d4b\u533a\u57df", "\u6e29\u5ea6", "\u6e7f\u5ea6"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u786e\u8ba4", "\u5df2\u786e\u8ba4", "\u5df2\u5ffd\u7565"]
    ACTION_RULES = {"\u786e\u8ba4\u8bb0\u5f55": "\u5df2\u786e\u8ba4", "\u6807\u6ce8\u5f02\u5e38": "\u8349\u7a3f", "\u5ffd\u7565\u6ce2\u52a8": "\u5df2\u5ffd\u7565"}
    NEGATIVE_ACTIONS = ["\u5ffd\u7565\u6ce2\u52a8"]

    TEMP_LOW = 15.0; TEMP_HIGH = 25.0; HUMIDITY_LOW = 40.0; HUMIDITY_HIGH = 60.0

    def check_threshold(self, entry_id:int) -> dict[str,Any]:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return {"ok":False,"message":"记录不存在"}
        temp = float(entry.get("温度",0)); humidity = float(entry.get("湿度",0))
        anomalies = []
        if temp<self.TEMP_LOW: anomalies.append(f"温度过低({temp}°C<{self.TEMP_LOW}°C)")
        elif temp>self.TEMP_HIGH: anomalies.append(f"温度过高({temp}°C>{self.TEMP_HIGH}°C)")
        if humidity<self.HUMIDITY_LOW: anomalies.append(f"湿度过低({humidity}%<{self.HUMIDITY_LOW}%)")
        elif humidity>self.HUMIDITY_HIGH: anomalies.append(f"湿度过高({humidity}%>{self.HUMIDITY_HIGH}%)")
        return {"ok":len(anomalies)==0,"anomalies":anomalies,"temp":temp,"humidity":humidity}

    def get_anomaly_records(self) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        anomalies = []
        for row in rows:
            temp = float(row.get("温度",0)); humidity = float(row.get("湿度",0))
            if temp<self.TEMP_LOW or temp>self.TEMP_HIGH or humidity<self.HUMIDITY_LOW or humidity>self.HUMIDITY_HIGH:
                anomalies.append(row)
        return anomalies

    def zone_summary(self) -> dict[str,Any]:
        rows = store.rows(self.MODULE)
        zones: dict[str,list[dict[str,Any]]] = {}
        for row in rows:
            z = row.get("监测区域","未命名"); zones.setdefault(z,[]).append(row)
        result = {}
        for zone, records in zones.items():
            latest = records[-1] if records else {}
            result[zone] = {"temp":latest.get("温度"),"humidity":latest.get("湿度"),"records":len(records)}
        return result

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "标注异常":
            threshold = self.check_threshold(entry_id)
            if threshold["ok"]: return entry, "环境数据在正常范围内，不需要标注异常"
            entry["abnormal"] = True
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"] = target; entry["pending"] = target != self.STATUS_ORDER[-1]
        entry["abnormal"] = action in self.NEGATIVE_ACTIONS or entry.get("abnormal",False)
        return entry, f"{self.ENTITY}已{action}"
