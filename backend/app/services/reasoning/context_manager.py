from app.models.message import Message

def build_context(messages: list[Message], window: int = 8) -> str:
    recent = messages[-window:]
    lines = []
    for m in recent:
        role = "User" if m.role == "user" else "GRACE"
        lines.append(f"{role}: {m.content}")
    return "\n".join(lines)