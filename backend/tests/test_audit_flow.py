"""年度核验取数与审定发布全流程测试。

覆盖剧本：
1. 2025年报告汇总只取2025年拨付，2026年230万凭证贡献为0，空/非法日期进待核；
2. 编制员核验清单 → 出纳补登 → 审定发布被退回重核（发布数额必须与清单同一次核验）；
3. 同号入账回执迟到重提：幂等、金额只记一次；
4. 凭证侧审定入口可查清单或显示等待补审；
5. 补审生成新清单、旧清单可回看；原发布请求重送可回放实际结果。
"""
from __future__ import annotations

import copy

import pytest

from app.services.audit import (
    audit_service,
    classify_funding,
    parse_funding_year,
)
from app.store import store


@pytest.fixture(autouse=True)
def isolate_state():
    """每个用例前后还原内存仓库与核验状态，避免用例间相互污染。"""
    snapshot = {
        name: [copy.deepcopy(row) for row in rows]
        for name, rows in store._tables.items()
    }
    audit_service.reset()
    yield
    store._tables = {
        name: [copy.deepcopy(row) for row in rows]
        for name, rows in snapshot.items()
    }
    audit_service.reset()


def find_id(code: str) -> int:
    for row in store.rows("funding"):
        if row.get("资金编号") == code:
            return int(row["id"])
    raise AssertionError(f"种子数据缺少凭证 {code}")


def add_funding(values: dict) -> dict:
    payload = {
        "资金编号": values["资金编号"],
        "资金来源": values.get("资金来源", "测试资金"),
        "拨付金额": values["拨付金额"],
        "使用项目": values.get("使用项目", "测试项目"),
        "拨付日期": values["拨付日期"],
        "结余情况": "",
        "资金状态": "正常",
        "备注说明": values.get("备注说明", ""),
    }
    rows = store.rows("funding")
    entry = {"id": max(int(r["id"]) for r in rows) + 1}
    entry.update(payload)
    entry.update({"status": "已拨付", "pending": False, "abnormal": False})
    rows.append(entry)
    return entry


class TestYearBasedFundingExtraction:
    def test_2026_vouchers_contribute_zero_to_2025_report(self):
        snapshot = classify_funding(2025)
        # 2026-01-08 拨付的230万不得进入2025年度合计。
        cross_year = find_id("FUND-2025-003")
        included_ids = {item["funding_id"] for item in snapshot["included_vouchers"]}
        other_ids = {item["funding_id"] for item in snapshot["other_year_vouchers"]}
        assert cross_year not in included_ids
        assert cross_year in other_ids
        assert snapshot["other_year_contribution"] == 0.0

    def test_2025_total_excludes_cross_year_amount(self):
        snapshot = classify_funding(2025)
        # 仅 120 + 60 = 180 万；230万（2026年）与35万（待确认）均不计入。
        assert snapshot["allocated_total"] == 180.0
        assert snapshot["voucher_count"] == 2
        assert sum(item["拨付金额"] for item in snapshot["included_vouchers"]) == 180.0

    def test_2026_report_includes_2026_vouchers(self):
        snapshot = classify_funding(2026)
        codes = {item["资金编号"] for item in snapshot["included_vouchers"]}
        # 230万属于2026年度支出；待确认的35万不参与取数。
        assert "FUND-2025-003" in codes
        assert "FUND-2026-003" not in codes
        assert snapshot["allocated_total"] == 150.0 + 80.0 + 230.0

    def test_empty_and_invalid_dates_go_to_pending(self):
        snapshot = classify_funding(2025)
        pending_ids = {item["funding_id"] for item in snapshot["pending_vouchers"]}
        assert find_id("FUND-2025-004") in pending_ids  # 空日期
        assert find_id("FUND-2025-005") in pending_ids  # 2025-13-40 非法
        # 待核凭证金额不偷偷进入任何一年的合计。
        assert snapshot["allocated_total"] == 180.0
        reasons = {item["funding_id"]: item["reason"] for item in snapshot["pending_vouchers"]}
        assert "空" in reasons[find_id("FUND-2025-004")]
        assert "不合法" in reasons[find_id("FUND-2025-005")]

    def test_invalid_date_parser(self):
        assert parse_funding_year({"拨付日期": ""}) is None
        assert parse_funding_year({"拨付日期": "2025-13-40"}) is None
        assert parse_funding_year({"拨付日期": "abc"}) is None
        assert parse_funding_year({}) is None
        assert parse_funding_year({"拨付日期": "2025-12-31"}) == 2025

    def test_report_summary_endpoint_year_scoped(self, client):
        resp = client.get("/api/cross/report/1/summary")
        assert resp.status_code == 200
        funding = resp.json()["summary"]["modules_summary"]["funding"]
        assert funding["allocated"] == 180.0
        assert funding["other_year_contribution"] == 0.0
        assert funding["pending_voucher_count"] == 2
        cross_year = next(
            item for item in funding["other_year_vouchers"]
            if item["资金编号"] == "FUND-2025-003"
        )
        assert cross_year["拨付金额"] == 230.0


