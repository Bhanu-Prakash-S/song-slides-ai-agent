# Song Slides AI Agent

An AI agent that converts song lyrics into styled Google Slides presentations and exports them as PDFs — automatically.

Built with the Anthropic API (Claude) for intelligent orchestration and the Google Slides + Drive APIs for presentation generation.

---

## What It Does

1. You provide a song name and paste the lyrics
2. Claude splits the lyrics into slide-sized chunks (2–4 lines each)
3. The agent creates a Google Slides presentation with styled text and background
4. Exports it as a PDF to the `output/` folder

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set your Anthropic API key

Copy `.env.example` to `.env` and add your key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Get a key at [console.anthropic.com](https://console.anthropic.com).

### 3. Add Google OAuth credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Enable **Google Slides API** and **Google Drive API**
3. Create an OAuth 2.0 credential → Desktop application → Download JSON
4. Save the file as `credentials.json` in the project root

On first run, a browser window will open for you to sign in. After that, `token.json` is saved and reused automatically.

---

## Usage

```bash
python agent.py
```

Enter the song name and paste the lyrics when prompted. The PDF will be saved to `output/{song_name}.pdf`.

---

## Design

Slide design (colors, font, layout) is stored in `design.json`. The current theme is a deep maroon background with white Arial Black text and a black outline effect.

To extract a new design from a reference PDF:

```bash
python setup_design.py path/to/example.pdf
```

---

## Project Structure

```
agent.py              # Main orchestration loop (Claude tool-use)
setup_design.py       # One-time design extraction from a reference PDF
design.json           # Slide design config (colors, font, layout)
dark.png              # Background image
example.pdf           # Reference slides used for design extraction
tools/
  lyrics_splitter.py  # Claude-powered lyric chunking
  slides_creator.py   # Google Slides API — builds the presentation
  pdf_exporter.py     # Google Drive API — exports to PDF
```

---

## Requirements

- Python 3.8+
- Anthropic API key
- Google Cloud project with Slides and Drive APIs enabled
