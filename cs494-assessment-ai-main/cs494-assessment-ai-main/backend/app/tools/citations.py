def format_ama_citations(chunks: list[dict], start_index: int = 1) -> list[str]:
    out: list[str] = []
    for i, c in enumerate(chunks):
        src = c.get("source") or "Unknown Source"
        yr = c.get("year")
        spec = c.get("specialty") or ""
        suffix = f" ({yr})" if yr else ""
        spec_part = f"; {spec}" if spec else ""
        # numbered citation line for this chunk
        out.append(f"{start_index + i}. {src}{suffix}{spec_part}.")
    return out
