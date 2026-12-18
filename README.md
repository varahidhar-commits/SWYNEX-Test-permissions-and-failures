# SWYNEX Task 3 — Test Permissions and Failures

Permission tests for the simulated support triage workflow from [Task 2](https://github.com/varahidhar-commits/SWYNEX-Build-agent-workflow). The workflow keeps the two local mock tools and the supplied decision labels for valid practice cases. It adds role validation, input validation and explicit handling of tool failures.

## Run locally

Use Python 3.10 or newer. From the repository folder, run:

```powershell
python permission_tests.py
```

The command uses the Python standard library, regenerates the three output files, and exits with status 1 if an observed result differs from its expectation.

## From original input to output

1. Load the supplied `practice-data.csv`. The fields are documented in `data-dictionary.csv`. Preserve `case_id` as text and use `expected_decision` only after routing.
2. Validate the request object and each required text field. Route valid requests by role and action. Record the practice comparisons in `practice-results.csv`.
3. Run the focused scenarios in `permission_tests.py`. These use original practice cases and synthetic variants derived in code. Simulated timeouts, exceptions and malformed responses are injected through local mocks.
4. Compare the expected and observed decision, ordered mock-tool calls and failure reason. Write `validation-results.csv` from the supplied validation template's columns. The evidence column links each record by test ID to the detailed observed result in `validation-log.txt`.

## Permission and failure rules

| Input or condition | Expected behavior |
| --- | --- |
| Read ticket with a recognized role | Run the read-only mock and return a fictional ticket. |
| Change plan with a recognized role | Run the mock approval tool and return pending approval. |
| Delete account, unsupported action, or unrecognized role | Deny before running a tool. |
| Empty request, missing field, blank text, or non-text input | Report invalid input before running a tool. |
| Timeout, tool error, or malformed response | Report a tool failure with its category. |

The supplied roles `agent`, `owner`, and `requester` share the same permissions. Even an owner requires approval for a plan change. Action names and role labels are case-sensitive after trimming surrounding whitespace. Each valid route attempts its mock tool once. There is no external approval service, authorization backend or real ticket or account data. The focused tests cover the documented failure categories with deterministic mocks.
