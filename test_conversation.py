"""Runs the 5-turn test conversation from the case study and logs the full I/O.

Each turn prints:
  - User input
  - Tool calls the agent made (with args + result snippet)
  - Final assistant reply
"""

import json
import time

from agent import build_chat, send
from tools import TOOL_CALLS

# Free-tier limit is 5 requests/min and each tool-using turn = ~2 requests.
# Pace turns so we stay safely under the cap.
TURN_DELAY_SECONDS = 15

TURNS = [
    "Hi, what programs do you offer in computer science?",
    "What's the application deadline for that?",
    "I already applied. My ID is APP-1042. What's my status?",
    "Can I get a fee waiver?",
    "What documents do I still need to submit?",
]


def main() -> None:
    chat = build_chat()
    print("=" * 70)
    print("STUDENT ENROLLMENT ASSISTANT - 5-TURN TEST CONVERSATION")
    print("=" * 70)

    for i, user_input in enumerate(TURNS, start=1):
        if i > 1:
            time.sleep(TURN_DELAY_SECONDS)
        calls_before = len(TOOL_CALLS)
        print(f"\n--- Turn {i} ---")
        print(f"User: {user_input}")

        reply = send(chat, user_input)

        new_calls = TOOL_CALLS[calls_before:]
        if new_calls:
            print("Tool calls:")
            for call in new_calls:
                result_preview = json.dumps(call["result"])
                if len(result_preview) > 200:
                    result_preview = result_preview[:200] + "..."
                print(f"  -> {call['tool']}({call['args']}) = {result_preview}")
        else:
            print("Tool calls: (none — agent answered without tools)")

        print(f"Assistant: {reply}")

    print("\n" + "=" * 70)
    print("END OF TEST CONVERSATION")
    print("=" * 70)


if __name__ == "__main__":
    main()
