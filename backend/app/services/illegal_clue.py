"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class IllegalClueService(BaseModuleService):
    MODULE = "illegal_clue"
    ENTITY = "线索"
    OPERATION_TERM = "审核移交"
    LIST_FIELDS = ["线索编号", "违法类型", "发现地点", "发现时间", "取证情况", "移交单位", "线索状态", "备注说明"]
    REQUIRED_FIELDS = ["线索编号", "违法类型", "发现地点"]
    STATUS_ORDER = ["草稿", "待审核", "已移交", "已反馈"]
    ACTION_RULES = {"审核移交": "已移交", "补充取证": "草稿", "确认反馈": "已反馈"}
    NEGATIVE_ACTIONS = []
