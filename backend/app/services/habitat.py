"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class HabitatService(BaseModuleService):
    MODULE = "habitat"
    ENTITY = "评估记录"
    OPERATION_TERM = "确认评估"
    LIST_FIELDS = ["评估区域", "植被覆盖率", "水源情况", "干扰因素", "评估日期", "评估人员", "评估状态", "备注说明"]
    REQUIRED_FIELDS = ["评估区域", "植被覆盖率", "水源情况"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已归档"]
    ACTION_RULES = {"确认评估": "已确认", "补充检测": "草稿", "归档保存": "已归档"}
    NEGATIVE_ACTIONS = []
