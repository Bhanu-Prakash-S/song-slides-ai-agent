"""
Song Slides AI Agent
====================
Reads a song name + lyrics, uses Claude to create Google Slides,
exports the result as a PDF saved to output/.

Usage:
    python agent.py

Prerequisites:
    1. Copy .env.example to .env and add your ANTHROPIC_API_KEY
    2. Place credentials.json (Google OAuth client) in this directory
    3. Run setup_design.py once with an example PDF to create design.json
    4. Run: pip install -r requirements.txt
"""

import json
import os
import sys
import textwrap

import anthropic
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from tools.lyrics_splitter import split_lyrics
from tools.slides_creator import create_presentation
from tools.pdf_exporter import export_pdf

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/presentations",
    "https://www.googleapis.com/auth/drive.file",
]

TOOL_DEFINITIONS = [
    {
        "name": "split_lyrics",
        "description": (
            "Split raw song lyrics into a list of slide-sized text chunks. "
            "Claude intelligently groups lines into natural phrase units suitable "
            "for church projection slides."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "song_name": {"type": "string", "description": "Name of the song"},
                "lyrics": {"type": "string", "description": "Full raw lyrics text"},
            },
            "required": ["song_name", "lyrics"],
        },
    },
    {
        "name": "create_presentation",
        "description": (
            "Create a Google Slides presentation using the provided slide texts and "
            "the saved design spec. Returns the Google Slides presentation ID."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "song_name": {"type": "string", "description": "Title for the presentation"},
                "slides": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of slide text strings (one per slide)",
                },
            },
            "required": ["song_name", "slides"],
        },
    },
    {
        "name": "export_pdf",
        "description": (
            "Export a Google Slides presentation as a PDF and save it locally "
            "in the output/ folder. Returns the absolute file path of the saved PDF."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "presentation_id": {
                    "type": "string",
                    "description": "Google Slides presentation ID",
                },
                "song_name": {
                    "type": "string",
                    "description": "Used to name the output PDF file",
                },
            },
            "required": ["presentation_id", "song_name"],
        },
    },
]


def get_google_credentials() -> Credentials:
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists("credentials.json"):
                print(
                    "\nERROR: credentials.json not found.\n"
                    "Download your Google OAuth 2.0 client credentials from the "
                    "Google Cloud Console and save them as credentials.json in this directory.\n"
                    "Enable: Google Slides API and Google Drive API.\n"
                )
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())
    return creds


def load_design() -> dict:
    if not os.path.exists("design.json"):
        print(
            "\nWARNING: design.json not found. Using default dark theme.\n"
            "Run 'python setup_design.py your_example.pdf' to extract your design.\n"
        )
        return {
            "background_color": "#000000",
            "text_color": "#FFFFFF",
            "font_family": "Arial",
            "font_size_pt": 40,
            "bold": True,
            "text_alignment": "CENTER",
            "aspect_ratio": "16:9",
            "padding_pt": 36,
        }
    with open("design.json") as f:
        return json.load(f)


def dispatch_tool(name: str, inputs: dict, anthropic_client, google_creds, design) -> str:
    """Execute the requested tool and return a string result."""
    if name == "split_lyrics":
        slides = split_lyrics(inputs["song_name"], inputs["lyrics"], anthropic_client)
        return json.dumps(slides)

    elif name == "create_presentation":
        presentation_id = create_presentation(
            inputs["song_name"], inputs["slides"], design, google_creds
        )
        return presentation_id

    elif name == "export_pdf":
        pdf_path = export_pdf(inputs["presentation_id"], inputs["song_name"], google_creds)
        return pdf_path

    else:
        return f"Unknown tool: {name}"


def get_multiline_input(prompt: str) -> str:
    """Prompt the user to paste multi-line text, ending with a blank line."""
    print(prompt)
    print("(Paste lyrics below, then press Enter twice when done)")
    lines = []
    while True:
        line = input()
        if line == "" and lines and lines[-1] == "":
            break
        lines.append(line)
    # Remove the trailing blank line
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def run_agent(song_name: str, lyrics: str, anthropic_client, google_creds, design):
    system_prompt = textwrap.dedent(f"""
        You are a church song slides assistant. Your job is to create a polished Google Slides
        presentation from song lyrics and export it as a PDF.

        Always follow this exact sequence using the tools provided:
        1. Call split_lyrics to break the lyrics into slide-sized chunks
        2. Call create_presentation with the resulting slide texts
        3. Call export_pdf with the presentation ID

        Do not skip steps. Do not ask the user questions. Just execute the workflow.
    """).strip()

    user_message = (
        f'Create song slides for "{song_name}".\n\nLyrics:\n{lyrics}'
    )

    messages = [{"role": "user", "content": user_message}]

    print(f"\nAgent starting for: {song_name}")
    print("-" * 50)

    while True:
        response = anthropic_client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=system_prompt,
            tools=TOOL_DEFINITIONS,
            messages=messages,
        )

        # Append assistant turn
        messages.append({"role": "assistant", "content": response.content})

        # Print any text Claude outputs
        for block in response.content:
            if block.type == "text" and block.text.strip():
                print(f"Agent: {block.text.strip()}")

        if response.stop_reason == "end_turn":
            print("\nAgent finished.")
            break

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(f"\n→ Calling tool: {block.name}")
                    print(f"  Input: {json.dumps(block.input, ensure_ascii=False)[:200]}")

                    result = dispatch_tool(
                        block.name, block.input, anthropic_client, google_creds, design
                    )

                    # Truncate long results in the console log
                    display_result = result if len(result) < 300 else result[:300] + "..."
                    print(f"  Result: {display_result}")

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })

            messages.append({"role": "user", "content": tool_results})


def main():
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key.")
        sys.exit(1)

    anthropic_client = anthropic.Anthropic()
    design = load_design()
    google_creds = get_google_credentials()

    print("=== Song Slides AI Agent ===\n")
    song_name = input("Song name: ").strip()
    if not song_name:
        print("Song name cannot be empty.")
        sys.exit(1)

    lyrics = get_multiline_input(f'\nPaste lyrics for "{song_name}":')
    if not lyrics.strip():
        print("Lyrics cannot be empty.")
        sys.exit(1)

    run_agent(song_name, lyrics, anthropic_client, google_creds, design)


if __name__ == "__main__":
    main()
