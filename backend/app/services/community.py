"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CommunityService(BaseModuleService):
    MODULE = "community"
    ENTITY = "共管记录"
    OPERATION_TERM = "确认共识"
    LIST_FIELDS = ["社区名称", "共管区域", "共管事项", "参与户数", "协商日期", "达成共识", "共管状态", "备注说明"]
    REQUIRED_FIELDS = ["社区名称", "共管区域", "共管事项"]
    STATUS_ORDER = ["草稿", "协商中", "已共识", "执行中", "已完成"]
    ACTION_RULES = {"确认共识": "已共识", "调整事项": "协商中", "完成执行": "已完成"}
    NEGATIVE_ACTIONS = []