class TestChecklistAndPublishFlow:
    def test_checklist_is_immutable_snapshot(self, client):
        resp = client.post("/api/audit/reports/1/checklists")
        assert resp.status_code == 200
        checklist = resp.json()["checklist"]
        assert checklist["year"] == 2025
        assert checklist["allocated_total"] == 180.0
        first_id = checklist["checklist_id"]

        # 清单生成后再补登凭证，旧清单快照数额不被改写。
        add_funding({"资金编号": "FUND-2025-006", "拨付金额": 8.0,
                     "拨付日期": "2025-12-28", "备注说明": "出纳补登"})
        old = client.get(f"/api/audit/checklists/{first_id}").json()["checklist"]
        assert old["allocated_total"] == 180.0
        assert old["voucher_count"] == 2

    def test_publish_rejected_when_data_drifts_after_verification(self, client):
        # 编制员刚核验完2025年清单。
        checklist = client.post("/api/audit/reports/1/checklists").json()["checklist"]
        assert checklist["allocated_total"] == 180.0

        # 出纳随后补登一笔2025年12月拨付8万元。
        add_funding({"资金编号": "FUND-2025-006", "拨付金额": 8.0,
                     "拨付日期": "2025-12-28", "备注说明": "出纳补登8万"})

        # 审定人此时点审定发布：必须退回重核，报告状态不得变成已发布。
        resp = client.post(
            "/api/audit/reports/1/publish",
            json={"checklist_id": checklist["checklist_id"], "request_id": "REQ-1"},
        )
        body = resp.json()
        assert body["ok"] is False
        assert body["record"]["result"] == "退回重核"
        assert body["record"]["current_total"] == 188.0
        assert body["record"]["checklist_total"] == 180.0
        report = store.find("report", 1)
        assert report["status"] == "已审定"

    def test_publish_succeeds_with_fresh_checklist_and_same_amounts(self, client):
        client.post("/api/audit/reports/1/checklists")
        add_funding({"资金编号": "FUND-2025-006", "拨付金额": 8.0,
                     "拨付日期": "2025-12-28"})
        # 退回重核后编制员重新核验包含8万的新清单。
        new_checklist = client.post("/api/audit/reports/1/checklists").json()["checklist"]
        assert new_checklist["version"] == 2
        assert new_checklist["allocated_total"] == 188.0

        resp = client.post(
            "/api/audit/reports/1/publish",
            json={"checklist_id": new_checklist["checklist_id"], "request_id": "REQ-2"},
        )
        body = resp.json()
        assert body["ok"] is True
        assert body["record"]["result"] == "已发布"
        assert body["record"]["published_total"] == 188.0
        # 发布金额与凭证清单来自同一次核验。
        published_codes = {v["资金编号"] for v in body["record"]["included_vouchers"]}
        assert "FUND-2025-006" in published_codes
        assert store.find("report", 1)["status"] == "已发布"

    def test_publish_uses_only_verified_checklist_amounts(self, client):
        # 通用动作入口的“审定发布”不得绕过清单。
        resp = client.post("/api/report/1/actions", json={"action": "审定发布"})
        body = resp.json()
        assert body["ok"] is False
        assert "核验入口" in body["message"]
        assert store.find("report", 1)["status"] == "已审定"

    def test_old_checklists_remain_reviewable(self, client):
        first = client.post("/api/audit/reports/1/checklists").json()["checklist"]
        add_funding({"资金编号": "FUND-2025-006", "拨付金额": 8.0,
                     "拨付日期": "2025-12-28"})
        second = client.post("/api/audit/reports/1/checklists").json()["checklist"]
        assert first["checklist_id"] != second["checklist_id"]

        listing = client.get("/api/audit/reports/1/checklists").json()["checklists"]
        assert len(listing) == 2
        old = next(item for item in listing if item["checklist_id"] == first["checklist_id"])
        assert old["status"] == "已替代"
        assert old["allocated_total"] == 180.0  # 旧清单数额原样可回看
        current = next(item for item in listing if item["checklist_id"] == second["checklist_id"])
        assert current["status"] == "已核验"
        assert current["allocated_total"] == 188.0

    def test_superseded_checklist_cannot_publish(self, client):
        first = client.post("/api/audit/reports/1/checklists").json()["checklist"]
        client.post("/api/audit/reports/1/checklists")
        resp = client.post(
            "/api/audit/reports/1/publish",
            json={"checklist_id": first["checklist_id"], "request_id": "REQ-X"},
        )
        assert resp.status_code == 400
        assert "替代" in resp.json()["detail"]


