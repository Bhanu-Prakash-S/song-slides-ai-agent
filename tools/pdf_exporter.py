import os
import re
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials


def export_pdf(presentation_id: str, song_name: str, creds: Credentials) -> str:
    """Export a Google Slides presentation as a local PDF and return the file path."""
    drive_service = build("drive", "v3", credentials=creds)

    response = drive_service.files().export(
        fileId=presentation_id,
        mimeType="application/pdf",
    ).execute()

    os.makedirs("output", exist_ok=True)
    safe_name = re.sub(r'[\\/*?:"<>|]', "_", song_name)
    pdf_path = os.path.join("output", f"{safe_name}.pdf")

    with open(pdf_path, "wb") as f:
        f.write(response)

    return os.path.abspath(pdf_path)
