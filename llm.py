import json

from ollama import chat

MODEL = "qwen3:4b-q4_K_M"


def ask(prompt: str) -> str:
    """Send one question to the local model and return its answer as text."""
    response = chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        think=False,
        options={"temperature": 0},
    )
    return response.message.content


def ask_json(prompt: str, schema: dict, system: str | None = None) -> dict:
    """Ask the model for an answer that must fit `schema` (a JSON template)."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    response = chat(
        model=MODEL,
        messages=messages,
        think=False,
        format=schema,
        options={"temperature": 0},
    )
    return json.loads(response.message.content)


if __name__ == "__main__":
    print(ask("In one sentence, what is a Python virtual environment?"))