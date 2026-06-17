"""Interactive CLI chat with the Student Enrollment Assistant."""

from agent import build_chat, send


def main() -> None:
    print("Student Enrollment Assistant (type 'quit' to exit)")
    print("-" * 60)
    chat = build_chat()
    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user_input:
            continue
        if user_input.lower() in {"quit", "exit"}:
            break
        try:
            reply = send(chat, user_input)
        except Exception as e:
            print(f"\n[error] {e}")
            continue
        print(f"\nAssistant: {reply}")


if __name__ == "__main__":
    main()
