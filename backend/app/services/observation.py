"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ObservationService(BaseModuleService):
    MODULE = "observation"
    ENTITY = "观测记录"
    OPERATION_TERM = "审核记录"
    LIST_FIELDS = ["观测物种", "观测数量", "发现位置", "生境描述", "观测时间", "观测人员", "观测状态", "备注说明"]
    REQUIRED_FIELDS = ["观测物种", "观测数量", "发现位置"]
    STATUS_ORDER = ["草稿", "待审核", "已确认", "存疑已复核"]
    ACTION_RULES = {"审核记录": "已确认", "标记存疑": "草稿", "复核确认": "存疑已复核"}
    NEGATIVE_ACTIONS = []
