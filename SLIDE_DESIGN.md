# Church Song Slide Design Specification
> Reference: "Because He Lives" slides (example.pdf — April 2026)
> This file is used by the agent to reproduce consistent slide styling via Google Slides API.

---

## Slide Dimensions
- **Size**: 1920 × 1080 px (Widescreen 16:9)
- **Google Slides equivalent**: 10 inches × 5.625 inches
- **In EMU**: width = 9144000, height = 5143500

---

## Background

### Color
- **Solid fill**: `#7A0E0E` (deep maroon/dark red)
- No gradient needed — solid fill is the correct approximation for the API.

### Google Slides API snippet
```json
"pageBackgroundFill": {
  "solidFill": {
    "color": {
      "rgbColor": { "red": 0.478, "green": 0.055, "blue": 0.055 }
    }
  }
}
```

---

## Typography

| Property       | Value                                              |
|----------------|----------------------------------------------------|
| Font family    | `Arial Black`                                      |
| Font weight    | Bold (the font is inherently heavy)                |
| Font size      | **40pt** (see auto-scaling rules below)            |
| Color          | White `#FFFFFF`                                    |
| **Outline**    | **Black `#000000`, thick stroke — CRITICAL FEATURE** |
| Alignment      | Center (horizontal)                                |
| Vertical align | Middle                                             |
| Line spacing   | 1.5 (150%) — give lines room to breathe            |
| Letter spacing | Normal (0)                                         |

### CRITICAL: Text Outline Effect
The most important visual feature is the **thick black outline/stroke around each white letter**.
Without it the slides look flat and unprofessional.

Google Slides API does not support per-character stroke natively. Use this shadow workaround
to approximate it:

```json
"textStyle": {
  "foregroundColor": { "opaqueColor": { "rgbColor": { "red": 1.0, "green": 1.0, "blue": 1.0 } } },
  "fontFamily": "Arial Black",
  "fontSize": { "magnitude": 40, "unit": "PT" },
  "bold": true,
  "weightedFontFamily": { "fontFamily": "Arial Black", "weight": 900 },
  "shadow": {
    "type": "OUTER",
    "transform": {
      "scaleX": 1, "scaleY": 1,
      "translateX": 0, "translateY": 0,
      "unit": "EMU"
    },
    "color": { "rgbColor": { "red": 0.0, "green": 0.0, "blue": 0.0 } },
    "blurRadius": { "magnitude": 3, "unit": "PT" },
    "alpha": 1.0,
    "rotateWithShape": false,
    "propertyState": "RENDERED"
  }
}
```

The shadow at offset (0,0) with blur creates an outline-like halo around the letters,
which is the closest the Google Slides API can achieve to a true text stroke.

---

## Text Box Layout

| Property             | Value                                          |
|----------------------|------------------------------------------------|
| Position (X)         | 5% from left = 457200 EMU                     |
| Position (Y)         | 15% from top = 771525 EMU                     |
| Width                | 90% of slide width = 8229600 EMU              |
| Height               | 70% of slide height = 3600450 EMU             |
| Content alignment    | MIDDLE (vertical centering within box)         |
| Max lines per slide  | **4 lines** — never exceed this               |
| Padding (all sides)  | 36pt = 457200 EMU                             |

### Why these dimensions matter
- Text box does NOT fill the full slide — it occupies the central 70% of the height.
- This leaves ~15% breathing room top and bottom, matching the example.
- Content alignment = MIDDLE ensures lines are vertically centered in that region.

### Google Slides API position (EMU values)
```
Slide width  = 9144000 EMU (10 inches)
Slide height = 5143500 EMU (5.625 inches)

Text box:
  translateX: 457200   (5% left)
  translateY: 771525   (15% top)
  width:      8229600  (90% of slide width)
  height:     3600450  (70% of slide height)
```

---

## Font Size Auto-Scaling

The agent MUST choose the font size so that **no lyric line word-wraps**.
Every source line must appear as exactly one visual line on screen.

| Lines on slide | Max chars in any line | Font size |
|----------------|-----------------------|-----------|
| 4 lines        | ≤ 30 chars            | 48pt      |
| 4 lines        | ≤ 40 chars            | 40pt      |
| 4 lines        | > 40 chars            | 34pt      |
| 3 lines        | ≤ 40 chars            | 48pt      |
| 3 lines        | > 40 chars            | 40pt      |
| 2 lines        | any                   | 54pt      |

- **Never go below 30pt** — split the slide instead.
- When in doubt, use a smaller font size. Overflow is worse than slightly smaller text.
- The text box is 90% of slide width; assume roughly 22–24 chars per line at 40pt.

---

## Slide-Splitting Rules (Lyrics Layout Logic)

Split lyrics into slides of **max 4 lines each**.
The agent decides the split — it must be musically intelligent, not a mechanical every-4-lines chop.

### Rules:
1. **Never split mid-phrase** — keep musically coherent lines together.
2. **Never let a line word-wrap** — if a line is too long, reduce font size or split the slide.
3. **Verse sections**: Split at natural phrase breaks (every 4 lines typically).
4. **Chorus sections**: Always start a fresh slide (do not run on from a verse).
5. **Repeated sections**: Each repetition gets its own slides (do not deduplicate).
6. **Song order**: Follow sung order — V1 → Chorus → V2 → Chorus → V3 → Chorus (or as given).

### Example (Because He Lives):
```
Slide 1: God sent His Son, / They called Him, Jesus / He came to love, / Heal and forgive;
Slide 2: He lived and died / To buy my pardon, / An empty grave is there / To prove my Savior lives!
Slide 3: Because He lives, / I can face tomorrow! / Because He lives, / All fear is gone
Slide 4: Because I know / He holds the future, / And life is worth the living, / Just because He lives!
... (repeat chorus slides for each verse repetition)
```

---

## Color Reference

| Element          | Hex       | RGB (0–1 scale)              |
|------------------|-----------|-------------------------------|
| Background       | `#7A0E0E` | r:0.478, g:0.055, b:0.055    |
| Text fill        | `#FFFFFF` | r:1.0, g:1.0, b:1.0          |
| Text shadow/halo | `#000000` | r:0.0, g:0.0, b:0.0          |

---

## What NOT to Include
- No title text box (just lyrics — no "Verse 1", "Chorus", or song title on slides)
- No header or footer text
- No logos or images
- No slide numbers
- No slide transitions

---

## Google Slides API Notes

- Use `presentations.create` to initialize, then `presentations.batchUpdate` to add slides.
- Each slide = `createSlide` + `updatePageProperties` (background) + `createShape` (text box) + `insertText` + `updateTextStyle` + `updateParagraphStyle` + `updateShapeProperties` (contentAlignment=MIDDLE).
- Apply the shadow via `updateTextStyle` after inserting text.
- Export to PDF using Drive API `files.export` with `mimeType=application/pdf`.

---

*Updated April 2026 — corrected font size, text box dimensions, and text outline technique based on example.pdf comparison.*
