# VoiceRiders project manual (English + Hindi)

Generated from `NLP_Project_User_Manual_Template.pdf` (the 8-page course
template), combined into one print-ready document:

- **English manual** — title page, about/contents, getting started, illustrated
  walkthrough, features + worked example, NLP implementation, workflow diagram,
  troubleshooting.
- **Hindi manual** — the same seven sections and figures in Hindi, with a Hindi
  title page.

Files:

- `VoiceRiders-Project-Manual-EN-HI.docx` — editable master.
- `VoiceRiders-Project-Manual-EN-HI.pdf` — print copy (A4, headers/page numbers
  updated in Word).

## Fill before printing

Search for square brackets and replace:

- `[Name 1]` … `[Name 4]`, `[Roll number]`
- `[Team number]`
- `[Course code]`, `Section [X]`
- `[Faculty name]`
- `[Team contact email]`

The team table already lists suggested contributions; adjust them to match who
did what. Everything else is written for this project.

## Regenerate

```powershell
python tools/make_manual_assets.py     # figures (Pillow, English labels)
python tools/make_project_manual.py    # DOCX + PDF (needs Microsoft Word + Nirmala UI for Hindi)
```

The PDF step uses Word COM to update the table of contents, page numbers and
export; open the DOCX in Word and update fields if you edit it later.
