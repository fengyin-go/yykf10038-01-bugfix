"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class EquipmentService(BaseModuleService):
    MODULE = "equipment"
    ENTITY = "装备"
    OPERATION_TERM = "审批配备"
    LIST_FIELDS = ["装备名称", "型号规格", "配备人员", "领用日期", "归还日期", "维护周期", "装备状态", "备注说明"]
    REQUIRED_FIELDS = ["装备名称", "型号规格", "配备人员"]
    STATUS_ORDER = ["草稿", "待审批", "已配备", "已报废"]
    ACTION_RULES = {"审批配备": "已配备", "维修送检": "草稿", "报废处理": "已报废"}
    NEGATIVE_ACTIONS = []
