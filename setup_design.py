"""
One-time script: reads an example church song PDF → asks Claude to extract
the design → saves the result to design.json.

Usage:
    python setup_design.py path/to/example_slides.pdf
"""

import base64
import json
import sys
import anthropic
from dotenv import load_dotenv

load_dotenv()


def extract_design_from_pdf(pdf_path: str) -> dict:
    client = anthropic.Anthropic()

    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()

    pdf_b64 = base64.standard_b64encode(pdf_bytes).decode("utf-8")

    prompt = """You are analyzing a church song slide PDF to extract its visual design parameters.

Look carefully at the slides and return a JSON object with these exact keys:
- "background_color": hex color string (e.g. "#000000")
- "text_color": hex color string (e.g. "#FFFFFF")
- "font_family": font name as a string (e.g. "Arial", "Times New Roman"). If unsure, guess the closest common font.
- "font_size_pt": integer point size of the main lyric text (e.g. 40)
- "bold": true or false
- "text_alignment": one of "LEFT", "CENTER", or "RIGHT"
- "aspect_ratio": "16:9" or "4:3"
- "padding_pt": estimated padding in points from the slide edge to the text box (e.g. 36)

Return ONLY the raw JSON object, no explanation, no markdown fences."""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=512,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {
                            "type": "base64",
                            "media_type": "application/pdf",
                            "data": pdf_b64,
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    )

    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    design = json.loads(raw)
    return design


def main():
    if len(sys.argv) < 2:
        print("Usage: python setup_design.py path/to/example_slides.pdf")
        sys.exit(1)

    pdf_path = sys.argv[1]
    print(f"Reading PDF: {pdf_path}")

    design = extract_design_from_pdf(pdf_path)

    with open("design.json", "w") as f:
        json.dump(design, f, indent=2)

    print("\nExtracted design saved to design.json:")
    print(json.dumps(design, indent=2))
    print("\nReview and edit design.json if anything looks off, then run agent.py.")


if __name__ == "__main__":
    main()
