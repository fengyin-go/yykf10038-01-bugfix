"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class IncidentService(BaseModuleService):
    MODULE = "incident"
    ENTITY = "事件"
    OPERATION_TERM = "确认响应"
    LIST_FIELDS = ["事件类型", "发生地点", "发生时间", "影响程度", "处置措施", "报告人员", "事件状态", "备注说明"]
    REQUIRED_FIELDS = ["事件类型", "发生地点", "发生时间"]
    STATUS_ORDER = ["草稿", "处置中", "已控制", "已总结"]
    ACTION_RULES = {"确认响应": "处置中", "升级处置": "已控制", "总结归档": "已总结"}
    NEGATIVE_ACTIONS = []
