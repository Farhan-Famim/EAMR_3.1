from ollama import chat

MODEL = "qwen3:4b-q4_K_M"
messages = []

print(f"Connected to {MODEL}. Type 'exit' to quit.\n")

while True:
    question = input("You: ").strip()
    if not question:
        continue
    if question.lower() in {"exit", "quit"}:
        break

    messages.append({"role": "user", "content": question})

    # stream=True prints words as they generate; think=False skips reasoning traces
    stream = chat(
        model=MODEL,
        messages=messages,
        stream=True,
        think=False,
    )

    print("Qwen3: ", end="", flush=True)
    answer = ""
    for chunk in stream:
        text = chunk.message.content or ""
        print(text, end="", flush=True)
        answer += text
    print("\n")

    # Keep conversation history for follow-up questions
    messages.append({"role": "assistant", "content": answer})