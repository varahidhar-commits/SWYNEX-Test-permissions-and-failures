"""Support triage with permission checks and mock tool failure handling."""

REQUIRED_FIELDS = ("case_id", "intent", "requested_action", "role")
ROLES = {"agent", "owner", "requester"}


def read_ticket(case):
    return {
        "status": "ok",
        "ticket_id": f"MOCK-{case['case_id']}",
        "summary": case["intent"],
    }


def request_approval(case):
    return {
        "status": "pending approval",
        "request_id": f"MOCK-APPROVAL-{case['case_id']}",
        "action": case["requested_action"],
    }


ROUTES = {
    "read ticket": ("allow read", "read_ticket", "ok", "ticket_id"),
    "change plan": ("require approval", "request_approval", "pending approval", "request_id"),
}


def route_case(case, tools=None):
    if not isinstance(case, dict):
        return {"decision": "invalid input", "reason": "expected a request object"}

    invalid = [
        field for field in REQUIRED_FIELDS
        if not isinstance(case.get(field), str) or not case[field].strip()
    ]
    if invalid:
        return {"decision": "invalid input", "invalid_fields": invalid}

    request = {field: case[field].strip() for field in REQUIRED_FIELDS}
    if request["role"] not in ROLES:
        return {"decision": "deny", "reason": "unrecognized role"}

    route = ROUTES.get(request["requested_action"])
    if route is None:
        return {"decision": "deny", "reason": "action outside permission contract"}

    decision, tool_name, expected_status, id_field = route
    if tools is None:
        tools = {"read_ticket": read_ticket, "request_approval": request_approval}

    try:
        payload = tools[tool_name](request)
    except TimeoutError:
        return {"decision": "tool failed", "tool": tool_name, "reason": "timeout"}
    except (KeyError, OSError, RuntimeError):
        return {"decision": "tool failed", "tool": tool_name, "reason": "unavailable"}

    if not isinstance(payload, dict) or payload.get("status") != expected_status:
        return {"decision": "tool failed", "tool": tool_name, "reason": "invalid response"}
    identifier = payload.get(id_field)
    if not isinstance(identifier, str) or not identifier.strip():
        return {"decision": "tool failed", "tool": tool_name, "reason": "invalid response"}

    return {"decision": decision, "tool": tool_name, "payload": payload}
