"""Evaluate proposals without giving the model the review labels or approving writes."""
import argparse
import json
import tempfile
import os
import subprocess

from sales_followup.workshop import FEATURE_DIR, NeedsCompanyReview, generate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("meetings", nargs="*", default=[f"M{i:02}" for i in range(1, 9)] + ["AMB", "MISS"])
    args = parser.parse_args()
    data = FEATURE_DIR / "data"
    review = json.loads((data/"review/M01_M08_independent_review.json").read_text(encoding="utf-8"))
    labels = {x["meeting_id"]: x for x in review["reviewed_cases"]}
    out = FEATURE_DIR / "runs" / "followup_eval"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        os.environ["SALES_CRM_DB_PATH"] = os.path.join(scratch, "crm.sqlite3")
        evaluate(args.meetings, data, labels, out)


def evaluate(meetings, data, labels, out):
    for key in meetings:
        if key in {"AMB", "MISS"}:
            name, expected = ("새봄", "ambiguous") if key == "AMB" else ("가상미등록상사", "not_found")
            source = f"고객사: {name}\n영업 담당자: 정식 법인명은 추가 확인이 필요합니다."
            run = {"case": key, "input": source, "expected": expected, "blocked_as_expected": False}
            try:
                generate(source)
            except NeedsCompanyReview as exc:
                run.update(blocked_as_expected=expected in str(exc), observed=str(exc))
            except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
                run["error"] = str(exc)
            (out/f"{key}.json").write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
            print(key, run, flush=True)
            continue
        source = (data/"meetings"/f"{key}_transcript.txt").read_text(encoding="utf-8")
        ref = labels[key]
        expected = sorted((a["owner"], a["due_date"]) for a in ref["action_items"]
                          if a["classification"] in {"customer_followup", "confirmed_customer_followup_and_calendar_event"})
        events = [e["date_time"] for e in ref["calendar_events"] if e["status"] == "confirmed_create_event"]
        run = {"meeting": key, "expected_owner_dates": expected, "expected_events": events}
        try:
            report, trace = generate(source)
            tasks = sorted((a.owner, a.date) for a in report.items if a.kind == "task")
            actual_events = sorted(a.date for a in report.items if a.kind == "next_contact")
            run.update(proposal=report.model_dump(), calls=trace, actual_owner_dates=tasks,
                       owner_dates_match=tasks == expected,
                       event_dates_match=actual_events == sorted(x[:10] for x in events))
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
            run["error"] = str(exc)
        path = out / f"{key}.json"
        path.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
        print(key, run.get("error") or (run["owner_dates_match"], run["event_dates_match"]), flush=True)
        if "usage limit" in run.get("error", "").lower():
            print("Codex usage limit reached. Resume with the remaining meeting IDs.", flush=True)
            break


if __name__ == "__main__":
    main()
