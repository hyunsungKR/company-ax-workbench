import sqlite3

import pytest

from sales_followup.workshop import Proposal, Report, save, validate


def proposal(kind="task", owner="정하늘", due="2026-11-26", evidence="목록을 보내겠습니다."):
    return Proposal(kind=kind, owner=owner, date=due, evidence=evidence, text="목록 전달")


source = "정하늘: 목록을 보내겠습니다."


@pytest.mark.parametrize("companies,item,ok", [
    ({"C001"}, proposal(), True),
    (set(), proposal(), False),
    ({"C001", "C002"}, proposal(), False),
    ({"C002"}, proposal(), False),
    ({"C001"}, proposal(evidence="없는 발언"), False),
    ({"C001"}, proposal(owner="다른 담당자"), False),
    ({"C001"}, proposal(due="미정"), False),
    ({"C001"}, proposal(evidence=" "), False),
    ({"C001"}, proposal(kind="open_item", due=""), True),
])
def test_review_gate(companies, item, ok):
    report = Report(company_id="C001", items=[item])
    if ok:
        validate(report, source, companies)
    else:
        with pytest.raises(ValueError):
            validate(report, source, companies)


def test_only_selected_records_persist_and_retry_is_idempotent(tmp_path):
    db = tmp_path/"mock.db"
    assert len(save(db, "M01", "C001", [proposal()])) == 1
    assert len(save(db, "M01", "C001", [proposal()])) == 1
    with pytest.raises(ValueError):
        save(db, "M01", "C001", [proposal(kind="email_draft"), proposal(kind="open_item")])
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT kind FROM approved_followups").fetchall() == [("task",)]
