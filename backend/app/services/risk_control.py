"""risk_control领域服务"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store

class RiskControlService(BaseModuleService):
    MODULE = "risk_control"
    ENTITY = "\u9632\u63a7\u8bb0\u5f55"
    OPERATION_TERM = "\u786e\u8ba4\u63aa\u65bd"
    LIST_FIELDS = ["\u9632\u63a7\u5bf9\u8c61", "\u98ce\u9669\u7c7b\u578b", "\u98ce\u9669\u7b49\u7ea7", "\u9632\u63a7\u63aa\u65bd", "\u68c0\u67e5\u5468\u671f", "\u8d23\u4efb\u4eba", "\u9632\u63a7\u72b6\u6001", "\u5907\u6ce8\u8bf4\u660e"]
    REQUIRED_FIELDS = ["\u9632\u63a7\u5bf9\u8c61", "\u98ce\u9669\u7c7b\u578b", "\u98ce\u9669\u7b49\u7ea7"]
    STATUS_ORDER = ["\u8349\u7a3f", "\u5f85\u786e\u8ba4", "\u5df2\u843d\u5b9e", "\u5df2\u89e3\u9664"]
    ACTION_RULES = {"\u786e\u8ba4\u63aa\u65bd": "\u5df2\u843d\u5b9e", "\u5347\u7ea7\u9632\u63a7": "\u8349\u7a3f", "\u89e3\u9664\u98ce\u9669": "\u5df2\u89e3\u9664"}
    NEGATIVE_ACTIONS = []

    LEVEL_ORDER = {"低":1,"中":2,"高":3,"紧急":4}

    def level_breakdown(self) -> dict[str,int]:
        rows = store.rows(self.MODULE)
        bd: dict[str,int] = {}
        for row in rows:
            l = row.get("风险等级","未标注"); bd[l]=bd.get(l,0)+1
        return dict(sorted(bd.items(),key=lambda kv:self.LEVEL_ORDER.get(kv[0],0),reverse=True))

    def active_risks(self) -> list[dict[str,Any]]:
        rows = store.rows(self.MODULE)
        risks = [row for row in rows if row.get("status")!="已解除"]
        return sorted(risks,key=lambda r:self.LEVEL_ORDER.get(r.get("风险等级",""),0),reverse=True)

    def trigger_from_environment(self) -> dict[str,Any]:
        env_rows = store.rows("environment")
        anomalies = []
        for row in env_rows:
            temp = float(row.get("温度",0)); humidity = float(row.get("湿度",0))
            if temp<15 or temp>25 or humidity<40 or humidity>60:
                anomalies.append({"zone":row.get("监测区域"),"temp":temp,"humidity":humidity,"date":row.get("监测日期")})
        if anomalies:
            risk_rows = store.rows(self.MODULE)
            new_id = max((int(r.get("id",0)) for r in risk_rows),default=0)+1
            risk_entry = {"id":new_id,"防控对象":anomalies[0]["zone"],"风险类型":"环境异常","风险等级":"高",
                "防控措施":"调整温湿度至正常范围","检查周期":"每天","责任人":"环境监测人员",
                "防控状态":"草稿","备注说明":f"由环境监测模块自动触发检测到{len(anomalies)}处异常",
                "status":"草稿","pending":True,"abnormal":True}
            risk_rows.append(risk_entry)
            return {"triggered":True,"anomaly_count":len(anomalies),"new_risk_id":new_id}
        return {"triggered":False,"anomaly_count":0}

    def check_cross_module_risks(self) -> dict[str,Any]:
        mat_rows = store.rows("material")
        low_stock = [m for m in mat_rows if m.get("status")=="已入库" and int(m.get("现存数量",0))<5]
        loan_rows = store.rows("loan_manage")
        overdue = [l for l in loan_rows if l.get("status")=="借出中"]
        env_rows = store.rows("environment")
        env_anomalies = []
        for row in env_rows:
            temp = float(row.get("温度",0))
            if temp<15 or temp>25: env_anomalies.append(row); break
        return {"material_low_stock":len(low_stock),"overdue_loans":len(overdue),
                "environment_anomalies":len(env_anomalies),"total_risk_signals":len(low_stock)+len(overdue)+len(env_anomalies)}

    def run_action(self, entry_id:int, action:str) -> tuple:
        entry = store.find(self.MODULE, entry_id)
        if entry is None: return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action == "确认措施":
            if not entry.get("防控措施") or entry.get("防控措施")=="待制定":
                return None, "防控措施尚未制定无法确认请先填写防控措施"
        target = self.ACTION_RULES.get(action)
        if target is None: return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        entry["status"]=target; entry["pending"]=target!=self.STATUS_ORDER[-1]
        entry["abnormal"]=action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"
