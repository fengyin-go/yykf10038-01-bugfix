"""年度报告核验取数 API 路由。

覆盖编制员核验、审定人发布、出纳补审/重提与凭证侧审定入口查询。
前缀：/api/audit，须在通用资源路由 /api/{module} 之前注册。
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.audit_schemas import PublishPayload, SupplementPayload, VoucherSubmitPayload
from app.services.audit import audit_service

router = APIRouter(prefix="/api/audit", tags=["年度核验"])


@router.post("/reports/{report_id}/checklists")
def create_checklist(report_id: int) -> dict:
    """编制员从年度报告打开核验入口，生成审定取数清单（一次核验一份快照）。"""
    checklist, message = audit_service.create_checklist(report_id)
    if checklist is None:
        raise HTTPException(status_code=404, detail=message)
    return {"ok": True, "message": message, "checklist": checklist}


@router.get("/reports/{report_id}/checklists")
def list_checklists(report_id: int) -> dict:
    """回看该报告历次核验清单（含已被替代的旧清单）。"""
    checklists = audit_service.list_checklists(report_id)
    return {"ok": True, "report_id": report_id, "checklists": checklists}


@router.get("/checklists/{checklist_id}")
def get_checklist(checklist_id: str) -> dict:
    checklist = audit_service.get_checklist(checklist_id)
    if checklist is None:
        raise HTTPException(status_code=404, detail=f"取数清单 {checklist_id} 不存在")
    return {"ok": True, "checklist": checklist}


@router.post("/reports/{report_id}/publish")
def publish_report(report_id: int, payload: PublishPayload) -> dict:
    """审定人凭已核验清单办理审定发布；发布前按同一口径重新取数比对。"""
    record, message = audit_service.publish(
        report_id, payload.checklist_id, payload.request_id
    )
    if record is None:
        raise HTTPException(status_code=400, detail=message)
    return {"ok": record["published"], "message": message, "record": record}


@router.get("/reports/{report_id}/publish-records")
def list_publish_records(report_id: int) -> dict:
    """追查该报告每次发布请求的实际结果（已发布或退回重核）。"""
    records = audit_service.list_publish_records(report_id)
    return {"ok": True, "report_id": report_id, "records": records}


@router.get("/publish-requests/{request_id}")
def get_publish_result(request_id: str) -> dict:
    """按请求标识查询发布/重送请求的最终处理结果。"""
    record = audit_service.get_publish_result(request_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"发布请求 {request_id} 不存在")
    return {"ok": True, "record": record}


@router.get("/funding/{funding_id}/audit-entry")
def funding_audit_entry(funding_id: int) -> dict:
    """资金使用页面打开凭证的审定入口：查到对应清单或显示等待补审。"""
    entry = audit_service.funding_audit_entry(funding_id)
    if not entry.get("found"):
        raise HTTPException(status_code=404, detail=entry["audit_state"])
    return {"ok": True, "entry": entry}


@router.post("/funding/{funding_id}/submit")
def submit_voucher(funding_id: int, payload: VoucherSubmitPayload) -> dict:
    """出纳（重新）提交拨付凭证；同号同额同日重复提交只记一次。"""
    record, message = audit_service.submit_voucher(
        funding_id, payload.request_id, payload.remark
    )
    if record is None:
        raise HTTPException(status_code=404, detail=message)
    return {"ok": True, "message": message, "record": record}


@router.post("/funding/{funding_id}/supplement")
def request_supplement(funding_id: int, payload: SupplementPayload) -> dict:
    """出纳从凭证发起补审申请。"""
    supplement, message = audit_service.request_supplement(
        funding_id, payload.report_id, payload.reason
    )
    if supplement is None:
        raise HTTPException(status_code=400, detail=message)
    return {"ok": True, "message": message, "supplement": supplement}


@router.get("/supplements")
def list_supplements(report_id: int | None = None) -> dict:
    return {"ok": True, "supplements": audit_service.list_supplements(report_id)}


@router.post("/supplements/{supplement_id}/review")
def review_supplement(supplement_id: str) -> dict:
    """编制员据补审申请核验包含该凭证的新清单。"""
    checklist, supplement, message = audit_service.supplement_review(supplement_id)
    if checklist is None:
        raise HTTPException(status_code=400, detail=message)
    return {
        "ok": True,
        "message": message,
        "checklist": checklist,
        "supplement": supplement,
    }
