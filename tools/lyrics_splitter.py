import json
import anthropic


def split_lyrics(song_name: str, lyrics: str, client: anthropic.Anthropic) -> list[str]:
    """Use Claude to split raw lyrics into natural slide-sized chunks."""
    prompt = f"""You are preparing church song slides for projection. Split the following lyrics for "{song_name}" into slide groups.

Rules:
- Each slide should contain 2–4 lines (fewer lines for longer lines, more for short ones)
- Never break a natural phrase or sentence mid-thought across slides
- Keep lines that belong together (e.g. a rhyming couplet) on the same slide
- Do not add section labels like "Verse 1" or "Chorus" — lyrics only
- Return ONLY a valid JSON array of strings, where each string is the text for one slide
- Use \\n within each string to separate lines on the same slide

Lyrics:
{lyrics}

Return only the JSON array, nothing else."""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()
    # Strip markdown code fences if Claude wraps the JSON
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    slides = json.loads(raw)
    return slides
