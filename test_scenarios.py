"""Multi-scenario regression test for the Groq-hosted EDMOnd agent.

Runs three independent conversations (fresh chat session each) and prints, per turn:
  - User input
  - Which tools were called (name + args + result snippet)
  - The assistant's final reply

Also asserts the EXPECTED tool was (or was not) called on each turn so a failure
is visible at a glance.
"""

import json

from agent import build_chat, send
from tools import TOOL_CALLS


def run_turn(chat, user_input, expect_tool):
    """Send one turn; return the list of tools called this turn (names only)."""
    calls_before = len(TOOL_CALLS)
    reply = send(chat, user_input)
    new_calls = TOOL_CALLS[calls_before:]
    called = [c["tool"] for c in new_calls]

    print(f"\nUser: {user_input}")
    if new_calls:
        for c in new_calls:
            preview = json.dumps(c["result"])
            if len(preview) > 180:
                preview = preview[:180] + "..."
            print(f"   [tool] {c['tool']}({c['args']}) -> {preview}")
    else:
        print("   [tool] (none)")
    print(f"Assistant: {reply}")

    # Check expectation
    if expect_tool is None:
        ok = len(called) == 0
        exp_str = "no tool"
    else:
        ok = expect_tool in called
        exp_str = expect_tool
    print(f"   CHECK: expected={exp_str} | got={called or 'none'} | {'PASS' if ok else 'FAIL'}")
    return ok


def scenario(title, turns):
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)
    chat = build_chat()
    results = []
    for user_input, expect_tool in turns:
        results.append(run_turn(chat, user_input, expect_tool))
    return results


def main():
    all_results = []

    # --- Scenario 1: original case-study 5-turn smoke test ---
    all_results += scenario(
        "SCENARIO 1 — Case-study 5-turn (program -> deadline -> status -> escalation -> docs)",
        [
            ("Hi, what programs do you offer in computer science?", "get_program_info"),
            ("What's the application deadline for that?", "get_deadlines"),
            ("I already applied. My ID is APP-1042. What's my status?", "check_application_status"),
            ("Can I get a fee waiver?", None),
            ("What documents do I still need to submit?", "check_application_status"),
        ],
    )

    # --- Scenario 2: enhanced dataset — progress / steps-left logic + redirect ---
    all_results += scenario(
        "SCENARIO 2 — Progress tracking (APP-1045 Aisha, Mech Eng) + off-topic redirect",
        [
            ("Hey, I'm APP-1045. How many steps do I have left in my application?", "check_application_status"),
            ("Ugh this is stressful. Got any good headphone recommendations for studying?", None),
            ("Fine. What documents am I still missing?", "check_application_status"),
            ("When does my program decide?", "get_deadlines"),
        ],
    )

    # --- Scenario 3: different program + accepted applicant + grounding test ---
    all_results += scenario(
        "SCENARIO 3 — Data Science program info, accepted MBA applicant, hallucination guard",
        [
            ("Tell me about your data science program — duration and tuition?", "get_program_info"),
            ("My ID is APP-1044, am I in?", "check_application_status"),
            ("Do you have an Astrophysics masters?", "get_program_info"),
        ],
    )

    passed = sum(all_results)
    total = len(all_results)
    print("\n" + "=" * 72)
    print(f"SUMMARY: {passed}/{total} turn-level checks passed")
    print("=" * 72)


if __name__ == "__main__":
    main()
