"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class SeedBankService(BaseModuleService):
    MODULE = "seed_bank"
    ENTITY = "保存记录"
    OPERATION_TERM = "审核入库"
    LIST_FIELDS = ["物种名称", "采集地点", "采集数量", "保存方式", "采集日期", "活性状态", "保存状态", "备注说明"]
    REQUIRED_FIELDS = ["物种名称", "采集地点", "采集数量"]
    STATUS_ORDER = ["草稿", "待审核", "已入库", "已灭绝"]
    ACTION_RULES = {"审核入库": "已入库", "活性检测": "草稿", "标记灭绝": "已灭绝"}
    NEGATIVE_ACTIONS = []
