"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class MeteorologyService(BaseModuleService):
    MODULE = "meteorology"
    ENTITY = "气象数据"
    OPERATION_TERM = "确认数据"
    LIST_FIELDS = ["记录站点", "气温", "降水量", "风速", "记录日期", "记录人员", "数据状态", "备注说明"]
    REQUIRED_FIELDS = ["记录站点", "气温", "降水量"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已存档"]
    ACTION_RULES = {"确认数据": "已确认", "修正异常": "草稿", "存档入库": "已存档"}
    NEGATIVE_ACTIONS = []
