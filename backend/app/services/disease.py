"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class DiseaseService(BaseModuleService):
    MODULE = "disease"
    ENTITY = "监测记录"
    OPERATION_TERM = "确认上报"
    LIST_FIELDS = ["监测物种", "疑似症状", "样本送检", "检测结果", "监测日期", "监测人员", "监测状态", "备注说明"]
    REQUIRED_FIELDS = ["监测物种", "疑似症状", "样本送检"]
    STATUS_ORDER = ["草稿", "待确认", "已上报", "已处置"]
    ACTION_RULES = {"确认上报": "已上报", "追加采样": "草稿", "处置完毕": "已处置"}
    NEGATIVE_ACTIONS = []
