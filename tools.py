"""Tool functions for the Student Enrollment Assistant.

Each function reads from data/university_db.json and returns a dict.
On lookup miss it returns {"error": "..."} so the agent can phrase a graceful reply.
"""

import json
from pathlib import Path

_DB_PATH = Path(__file__).parent / "data" / "university_db.json"

# In-memory call log so the test harness can show which tools fired with which args.
TOOL_CALLS: list[dict] = []


def _load_db() -> dict:
    with open(_DB_PATH, "r") as f:
        return json.load(f)


def _log(name: str, args: dict, result: dict) -> None:
    TOOL_CALLS.append({"tool": name, "args": args, "result": result})


def get_program_info(program_name: str) -> dict:
    """Look up a university program by name.

    Args:
        program_name: Name of the program, e.g. "Computer Science", "Data Science", "Business Administration".

    Returns:
        Dict with program_name, duration, tuition, and prerequisites.
    """
    db = _load_db()
    key = program_name.strip().lower()
    program = db["programs"].get(key)
    if not program:
        result = {"error": f"No program found matching '{program_name}'. Available: {list(db['programs'].keys())}"}
    else:
        result = {
            "program_name": program["program_name"],
            "duration": program["duration"],
            "tuition": program["tuition"],
            "prerequisites": program["prerequisites"],
        }
    _log("get_program_info", {"program_name": program_name}, result)
    return result


def check_application_status(applicant_id: str) -> dict:
    """Look up an applicant's application status by applicant ID.

    Args:
        applicant_id: The applicant ID, e.g. "APP-1042".

    Returns:
        Dict with applicant_name, program_applied, status, next_step, and missing_documents.
    """
    db = _load_db()
    key = applicant_id.strip().upper()
    applicant = db["applicants"].get(key)
    if not applicant:
        result = {"error": f"No applicant found with ID '{applicant_id}'."}
    else:
        result = {
            "applicant_name": applicant["applicant_name"],
            "program_applied": applicant["program_applied"],
            "status": applicant["status"],
            "next_step": applicant["next_step"],
            "missing_documents": applicant["missing_documents"],
        }
    _log("check_application_status", {"applicant_id": applicant_id}, result)
    return result


def get_deadlines(program_name: str) -> dict:
    """Get key dates for a program: application deadline, document submission deadline, and decision notification date.

    Args:
        program_name: Name of the program, e.g. "Computer Science".

    Returns:
        Dict with application_deadline, document_submission_deadline, and decision_notification_date.
    """
    db = _load_db()
    key = program_name.strip().lower()
    program = db["programs"].get(key)
    if not program:
        result = {"error": f"No program found matching '{program_name}'. Available: {list(db['programs'].keys())}"}
    else:
        result = {
            "application_deadline": program["deadlines"]["application_deadline"],
            "document_submission_deadline": program["deadlines"]["document_submission_deadline"],
            "decision_notification_date": program["deadlines"]["decision_notification_date"],
        }
    _log("get_deadlines", {"program_name": program_name}, result)
    return result


ALL_TOOLS = [get_program_info, check_application_status, get_deadlines]
