"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class VolunteerService(BaseModuleService):
    MODULE = "volunteer"
    ENTITY = "志愿者"
    OPERATION_TERM = "确认录用"
    LIST_FIELDS = ["姓名", "专业背景", "服务领域", "服务时长", "到岗日期", "评价等级", "志愿状态", "备注说明"]
    REQUIRED_FIELDS = ["姓名", "专业背景", "服务领域"]
    STATUS_ORDER = ["草稿", "待确认", "在岗服务", "已离岗"]
    ACTION_RULES = {"确认录用": "在岗服务", "调整岗位": "草稿", "办理离岗": "已离岗"}
    NEGATIVE_ACTIONS = []
