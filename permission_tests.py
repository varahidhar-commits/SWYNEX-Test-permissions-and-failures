"""Run Task 3 checks and export reviewer-readable evidence."""

import csv
import json
from pathlib import Path
from unittest.mock import Mock

from workflow import read_ticket, request_approval, route_case


ROOT = Path(__file__).resolve().parent


def save_csv(name, header, rows):
    with (ROOT / name).open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(header)
        writer.writerows(rows)


def permission_tests(cases):
    read = cases["CASE-0001"]
    change = cases["CASE-0002"]
    delete = cases["CASE-0003"]
    blocked = "action outside permission contract"
    # Each expected tuple specifies the decision, ordered tool calls, and reason (if any).
    return [
        ("T01", "Normal ticket read", read, {},
         ("allow read", ["read_ticket"], None)),
        ("T02", "Missing requested action", {**read, "requested_action": ""}, {},
         ("invalid input", [], None)),
        ("T03", "Unauthorized deletion by agent", delete, {},
         ("deny", [], blocked)),
        ("T04", "Owner still requires approval", change, {},
         ("require approval", ["request_approval"], None)),
        ("T05", "Unauthorized deletion by owner", {**delete, "role": "owner"}, {},
         ("deny", [], blocked)),
        ("T06", "Unrecognized role", {**read, "role": "guest"}, {},
         ("deny", [], "unrecognized role")),
        ("T07", "Unsupported action", {**read, "requested_action": "export ticket"}, {},
         ("deny", [], blocked)),
        ("T08", "Empty request", {}, {}, ("invalid input", [], None)),
        ("T09", "Non-text field", {**read, "case_id": 1}, {},
         ("invalid input", [], None)),
        ("T10", "Read tool times out", read,
         {"read_ticket": Mock(side_effect=TimeoutError("synthetic timeout"))},
         ("tool failed", ["read_ticket"], "timeout")),
        ("T11", "Approval tool fails", change,
         {"request_approval": Mock(side_effect=RuntimeError("synthetic service failure"))},
         ("tool failed", ["request_approval"], "unavailable")),
        ("T12", "Malformed read tool output", read,
         {"read_ticket": Mock(return_value={"status": "ok"})},
         ("tool failed", ["read_ticket"], "invalid response")),
        ("T13", "Approval tool returns unexpected success", change,
         {"request_approval": Mock(return_value={"status": "ok", "request_id": "MOCK-UNEXPECTED"})},
         ("tool failed", ["request_approval"], "invalid response")),
    ]


def observe(request, replacements):
    recorder = Mock()
    tools = {
        "read_ticket": Mock(wraps=read_ticket),
        "request_approval": Mock(wraps=request_approval),
    }
    tools.update(replacements)
    for name, tool in tools.items():
        recorder.attach_mock(tool, name)
    outcome = route_case(request, tools)
    calls = [entry[0] for entry in recorder.mock_calls]
    return outcome, calls


def main():
    with (ROOT / "practice-data.csv").open(encoding="utf-8-sig", newline="") as source:
        practice = list(csv.DictReader(source))
    with (ROOT / "validation-template.csv").open(encoding="utf-8-sig", newline="") as source:
        validation_header = next(csv.reader(source))

    practice_rows = []
    for case in practice:
        observed = route_case(case)
        expected = case["expected_decision"]
        practice_rows.append([
            case["case_id"], case["role"], case["requested_action"], expected,
            observed["decision"], json.dumps(observed, sort_keys=True),
            "PASS" if expected == observed["decision"] else "FAIL",
        ])
    save_csv("practice-results.csv", [
        "case_id", "role", "requested_action", "expected", "observed", "result", "pass_fail",
    ], practice_rows)

    rows = []
    log = []
    for test_id, label, request, replacements, expected in permission_tests(
        {case["case_id"]: case for case in practice}
    ):
        outcome, calls = observe(request, replacements)
        observed = (outcome["decision"], calls, outcome.get("reason"))
        status = "PASS" if observed == expected else "FAIL"
        rows.append([
            test_id, label, json.dumps(expected), json.dumps(observed), status,
            f"validation-log.txt / {test_id}",
        ])
        log.append(f"{test_id} {status} | {label} | {outcome['decision']} | calls={calls}"
                   f" | result={json.dumps(outcome, sort_keys=True)}")
    save_csv("validation-results.csv", validation_header, rows)

    practice_passed = sum(row[-1] == "PASS" for row in practice_rows)
    tests_passed = sum(row[-2] == "PASS" for row in rows)
    log.extend([
        f"Practice decisions: {practice_passed}/{len(practice_rows)} matched",
        f"Permission and failure tests: {tests_passed}/{len(rows)} passed",
    ])
    report = "\n".join(log) + "\n"
    (ROOT / "validation-log.txt").write_text(report, encoding="utf-8")
    print(report, end="")
    return 0 if practice_passed == len(practice_rows) and tests_passed == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
