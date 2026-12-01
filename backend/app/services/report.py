"""年度报告领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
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

    def run_action(self, entry_id: int, action: str) -> tuple[dict | None, str]:
        # 审定发布必须凭同一次核验的审定取数清单在年度核验入口办理，
        # 通用动作入口不允许绕过清单直接发布。
        if action == "审定发布":
            return None, (
                "审定发布须在年度报告核验入口凭审定取数清单办理，"
                "请先核验取数清单后再发布"
            )
        return super().run_action(entry_id, action)
