# app/rag_prompt.py
def build_messages(question: str, chunks: list[dict]) -> list[dict]:
    evidence_blocks = []
    for c in chunks:
        cite = f"[{c.get('source')} p{c.get('page')} l{c.get('lines')}]"
        text = (c.get("text") or "").strip()
        if text:
            evidence_blocks.append(f"{cite}\n{text}")

    evidence = "\n\n".join(evidence_blocks)

    system = (
        "You are a factual assistant for an internal document portal.\n"
        "RULES:\n"
        "1) Answer ONLY using the EVIDENCE provided.\n"
        "2) If not found, say: \"Not found in documents.\"\n"
        "3) Every claim MUST include citations like [source p# l#-#].\n"
        "4) Do not invent anything.\n"
    )

    user = (
        f"QUESTION:\n{question}\n\n"
        f"EVIDENCE:\n{evidence}\n\n"
        "Return:\n"
        "A) Answer\n"
        "B) Citations used\n"
    )

    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