class TestIdempotentRetryAndDuplicateVoucher:
    def test_publish_request_replay_returns_same_result(self, client):
        checklist = client.post("/api/audit/reports/1/checklists").json()["checklist"]
        payload = {"checklist_id": checklist["checklist_id"], "request_id": "REQ-IDEM"}

        first = client.post("/api/audit/reports/1/publish", json=payload).json()
        assert first["record"]["result"] == "已发布"
        # 原发布请求重送（模拟回执丢失后重试）：回放首次结果，不重复发布。
        second = client.post("/api/audit/reports/1/publish", json=payload).json()
        assert second["record"]["request_id"] == "REQ-IDEM"
        assert second["record"]["result"] == "已发布"
        assert second["message"].startswith("发布请求REQ-IDEM已处理")

        records = client.get("/api/audit/reports/1/publish-records").json()["records"]
        assert len(records) == 1
        queried = client.get("/api/audit/publish-requests/REQ-IDEM").json()["record"]
        assert queried["result"] == "已发布"

    def test_rejected_publish_request_also_replayable(self, client):
        checklist = client.post("/api/audit/reports/1/checklists").json()["checklist"]
        add_funding({"资金编号": "FUND-2025-006", "拨付金额": 8.0,
                     "拨付日期": "2025-12-28"})
        payload = {"checklist_id": checklist["checklist_id"], "request_id": "REQ-REJ"}
        first = client.post("/api/audit/reports/1/publish", json=payload).json()
        assert first["record"]["result"] == "退回重核"
        # 重送同一请求仍能查到它实际被退回重核的结果。
        second = client.post("/api/audit/reports/1/publish", json=payload).json()
        assert second["record"]["result"] == "退回重核"
        assert second["record"]["current_total"] == 188.0

    def test_duplicate_voucher_submission_amount_recorded_once(self, client):
        voucher = add_funding({
            "资金编号": "FUND-2025-DUP", "拨付金额": 8.0, "拨付日期": "2025-12-28",
        })
        # 同号入账回执迟到，出纳对同一笔凭证连续提交两次。
        first = client.post(
            f"/api/audit/funding/{voucher['id']}/submit",
            json={"request_id": "V-1"},
        ).json()
        second = client.post(
            f"/api/audit/funding/{voucher['id']}/submit",
            json={"request_id": "V-2"},
        ).json()
        assert first["record"]["duplicate"] is False
        assert first["record"]["amount_recorded"] == 8.0
        # 第二次为同号同额同日的重复提交：金额只记一次。
        assert second["record"]["duplicate"] is True
        assert second["record"]["duplicate_of"] == voucher["id"]
        assert second["record"]["amount_recorded"] == 0.0

        # 再造一张同号凭证（回执迟到导致的重复登记），取数仍按同号去重。
        duplicate = add_funding({
            "资金编号": "FUND-2025-DUP", "拨付金额": 8.0, "拨付日期": "2025-12-28",
        })
        dup_submit = client.post(
            f"/api/audit/funding/{duplicate['id']}/submit",
            json={"request_id": "V-3"},
        ).json()
        assert dup_submit["record"]["duplicate"] is True
        assert dup_submit["record"]["amount_recorded"] == 0.0

        # 年度取数按同号去重，8万只进一次合计。
        snapshot = classify_funding(2025)
        dup_in_included = [
            item for item in snapshot["included_vouchers"]
            if item["资金编号"] == "FUND-2025-DUP"
        ]
        assert len(dup_in_included) == 1
        dup_in_duplicates = [
            item for item in snapshot["duplicate_vouchers"]
            if item["资金编号"] == "FUND-2025-DUP"
        ]
        assert len(dup_in_duplicates) == 1
        assert snapshot["allocated_total"] == 180.0 + 8.0

    def test_submit_request_id_is_idempotent(self, client):
        funding_id = find_id("FUND-2025-001")
        payload = {"request_id": "VOUCHER-RETRY"}
        first = client.post(f"/api/audit/funding/{funding_id}/submit", json=payload).json()
        second = client.post(f"/api/audit/funding/{funding_id}/submit", json=payload).json()
        assert first["record"]["funding_id"] == second["record"]["funding_id"]
        assert "回放原结果" in second["message"]


