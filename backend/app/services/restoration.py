"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class RestorationService(BaseModuleService):
    MODULE = "restoration"
    ENTITY = "恢复记录"
    OPERATION_TERM = "确认验收"
    LIST_FIELDS = ["恢复区域", "恢复面积", "种植物种", "存活率", "实施日期", "养护人员", "恢复状态", "备注说明"]
    REQUIRED_FIELDS = ["恢复区域", "恢复面积", "种植物种"]
    STATUS_ORDER = ["草稿", "实施中", "待验收", "已验收"]
    ACTION_RULES = {"确认验收": "已验收", "补种调整": "实施中", "全面验收": "已验收"}
    NEGATIVE_ACTIONS = []
