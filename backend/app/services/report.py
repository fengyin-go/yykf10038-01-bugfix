"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ReportService(BaseModuleService):
    MODULE = "report"
    ENTITY = "报告"
    OPERATION_TERM = "提交审核"
    LIST_FIELDS = ["报告年份", "报告类型", "报告内容", "编制单位", "编制日期", "审定人员", "报告状态", "备注说明"]
    REQUIRED_FIELDS = ["报告年份", "报告类型", "报告内容"]
    STATUS_ORDER = ["草稿", "待审核", "已审定", "已发布"]
    ACTION_RULES = {"提交审核": "已审定", "修订内容": "待审核", "审定发布": "已发布"}
    NEGATIVE_ACTIONS = []
