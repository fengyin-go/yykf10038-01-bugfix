"""年度报告核验取数服务。

围绕年度报告的资金核验建立一套可追溯的取数与发布流程：

1. 编制员按报告年份生成“审定取数清单”，清单是某一时刻资金凭证的
   不可变快照；年度汇总只按“拨付日期所在年份”取数，空日期或非法日期
   凭证进入待核清单，绝不计入任一年度合计。
2. 审定发布必须凭同一份已核验清单办理：发布前重新取数与清单逐项比对，
   数据已漂移（如出纳在核验后补登拨付）则退回重核，不允许带着旧数额发布。
3. 发布请求按客户端请求标识幂等处理：同号入账回执迟到导致的重复提交，
   金额只记一次，重复发布请求直接返回首次的发布/退回结果。
4. 资金凭证可从资金使用页面查到其所属的审定取数清单；尚未进入任何清单
   或仅有补审申请在途时，显示“等待补审”。
5. 出纳可就凭证发起补审，编制员据此核验包含该凭证的新清单，旧清单
   原样保留、可回看。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from app.store import store

FUNDING_MODULE = "funding"
REPORT_MODULE = "report"
PUBLISHED_STATUS = "已发布"
PAID_STATUS = "已拨付"

# 仅参与年度取数的资金状态；草稿、待确认等不作为年度支出。
COUNTED_STATUSES = {PAID_STATUS}


def now_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def parse_funding_year(row: dict[str, Any]) -> int | None:
    """解析拨付日期所在年份。

    空日期、非字符串或不符合 YYYY-MM-DD 且无法通过日历校验的值一律视为
    非法日期，返回 None —— 调用方必须把它放进待核凭证而不是任何年度合计。
    """
    raw = row.get("拨付日期")
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    # 严格按 ISO 日历格式解析，拒绝 2025-13-40 这类不存在的日期。
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        return None
    return parsed.year


def report_year_of(report: dict[str, Any]) -> int | None:
    raw = report.get("报告年份")
    if raw is None:
        return None
    text = str(raw).strip()
    if not text.isdigit():
        return None
    return int(text)


def voucher_identity(row: dict[str, Any]) -> str:
    """凭证业务身份：同号（资金编号）凭证视为同一笔拨付。"""
    code = str(row.get("资金编号") or "").strip()
    return f"{FUNDING_MODULE}:{code or '#' + str(row.get('id'))}"


def classify_funding(year: int) -> dict[str, Any]:
    """按报告年份对全部资金凭证分类，得到一次核验所需的取数快照。

    - included：拨付日期属于该年份且状态参与取数的凭证（同号去重后）。
    - other_year：拨付日期合法但属于其他年份的凭证，贡献金额恒为 0。
    - pending_vouchers：空日期或非法日期凭证，待核，不进任何年度合计。
    - duplicates：同号重复提交的凭证，金额只记一次，重复件单独留痕。
    """
    included: list[dict[str, Any]] = []
    other_year: list[dict[str, Any]] = []
    pending_vouchers: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    seen_identities: set[str] = set()

    for row in store.rows(FUNDING_MODULE):
        voucher = {
            "funding_id": row.get("id"),
            "资金编号": row.get("资金编号"),
            "拨付金额": float(row.get("拨付金额", 0) or 0),
            "拨付日期": row.get("拨付日期"),
            "status": row.get("status"),
            "使用项目": row.get("使用项目"),
        }
        fund_year = parse_funding_year(row)
        if fund_year is None:
            reason = "拨付日期为空" if not str(row.get("拨付日期") or "").strip() else "拨付日期不合法"
            pending_vouchers.append({**voucher, "reason": reason})
            continue

        identity = voucher_identity(row)
        if identity in seen_identities:
            duplicates.append({**voucher, "reason": "同号凭证重复提交，金额只记一次"})
            continue

        if row.get("status") not in COUNTED_STATUSES:
            other_year.append({**voucher, "reason": f"状态为{row.get('status')}，不参与年度拨付取数"})
            continue

        seen_identities.add(identity)
        if fund_year == year:
            included.append(voucher)
        else:
            other_year.append({
                **voucher,
                "funding_year": fund_year,
                "reason": f"拨付日期属于{fund_year}年，对{year}年度报告贡献为0",
            })

    included.sort(key=lambda item: int(item["funding_id"]))
    amount_total = round(sum(item["拨付金额"] for item in included), 2)
    return {
        "year": year,
        "included_vouchers": included,
        "other_year_vouchers": other_year,
        "pending_vouchers": pending_vouchers,
        "duplicate_vouchers": duplicates,
        "voucher_count": len(included),
        "allocated_total": amount_total,
        # 其他年份凭证对本年度合计的贡献必须恒为 0。
        "other_year_contribution": 0.0,
    }


def snapshot_fingerprint(snapshot: dict[str, Any]) -> list[list[Any]]:
    """清单指纹：参与取数凭证的身份、金额与日期，用于发布前漂移检测。"""
    return [
        [item["funding_id"], item["资金编号"], item["拨付金额"], item["拨付日期"]]
        for item in snapshot["included_vouchers"]
    ]


class AuditService:
    """年度核验取数与审定发布的内存状态机。"""

    def __init__(self) -> None:
        self._checklists: dict[int, list[dict[str, Any]]] = {}
        self._publish_requests: dict[str, dict[str, Any]] = {}
        self._supplements: list[dict[str, Any]] = []
        # 已提交凭证身份（编号+金额+日期）→ 首次登记的凭证ID，用于识别
        # 同号入账回执迟到时出纳对同一笔拨付的重复提交。
        self._submitted_identities: dict[tuple[Any, ...], int] = {}
        self._request_seq = 0
        self._supplement_seq = 0

    # ----- 清单 -----
    def create_checklist(self, report_id: int) -> tuple[dict[str, Any] | None, str]:
        report = store.find(REPORT_MODULE, report_id)
        if report is None:
            return None, f"报告 {report_id} 不存在"
        year = report_year_of(report)
        if year is None:
            return None, f"报告 {report_id} 的报告年份不合法，无法按年取数"

        snapshot = classify_funding(year)
        versions = self._checklists.setdefault(report_id, [])
        version = len(versions) + 1
        checklist = {
            "checklist_id": f"CL-{report_id}-{version}",
            "report_id": report_id,
            "year": year,
            "version": version,
            "status": "已核验",
            "created_at": now_stamp(),
            "snapshot": snapshot,
            "fingerprint": snapshot_fingerprint(snapshot),
            "allocated_total": snapshot["allocated_total"],
            "voucher_count": snapshot["voucher_count"],
            "pending_vouchers": snapshot["pending_vouchers"],
            "other_year_vouchers": snapshot["other_year_vouchers"],
            "included_vouchers": snapshot["included_vouchers"],
            "duplicate_vouchers": snapshot["duplicate_vouchers"],
            "other_year_contribution": 0.0,
            # 已被后续清单替代的旧清单仍保留快照，仅状态改为已替代。
        }
        versions.append(checklist)
        # 新清单生效后，同报告此前仍处于“已核验”的旧清单标记为已替代；
        # 已用于发布的清单保留其发布状态，全部旧快照仍可回看。
        for older in versions[:-1]:
            if older["status"] == "已核验":
                older["status"] = "已替代"
        return checklist, (
            f"{year}年度审定取数清单已核验：纳入{checklist['voucher_count']}笔凭证，"
            f"拨付合计{checklist['allocated_total']}万元；待核凭证"
            f"{len(checklist['pending_vouchers'])}笔，其他年份凭证贡献0元"
        )

    def list_checklists(self, report_id: int) -> list[dict[str, Any]]:
        return list(self._checklists.get(report_id, []))

    def get_checklist(self, checklist_id: str) -> dict[str, Any] | None:
        for versions in self._checklists.values():
            for checklist in versions:
                if checklist["checklist_id"] == checklist_id:
                    return checklist
        return None

    def latest_checklist(self, report_id: int) -> dict[str, Any] | None:
        versions = self._checklists.get(report_id)
        return versions[-1] if versions else None

    # ----- 审定发布（同清单、同数额、幂等） -----
    def publish(
        self, report_id: int, checklist_id: str, request_id: str | None
    ) -> tuple[dict[str, Any] | None, str]:
        report = store.find(REPORT_MODULE, report_id)
        if report is None:
            return None, f"报告 {report_id} 不存在"

        # 幂等：同一发布请求标识重送时，直接回放首次的发布/退回结果。
        if request_id and request_id in self._publish_requests:
            record = self._publish_requests[request_id]
            return record, f"发布请求{request_id}已处理，回放原结果：{record['result']}"

        checklist = self.get_checklist(checklist_id)
        if checklist is None or checklist["report_id"] != report_id:
            return None, "审定取数清单不存在或不属于该报告"
        if checklist["status"] == "已替代":
            return None, "该清单已被新核验清单替代，请使用最新清单办理审定发布"

        if report.get("status") == PUBLISHED_STATUS:
            published_record = next(
                (
                    item for item in reversed(self._publish_requests.values())
                    if item["report_id"] == report_id and item["published"]
                ),
                None,
            )
            if published_record:
                return published_record, (
                    f"报告已发布（请求{published_record['request_id']}），"
                    "不能重复发布；如需调整请先退回重核并核验新清单"
                )

        year = report_year_of(report)
        if year is None or year != checklist["year"]:
            return None, "清单年份与报告年份不一致，不能办理审定发布"

        # 发布前用同一口径重新取数，与本次核验清单逐项比对。
        fresh = classify_funding(year)
        mismatch = self._diff_snapshot(checklist["snapshot"], fresh)

        self._request_seq += 1
        record_id = request_id or f"REQ-AUTO-{self._request_seq}"
        if mismatch:
            record = {
                "request_id": record_id,
                "report_id": report_id,
                "checklist_id": checklist_id,
                "result": "退回重核",
                "published": False,
                "reasons": mismatch,
                "checklist_total": checklist["allocated_total"],
                "current_total": fresh["allocated_total"],
                "created_at": now_stamp(),
            }
            self._publish_requests[record_id] = record
            return record, (
                "取数清单与当前资金凭证不一致，已退回重核：" + "；".join(mismatch)
            )

        # 数额与凭证清单来自同一次核验，确认一致后才落地发布。
        report["status"] = PUBLISHED_STATUS
        report["pending"] = False
        record = {
            "request_id": record_id,
            "report_id": report_id,
            "checklist_id": checklist_id,
            "result": "已发布",
            "published": True,
            "published_total": checklist["allocated_total"],
            "voucher_count": checklist["voucher_count"],
            "included_vouchers": checklist["included_vouchers"],
            "created_at": now_stamp(),
        }
        self._publish_requests[record_id] = record
        checklist["status"] = "已用于发布"
        return record, (
            f"审定发布成功：发布金额{record['published_total']}万元，"
            f"凭证{record['voucher_count']}笔，全部来自清单{checklist_id}"
        )

    @staticmethod
    def _diff_snapshot(
        saved: dict[str, Any], fresh: dict[str, Any]
    ) -> list[str]:
        reasons: list[str] = []
        saved_by_id = {item["funding_id"]: item for item in saved["included_vouchers"]}
        fresh_by_id = {item["funding_id"]: item for item in fresh["included_vouchers"]}

        added = sorted(set(fresh_by_id) - set(saved_by_id))
        removed = sorted(set(saved_by_id) - set(fresh_by_id))
        if added:
            reasons.append("清单核验后新增同年度已拨付凭证：" + "、".join(str(i) for i in added))
        if removed:
            reasons.append("清单内凭证已不再满足取数条件：" + "、".join(str(i) for i in removed))
        for funding_id in sorted(set(saved_by_id) & set(fresh_by_id)):
            old = saved_by_id[funding_id]
            new = fresh_by_id[funding_id]
            if old["拨付金额"] != new["拨付金额"]:
                reasons.append(
                    f"凭证{funding_id}金额由{old['拨付金额']}变为{new['拨付金额']}"
                )
            if old["拨付日期"] != new["拨付日期"]:
                reasons.append(
                    f"凭证{funding_id}拨付日期由{old['拨付日期']}变为{new['拨付日期']}"
                )
        if saved["allocated_total"] != fresh["allocated_total"] and not reasons:
            reasons.append(
                f"拨付合计由{saved['allocated_total']}变为{fresh['allocated_total']}"
            )
        return reasons

    def get_publish_result(self, request_id: str) -> dict[str, Any] | None:
        return self._publish_requests.get(request_id)

    def list_publish_records(self, report_id: int) -> list[dict[str, Any]]:
        return [
            record
            for record in self._publish_requests.values()
            if record["report_id"] == report_id
        ]

    # ----- 凭证侧：审定入口与补审 -----
    def funding_audit_entry(self, funding_id: int) -> dict[str, Any]:
        row = store.find(FUNDING_MODULE, funding_id)
        if row is None:
            return {"funding_id": funding_id, "found": False, "audit_state": "凭证不存在"}

        identity = voucher_identity(row)
        related: list[dict[str, Any]] = []
        for report_id, versions in self._checklists.items():
            for checklist in versions:
                covered_ids = {
                    item["funding_id"] for item in checklist["included_vouchers"]
                }
                covered_codes = {
                    f"{FUNDING_MODULE}:{item['资金编号']}"
                    for item in checklist["included_vouchers"]
                    if item.get("资金编号")
                }
                if funding_id in covered_ids or identity in covered_codes:
                    related.append({
                        "checklist_id": checklist["checklist_id"],
                        "report_id": report_id,
                        "year": checklist["year"],
                        "version": checklist["version"],
                        "status": checklist["status"],
                        "allocated_total": checklist["allocated_total"],
                    })

        pending_supplements = [
            item for item in self._supplements
            if item["funding_id"] == funding_id and item["status"] == "等待补审"
        ]
        # 未进入任何清单的凭证（无论是否已有在途补审申请）统一显示等待补审。
        state = "已纳入审定取数清单" if related else "等待补审"
        return {
            "funding_id": funding_id,
            "found": True,
            "资金编号": row.get("资金编号"),
            "audit_state": state,
            "checklists": related,
            "pending_supplements": pending_supplements,
        }

    def submit_voucher(
        self, funding_id: int, request_id: str | None, remark: str | None = None
    ) -> tuple[dict[str, Any] | None, str]:
        """出纳（重新）提交一笔拨付凭证。

        按“资金编号 + 金额 + 拨付日期”判定是否为同一笔拨付的重复提交：
        重复提交不产生新凭证、金额不重复记账，只回执既有凭证。
        """
        row = store.find(FUNDING_MODULE, funding_id)
        if row is None:
            return None, f"资金凭证 {funding_id} 不存在"

        dedup_key = f"voucher-submit:{request_id}" if request_id else None
        if dedup_key and dedup_key in self._publish_requests:
            record = self._publish_requests[dedup_key]
            return record, f"提交请求{request_id}已处理，回放原结果，未重复记账"

        identity = (
            row.get("资金编号"),
            float(row.get("拨付金额", 0) or 0),
            row.get("拨付日期"),
        )
        # 先看是否为对同一凭证/同号凭证的重复提交。
        duplicate_of = self._submitted_identities.get(identity)
        if duplicate_of is None:
            for other in store.rows(FUNDING_MODULE):
                if other.get("id") == row.get("id"):
                    continue
                if (
                    other.get("资金编号") == row.get("资金编号")
                    and float(other.get("拨付金额", 0) or 0) == float(row.get("拨付金额", 0) or 0)
                    and other.get("拨付日期") == row.get("拨付日期")
                ):
                    duplicate_of = other.get("id")
                    break

        result = {
            "request_id": request_id or f"VOUCHER-AUTO-{self._request_seq + 1}",
            "funding_id": funding_id,
            "资金编号": row.get("资金编号"),
            "duplicate": duplicate_of is not None,
            "duplicate_of": duplicate_of,
            "amount_recorded": 0.0 if duplicate_of is not None else float(row.get("拨付金额", 0) or 0),
            "remark": remark,
            "created_at": now_stamp(),
        }
        self._request_seq += 1
        if dedup_key:
            self._publish_requests[dedup_key] = result
        if duplicate_of is not None:
            return result, (
                f"凭证{row.get('资金编号')}与凭证{duplicate_of}为同一笔拨付，"
                "金额只记一次，未重复入账"
            )
        # 首次提交登记身份，后续同号同额同日提交即判重。
        self._submitted_identities[identity] = funding_id
        return result, f"凭证{row.get('资金编号')}提交成功，金额{result['amount_recorded']}万元已登记"

    def request_supplement(
        self, funding_id: int, report_id: int, reason: str
    ) -> tuple[dict[str, Any] | None, str]:
        row = store.find(FUNDING_MODULE, funding_id)
        if row is None:
            return None, f"资金凭证 {funding_id} 不存在"
        report = store.find(REPORT_MODULE, report_id)
        if report is None:
            return None, f"报告 {report_id} 不存在"

        open_request = next(
            (
                item for item in self._supplements
                if item["funding_id"] == funding_id
                and item["report_id"] == report_id
                and item["status"] == "等待补审"
            ),
            None,
        )
        if open_request:
            return open_request, "该凭证已有在途补审申请，请勿重复发起"

        self._supplement_seq += 1
        supplement = {
            "supplement_id": f"SUP-{self._supplement_seq}",
            "funding_id": funding_id,
            "report_id": report_id,
            "资金编号": row.get("资金编号"),
            "reason": reason,
            "status": "等待补审",
            "created_at": now_stamp(),
            "resolved_checklist_id": None,
        }
        self._supplements.append(supplement)
        return supplement, f"凭证{row.get('资金编号')}补审申请已发起，等待编制员核验新清单"

    def supplement_review(
        self, supplement_id: str
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str]:
        supplement = next(
            (item for item in self._supplements if item["supplement_id"] == supplement_id),
            None,
        )
        if supplement is None:
            return None, None, f"补审申请 {supplement_id} 不存在"
        if supplement["status"] != "等待补审":
            return None, supplement, f"补审申请{supplement_id}已处理，不能重复核验"

        row = store.find(FUNDING_MODULE, supplement["funding_id"])
        if row is None:
            return None, supplement, "补审凭证已不存在，无法核验"

        report_id = supplement["report_id"]
        report = store.find(REPORT_MODULE, report_id)
        year = report_year_of(report) if report else None
        if year is None:
            return None, supplement, "报告年份不合法，无法核验"

        checklist, message = self.create_checklist(report_id)
        if checklist is None:
            return None, supplement, message

        covered = any(
            item["funding_id"] == supplement["funding_id"]
            for item in checklist["included_vouchers"]
        ) or any(
            item["funding_id"] == supplement["funding_id"]
            for item in checklist["pending_vouchers"]
        )
        supplement["status"] = "已补审" if covered else "凭证未进入取数范围"
        supplement["resolved_checklist_id"] = checklist["checklist_id"]
        return checklist, supplement, (
            f"补审核验完成，新清单{checklist['checklist_id']}{'已包含' if covered else '未包含'}该凭证"
        )

    def list_supplements(self, report_id: int | None = None) -> list[dict[str, Any]]:
        if report_id is None:
            return list(self._supplements)
        return [item for item in self._supplements if item["report_id"] == report_id]

    def reset(self) -> None:
        """测试辅助：清空全部核验状态。"""
        self._checklists.clear()
        self._publish_requests.clear()
        self._supplements.clear()
        self._submitted_identities.clear()
        self._request_seq = 0
        self._supplement_seq = 0


audit_service = AuditService()