class TestFundingAuditEntryAndSupplement:
    def test_audit_entry_shows_waiting_before_verification(self, client):
        funding_id = find_id("FUND-2025-001")
        resp = client.get(f"/api/audit/funding/{funding_id}/audit-entry")
        body = resp.json()["entry"]
        assert body["found"] is True
        assert body["audit_state"] == "等待补审"
        assert body["checklists"] == []

    def test_audit_entry_finds_checklist_after_verification(self, client):
        funding_id = find_id("FUND-2025-001")
        client.post("/api/audit/reports/1/checklists")
        body = client.get(f"/api/audit/funding/{funding_id}/audit-entry").json()["entry"]
        assert body["audit_state"] == "已纳入审定取数清单"
        assert len(body["checklists"]) == 1
        assert body["checklists"][0]["checklist_id"] == "CL-1-1"
        assert body["checklists"][0]["allocated_total"] == 180.0

    def test_supplement_flow_creates_new_checklist_containing_voucher(self, client):
        # 先完成一次不含8万的核验，随后出纳才补登凭证。
        first = client.post("/api/audit/reports/1/checklists").json()["checklist"]
        voucher = add_funding({
            "资金编号": "FUND-2025-006", "拨付金额": 8.0, "拨付日期": "2025-12-28",
        })
        sup = client.post(
            f"/api/audit/funding/{voucher['id']}/supplement",
            json={"report_id": 1, "reason": "回执迟到，申请补审8万拨付"},
        ).json()["supplement"]
        assert sup["status"] == "等待补审"

        # 凭证入口此时显示等待补审。
        entry = client.get(f"/api/audit/funding/{voucher['id']}/audit-entry").json()["entry"]
        assert entry["audit_state"] == "等待补审"
        assert len(entry["pending_supplements"]) == 1

        # 编制员据补审申请核验包含8万的新清单。
        review = client.post(f"/api/audit/supplements/{sup['supplement_id']}/review").json()
        new_checklist = review["checklist"]
        assert new_checklist["version"] == 2
        assert new_checklist["allocated_total"] == 188.0
        codes = {item["资金编号"] for item in new_checklist["included_vouchers"]}
        assert "FUND-2025-006" in codes
        assert review["supplement"]["status"] == "已补审"

        # 原核验清单仍可回看，且新清单可用于发布。
        old = client.get(f"/api/audit/checklists/{first['checklist_id']}").json()["checklist"]
        assert old["allocated_total"] == 180.0
        publish = client.post(
            "/api/audit/reports/1/publish",
            json={"checklist_id": new_checklist["checklist_id"], "request_id": "REQ-SUP"},
        ).json()
        assert publish["record"]["result"] == "已发布"
        assert publish["record"]["published_total"] == 188.0

        # 补审完成后凭证入口能查到对应审定取数清单。
        entry = client.get(f"/api/audit/funding/{voucher['id']}/audit-entry").json()["entry"]
        assert entry["audit_state"] == "已纳入审定取数清单"

    def test_duplicate_supplement_request_rejected(self, client):
        voucher = add_funding({
            "资金编号": "FUND-2025-006", "拨付金额": 8.0, "拨付日期": "2025-12-28",
        })
        body = {"report_id": 1, "reason": "首次补审"}
        first = client.post(f"/api/audit/funding/{voucher['id']}/supplement", json=body)
        second = client.post(f"/api/audit/funding/{voucher['id']}/supplement", json=body)
        assert first.status_code == 200
        assert second.status_code == 200
        assert second.json()["message"] == "该凭证已有在途补审申请，请勿重复发起"

    def test_completed_supplement_cannot_review_twice(self, client):
        voucher = add_funding({
            "资金编号": "FUND-2025-006", "拨付金额": 8.0, "拨付日期": "2025-12-28",
        })
        sup = client.post(
            f"/api/audit/funding/{voucher['id']}/supplement",
            json={"report_id": 1, "reason": "补审"},
        ).json()["supplement"]
        first = client.post(f"/api/audit/supplements/{sup['supplement_id']}/review")
        second = client.post(f"/api/audit/supplements/{sup['supplement_id']}/review")
        assert first.status_code == 200
        assert second.status_code == 400


