"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class PatrolRouteService(BaseModuleService):
    MODULE = "patrol_route"
    ENTITY = "路线"
    OPERATION_TERM = "确认启用"
    LIST_FIELDS = ["路线名称", "覆盖区域", "路线长度", "巡护频率", "起止点位", "负责人", "路线状态", "备注说明"]
    REQUIRED_FIELDS = ["路线名称", "覆盖区域", "路线长度"]
    STATUS_ORDER = ["草稿", "待确认", "已启用", "已废止"]
    ACTION_RULES = {"确认启用": "已启用", "调整路线": "草稿", "废止路线": "已废止"}
    NEGATIVE_ACTIONS = []
