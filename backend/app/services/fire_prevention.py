"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class FirePreventionService(BaseModuleService):
    MODULE = "fire_prevention"
    ENTITY = "监测记录"
    OPERATION_TERM = "确认巡查"
    LIST_FIELDS = ["监测区域", "监测方式", "火险等级", "巡查周期", "监测人员", "异常处置", "监测状态", "备注说明"]
    REQUIRED_FIELDS = ["监测区域", "监测方式", "火险等级"]
    STATUS_ORDER = ["草稿", "待巡查", "已巡查", "已解除"]
    ACTION_RULES = {"确认巡查": "已巡查", "升级响应": "待巡查", "解除风险": "已解除"}
    NEGATIVE_ACTIONS = []