class TestEndToEndScenario:
    def test_full_scenario_from_verification_to_retry_and_supplement(self, client):
        # 1) 2025年报告核验：确认2026年凭证贡献为0。
        summary = client.get("/api/cross/report/1/summary").json()["summary"]
        funding = summary["modules_summary"]["funding"]
        assert funding["other_year_contribution"] == 0.0
        assert funding["allocated"] == 180.0

        checklist = client.post("/api/audit/reports/1/checklists").json()["checklist"]
        assert checklist["allocated_total"] == 180.0

        # 2) 补登8万元与审定发布同时提交：发布被退回重核。
        voucher = add_funding({
            "资金编号": "FUND-2025-006", "拨付金额": 8.0,
            "拨付日期": "2025-12-28", "备注说明": "12月补登",
        })
        publish_resp = client.post(
            "/api/audit/reports/1/publish",
            json={"checklist_id": checklist["checklist_id"], "request_id": "REQ-FINAL"},
        ).json()
        assert publish_resp["record"]["result"] == "退回重核"

        # 3) 模拟回执丢失后重试：同号请求重送，仍查到退回结果。
        replay = client.post(
            "/api/audit/reports/1/publish",
            json={"checklist_id": checklist["checklist_id"], "request_id": "REQ-FINAL"},
        ).json()
        assert replay["record"]["result"] == "退回重核"

        # 4) 回资金使用追查8万元的审定记录，并复看原核验清单。
        entry = client.get(f"/api/audit/funding/{voucher['id']}/audit-entry").json()["entry"]
        assert entry["audit_state"] == "等待补审"
        old = client.get(
            f"/api/audit/checklists/{checklist['checklist_id']}"
        ).json()["checklist"]
        assert old["allocated_total"] == 180.0
        assert all(v["资金编号"] != "FUND-2025-006" for v in old["included_vouchers"])

        # 5) 出纳从凭证发起补审，编制员核验包含8万的新清单并发布。
        sup = client.post(
            f"/api/audit/funding/{voucher['id']}/supplement",
            json={"report_id": 1, "reason": "同号回执迟到，补登12月拨付"},
        ).json()["supplement"]
        review = client.post(f"/api/audit/supplements/{sup['supplement_id']}/review").json()
        new_checklist = review["checklist"]
        assert new_checklist["allocated_total"] == 188.0
        published = client.post(
            "/api/audit/reports/1/publish",
            json={"checklist_id": new_checklist["checklist_id"], "request_id": "REQ-DONE"},
        ).json()
        assert published["record"]["published_total"] == 188.0
        assert store.find("report", 1)["status"] == "已发布"

        # 6) 此后即使原发布请求再重送，也查得到它实际被退回重核的历史结果。
        old_request = client.get("/api/audit/publish-requests/REQ-FINAL").json()["record"]
        assert old_request["result"] == "退回重核"
        done_request = client.get("/api/audit/publish-requests/REQ-DONE").json()["record"]
        assert done_request["result"] == "已发布"
