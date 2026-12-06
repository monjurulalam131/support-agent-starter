"""Talk to the agent in the terminal (good for debugging and a quick demo)."""
import db
from agent import run_agent, get_client


def main():
    db.init_db()
    client = get_client()
    history = []
    print("NestMart support (type 'quit' to exit, 'reset' to start over)\n")
    while True:
        text = input("You: ").strip()
        if text.lower() in ("quit", "exit"):
            break
        if text.lower() == "reset":
            db.init_db()
            history = []
            print("-- reset --\n")
            continue
        if not text:
            continue
        res = run_agent(text, history=history, client=client)
        history = res["history"]
        for c in res["tool_calls"]:
            print(f"   [tool] {c['name']}({c['args']}) -> {c['result']}")
        print(f"Bot: {res['reply']}\n")


if __name__ == "__main__":
    main()
