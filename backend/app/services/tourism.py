"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class TourismService(BaseModuleService):
    MODULE = "tourism"
    ENTITY = "访客"
    OPERATION_TERM = "审批接待"
    LIST_FIELDS = ["访客姓名", "到访日期", "到访区域", "活动类型", "接待人员", "合规情况", "访客状态", "备注说明"]
    REQUIRED_FIELDS = ["访客姓名", "到访日期", "到访区域"]
    STATUS_ORDER = ["草稿", "待审批", "已接待", "已离开"]
    ACTION_RULES = {"审批接待": "已接待", "纠正违规": "草稿", "登记离开": "已离开"}
    NEGATIVE_ACTIONS = []
