"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CameraTrapService(BaseModuleService):
    MODULE = "camera_trap"
    ENTITY = "相机"
    OPERATION_TERM = "审核配置"
    LIST_FIELDS = ["相机编号", "安装位置", "安装日期", "上次维护", "存储状态", "维护人员", "相机状态", "备注说明"]
    REQUIRED_FIELDS = ["相机编号", "安装位置", "安装日期"]
    STATUS_ORDER = ["草稿", "待配置", "运行中", "已回收"]
    ACTION_RULES = {"审核配置": "运行中", "数据回收": "草稿", "故障维修": "运行中"}
    NEGATIVE_ACTIONS = []
