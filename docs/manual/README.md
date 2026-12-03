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

The team table uses one merged **Joint contribution** cell in both languages
("All four members worked together on every part — …"), not individual rows.

## Fill before printing

Search for square brackets and replace:

- `[Name 1]` … `[Name 4]`, `[Roll number]`
- `[Team number]` (the generator uses `Team 2`; change if yours differs)
- `[Course code]`, `Section [X]`
- `[Faculty name]`
- `[Team contact email]`

> **Filled copy:** this folder holds the blank template. The submitted copy with
> the team's names, course and faculty is kept as
> `VoiceRiders-Project-Manual-EN-HI.docx` in the project root. Regenerating from
> the script resets the bracketed fields, so edit the DOCX directly after
> filling it.

## Regenerate

```powershell
python tools/make_manual_assets.py     # figures (Pillow, English labels)
python tools/make_project_manual.py    # DOCX + PDF (needs Microsoft Word + Nirmala UI for Hindi)
```

The PDF step uses Word COM to update the table of contents, page numbers and
export; open the DOCX in Word and update fields if you edit it later.
