import os
import uuid
import mimetypes
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials


def _hex_to_rgb(hex_color: str) -> dict:
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    return {"red": r / 255, "green": g / 255, "blue": b / 255}


def _upload_image(drive_service, image_path: str) -> str:
    """Upload a local image to Google Drive and return a public content URL."""
    mime = mimetypes.guess_type(image_path)[0] or "image/png"
    media = MediaFileUpload(image_path, mimetype=mime)
    file = drive_service.files().create(  # type: ignore[attr-defined]
        body={"name": os.path.basename(image_path)},
        media_body=media,
        fields="id",
    ).execute()
    file_id = file["id"]
    drive_service.permissions().create(  # type: ignore[attr-defined]
        fileId=file_id,
        body={"type": "anyone", "role": "reader"},
    ).execute()
    return f"https://drive.google.com/uc?id={file_id}"


def _text_box_requests(
    slide_id: str, obj_id: str,
    x: int, y: int, width: int, height: int,
    text: str, color_rgb: dict,
    font_family: str, font_size_pt: float, bold: bool, alignment: str,
) -> list:
    """Return the 5 API requests needed to create a styled text box."""
    return [
        {
            "createShape": {
                "objectId": obj_id,
                "shapeType": "TEXT_BOX",
                "elementProperties": {
                    "pageObjectId": slide_id,
                    "size": {
                        "width": {"magnitude": width, "unit": "EMU"},
                        "height": {"magnitude": height, "unit": "EMU"},
                    },
                    "transform": {
                        "scaleX": 1, "scaleY": 1,
                        "translateX": x, "translateY": y,
                        "unit": "EMU",
                    },
                },
            }
        },
        {
            "insertText": {"objectId": obj_id, "text": text, "insertionIndex": 0}
        },
        {
            "updateTextStyle": {
                "objectId": obj_id,
                "style": {
                    "foregroundColor": {"opaqueColor": {"rgbColor": color_rgb}},
                    "fontFamily": font_family,
                    "fontSize": {"magnitude": font_size_pt, "unit": "PT"},
                    "bold": bold,
                },
                "fields": "foregroundColor,fontFamily,fontSize,bold",
            }
        },
        {
            "updateParagraphStyle": {
                "objectId": obj_id,
                "style": {"alignment": alignment, "lineSpacing": 150},
                "fields": "alignment,lineSpacing",
            }
        },
        {
            "updateShapeProperties": {
                "objectId": obj_id,
                "shapeProperties": {"contentAlignment": "MIDDLE"},
                "fields": "contentAlignment",
            }
        },
    ]


def create_presentation(
    song_name: str,
    slides: list[str],
    design: dict,
    creds: Credentials,
) -> str:
    """Create a Google Slides presentation and return the presentation ID."""
    slides_service = build("slides", "v1", credentials=creds)  # type: ignore[attr-defined]
    drive_service = build("drive", "v3", credentials=creds)  # type: ignore[attr-defined]

    presentation = slides_service.presentations().create(
        body={"title": song_name}
    ).execute()
    presentation_id = presentation["presentationId"]
    default_slide_id = presentation["slides"][0]["objectId"]

    aspect = design.get("aspect_ratio", "16:9")
    width_emu, height_emu = (9144000, 6858000) if aspect == "4:3" else (9144000, 5143500)

    # Upload background image once for all slides
    bg_image_url = None
    bg_image_path = design.get("background_image", "")
    if bg_image_path and os.path.exists(bg_image_path):
        print(f"  Uploading background image: {bg_image_path}")
        bg_image_url = _upload_image(drive_service, bg_image_path)

    bg_color = _hex_to_rgb(design.get("background_color", "#000000"))
    text_color = _hex_to_rgb(design.get("text_color", "#FFFFFF"))
    black = {"red": 0.0, "green": 0.0, "blue": 0.0}
    font_family = design.get("font_family", "Arial Black")
    font_size_pt = design.get("font_size_pt", 40)
    bold = design.get("bold", True)
    alignment = design.get("text_alignment", "CENTER").upper()
    padding_emu = int(design.get("padding_pt", 36) * 12700)

    # Text box geometry: 90% wide, 70% tall, centred vertically (15% top margin)
    tb_width = width_emu - 2 * padding_emu
    tb_height = int(height_emu * 0.70)
    tb_x = padding_emu
    tb_y = int(height_emu * 0.15)

    # Outline offset: 2pt in EMU (four cardinal directions)
    OUTLINE_OFFSET = 25400

    requests = []

    for slide_text in slides:
        slide_id = f"slide_{uuid.uuid4().hex}"

        requests.append({
            "createSlide": {
                "objectId": slide_id,
                "slideLayoutReference": {"predefinedLayout": "BLANK"},
            }
        })

        # Background: image if available, solid color otherwise
        if bg_image_url:
            page_bg = {"stretchedPictureFill": {"contentUrl": bg_image_url}}
        else:
            page_bg = {"solidFill": {"color": {"rgbColor": bg_color}}}

        requests.append({
            "updatePageProperties": {
                "objectId": slide_id,
                "pageProperties": {"pageBackgroundFill": page_bg},
                "fields": "pageBackgroundFill",
            }
        })

        # Black outline: 4 offset copies rendered behind the white text
        for dx, dy in [(OUTLINE_OFFSET, 0), (-OUTLINE_OFFSET, 0), (0, OUTLINE_OFFSET), (0, -OUTLINE_OFFSET)]:
            requests.extend(_text_box_requests(
                slide_id, f"outline_{uuid.uuid4().hex}",
                tb_x + dx, tb_y + dy, tb_width, tb_height,
                slide_text, black,
                font_family, font_size_pt, bold, alignment,
            ))

        # White text on top
        requests.extend(_text_box_requests(
            slide_id, f"tb_{uuid.uuid4().hex}",
            tb_x, tb_y, tb_width, tb_height,
            slide_text, text_color,
            font_family, font_size_pt, bold, alignment,
        ))

    requests.append({"deleteObject": {"objectId": default_slide_id}})

    slides_service.presentations().batchUpdate(
        presentationId=presentation_id,
        body={"requests": requests},
    ).execute()

    return presentation_id
