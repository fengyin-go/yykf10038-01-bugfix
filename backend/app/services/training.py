"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class TrainingService(BaseModuleService):
    MODULE = "training"
    ENTITY = "培训记录"
    OPERATION_TERM = "确认考核"
    LIST_FIELDS = ["培训主题", "培训对象", "培训日期", "培训内容", "考核结果", "讲师姓名", "培训状态", "备注说明"]
    REQUIRED_FIELDS = ["培训主题", "培训对象", "培训日期"]
    STATUS_ORDER = ["草稿", "待考核", "已通过", "需重修", "已完成"]
    ACTION_RULES = {"确认考核": "已通过", "安排重修": "草稿", "关闭记录": "已完成"}
    NEGATIVE_ACTIONS = []
