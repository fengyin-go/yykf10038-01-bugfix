"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class FundingService(BaseModuleService):
    MODULE = "funding"
    ENTITY = "资金单"
    OPERATION_TERM = "确认使用"
    LIST_FIELDS = ["资金编号", "资金来源", "拨付金额", "使用项目", "拨付日期", "结余情况", "资金状态", "备注说明"]
    REQUIRED_FIELDS = ["资金编号", "资金来源", "拨付金额"]
    STATUS_ORDER = ["草稿", "待确认", "已拨付", "已结算"]
    ACTION_RULES = {"确认使用": "已拨付", "冻结资金": "草稿", "结算关闭": "已结算"}
    NEGATIVE_ACTIONS = []
