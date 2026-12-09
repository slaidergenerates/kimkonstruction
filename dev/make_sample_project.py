#!/usr/bin/env python3
"""Build the synthetic sample project in examples/sample-project/: a small drawing set, one spec section and one
submittal, with known problems planted for the skills to find.

    tools/construction-python dev/make_sample_project.py [output folder]

Everything here is invented (project, firms, products). The planted problems, so a run can be checked:

Drawings vs spec
  1. Door schedule A-601 gives door 104 hardware set HW-3; Section 08 71 00 defines only HW-1 and HW-2.
  2. Door 103 is scheduled 60 MIN and uses HW-2, which has no closer; 08 71 00 2.01.D requires closers on all
     fire-rated doors (a conflict inside the spec, made live by the schedule).
  3. Section 08 71 00 1.02 names Section 08 11 13 (Hollow Metal Doors and Frames), which is not in the manual.
  4. Floor plan A-101 dimensions corridor 102 at 5'-0" clear; the enlarged note on A-101 says 6'-0" clear corridor.
Submittal vs spec and drawings
  5. Closer cut sheet marks Grade 2; spec 2.04.A requires ANSI/BHMA A156.4 Grade 1 (undeclared deviation).
  6. Finish listed as 630 (satin stainless); spec 2.06.A requires 626 (satin chrome) (undeclared deviation).
  7. The submitted hardware schedule invents set HW-3 for door 104 without saying where it came from.
  8. No warranty submitted; spec 1.04.E requires the closer warranty.
  9. Door 105 (scheduled, 60 MIN, HW-1) is missing from the submitted hardware schedule.
"""
import sys
from pathlib import Path

import fitz  # PyMuPDF

W, H = 36 * 72, 24 * 72  # ARCH D landscape
LETTER = (612, 792)
PROJECT = "SAMPLE CLINIC RENOVATION"
NUMBER = "2026-014"
ARCHITECT = "EXAMPLE ARCHITECTS (FICTITIOUS)"


def text(page, x, y, s, size=10, bold=False):
    page.insert_text((x, y), s, fontsize=size, fontname="hebo" if bold else "helv")


def title_block(page, sheet, title, rev="1", date="2026-11-20", scale='1/4" = 1\'-0"'):
    x0, y0 = W - 9 * 72, H - 4.2 * 72
    page.draw_rect(fitz.Rect(x0, y0, W - 36, H - 36), width=2)
    rows = [(PROJECT, 14, True), (f"PROJECT NO. {NUMBER}", 10, False), (ARCHITECT, 10, False),
            (f"SHEET TITLE: {title}", 12, True), (f"SCALE: {scale}", 10, False),
            (f"REV: {rev}   DATE: {date}", 10, False), ("ISSUED FOR CONSTRUCTION", 10, True)]
    y = y0 + 28
    for s, size, bold in rows:
        text(page, x0 + 14, y, s, size, bold)
        y += size + 12
    text(page, W - 3.2 * 72, H - 60, sheet, 30, True)
    # Revision block above the title block
    rb = fitz.Rect(x0, y0 - 1.3 * 72, W - 36, y0 - 6)
    page.draw_rect(rb, width=1)
    text(page, x0 + 10, rb.y0 + 16, "REVISIONS", 10, True)
    text(page, x0 + 10, rb.y0 + 34, "0   2026-10-02   ISSUED FOR PERMIT", 9)
    text(page, x0 + 10, rb.y0 + 50, f"1   {date}   ISSUED FOR CONSTRUCTION", 9)
    page.draw_rect(fitz.Rect(36, 36, W - 36, H - 36), width=3)


def cover(doc):
    p = doc.new_page(width=W, height=H)
    title_block(p, "G-001", "COVER SHEET AND DRAWING INDEX", scale="NONE")
    text(p, 100, 160, PROJECT, 40, True)
    text(p, 100, 210, f"PROJECT NO. {NUMBER}   |   ANYTOWN, USA", 18)
    text(p, 100, 300, "DRAWING INDEX", 16, True)
    for i, s in enumerate(["G-001  COVER SHEET AND DRAWING INDEX", "A-101  FIRST FLOOR PLAN",
                           "A-601  DOOR SCHEDULE"]):
        text(p, 100, 330 + 22 * i, s, 12)
    text(p, 100, 450, "GENERAL NOTES", 16, True)
    notes = ["1. FIGURED DIMENSIONS GOVERN. DO NOT SCALE DRAWINGS.",
             "2. DIMENSIONS ARE TO FACE OF FINISH UNLESS NOTED OTHERWISE.",
             "3. ALL DOORS IN RATED WALLS SHALL BE LABELED ASSEMBLIES. SEE SPECIFICATIONS DIVISION 08.",
             "4. CONTRACTOR SHALL VERIFY ALL EXISTING CONDITIONS PRIOR TO FABRICATION."]
    for i, s in enumerate(notes):
        text(p, 100, 480 + 20 * i, s, 11)


def floor_plan(doc):
    p = doc.new_page(width=W, height=H)
    title_block(p, "A-101", "FIRST FLOOR PLAN")
    ft = 0.25 * 72  # 1/4" = 1'-0": one foot is 18 points
    ox, oy = 300, 300
    # Grids A-C (vertical), 1-3 (horizontal)
    for i, g in enumerate("ABC"):
        x = ox + i * 30 * ft
        p.draw_line((x, oy - 80), (x, oy + 42 * ft), width=0.5, dashes="[8 4] 0")
        p.draw_circle((x, oy - 100), 16, width=1)
        text(p, x - 5, oy - 95, g, 14, True)
    for j, g in enumerate("123"):
        y = oy + j * 20 * ft
        p.draw_line((ox - 80, y), (ox + 62 * ft, y), width=0.5, dashes="[8 4] 0")
        p.draw_circle((ox - 100, y), 16, width=1)
        text(p, ox - 105, y + 5, g, 14, True)
    # Rooms: 101 Waiting, 102 Corridor (5' wide), 103 Exam, 104 Exam, 105 Mechanical
    rooms = [("101", "WAITING", ox, oy, 30, 20), ("103", "EXAM", ox + 30 * ft, oy, 15, 20),
             ("104", "EXAM", ox + 45 * ft, oy, 15, 20), ("105", "MECH", ox, oy + 25 * ft, 20, 15)]
    for num, name, x, y, w, h in rooms:
        p.draw_rect(fitz.Rect(x, y, x + w * ft, y + h * ft), width=4)
        text(p, x + w * ft / 2 - 30, y + h * ft / 2, name, 12, True)
        p.draw_rect(fitz.Rect(x + w * ft / 2 - 20, y + h * ft / 2 + 8, x + w * ft / 2 + 20, y + h * ft / 2 + 28), width=1)
        text(p, x + w * ft / 2 - 12, y + h * ft / 2 + 23, num, 11)
    # Corridor 102 between the rooms row and room 105: 5'-0" clear
    cy0, cy1 = oy + 20 * ft, oy + 25 * ft
    text(p, ox + 32 * ft, cy0 + 2.8 * ft, "CORRIDOR", 12, True)
    p.draw_rect(fitz.Rect(ox + 32 * ft + 70, cy0 + 2.8 * ft - 13, ox + 32 * ft + 110, cy0 + 2.8 * ft + 9), width=1)
    text(p, ox + 32 * ft + 78, cy0 + 2.8 * ft + 4, "102", 11)
    # Dimension string for the corridor
    dx = ox + 58 * ft
    p.draw_line((dx, cy0), (dx, cy1), width=0.8)
    p.draw_line((dx - 6, cy0), (dx + 6, cy0), width=0.8)
    p.draw_line((dx - 6, cy1), (dx + 6, cy1), width=0.8)
    text(p, dx + 10, (cy0 + cy1) / 2 + 4, "5'-0\" CLR", 10)
    # Doors with tags
    doors = [("101", ox + 20 * ft, oy + 20 * ft), ("103", ox + 36 * ft, oy + 20 * ft),
             ("104", ox + 52 * ft, oy + 20 * ft), ("105", ox + 12 * ft, oy + 25 * ft)]
    for tag, x, y in doors:
        p.draw_line((x, y), (x + 3 * ft, y), width=1)
        p.draw_curve((x + 3 * ft, y), (x + 3 * ft, y + 3 * ft), (x, y + 3 * ft), width=0.5)
        p.draw_oval(fitz.Rect(x + 3.5 * ft, y + 6, x + 3.5 * ft + 34, y + 24), width=1)
        text(p, x + 3.5 * ft + 7, y + 19, tag, 9)
    # Plan notes
    nx, ny = W - 9 * 72, 200
    text(p, nx, ny, "PLAN NOTES", 12, True)
    for i, s in enumerate(["1. PROVIDE 6'-0\" CLEAR CORRIDOR WIDTH AT CORRIDOR 102.",
                           "2. WALLS AT ROOM 105 ARE 1-HOUR FIRE BARRIERS. DOOR 105 SEE A-601.",
                           "3. WALL BETWEEN 103 AND CORRIDOR IS A 1-HOUR FIRE PARTITION."]):
        text(p, nx, ny + 22 + 18 * i, s, 10)
    text(p, ox, H - 120, "1  FIRST FLOOR PLAN", 14, True)
    text(p, ox, H - 100, "SCALE: 1/4\" = 1'-0\"", 10)


def door_schedule(doc):
    p = doc.new_page(width=W, height=H)
    title_block(p, "A-601", "DOOR SCHEDULE", scale="NONE")
    cols = ["DOOR", "ROOM", "WIDTH", "HEIGHT", "DOOR TYPE", "FRAME", "FIRE RATING", "HDW SET", "REMARKS"]
    widths = [70, 120, 80, 80, 100, 90, 110, 90, 260]
    rows = [["101", "WAITING", "3'-0\"", "7'-0\"", "A", "HM", "--", "HW-1", ""],
            ["103", "EXAM", "3'-0\"", "7'-0\"", "A", "HM", "60 MIN", "HW-2", "PRIVACY LOCK"],
            ["104", "EXAM", "3'-0\"", "7'-0\"", "A", "HM", "--", "HW-3", "PRIVACY LOCK"],
            ["105", "MECH", "3'-6\"", "7'-0\"", "B", "HM", "60 MIN", "HW-1", "LOUVER"]]
    x0, y0 = 120, 200
    text(p, x0, y0 - 30, "DOOR SCHEDULE", 16, True)
    y = y0
    for r, row in enumerate([cols] + rows):
        x = x0
        for c, cell in enumerate(row):
            p.draw_rect(fitz.Rect(x, y, x + widths[c], y + 26), width=1)
            text(p, x + 6, y + 17, cell, 10, bold=(r == 0))
            x += widths[c]
        y += 26


def spec(path):
    doc = fitz.open()
    lines = [
        ("SECTION 08 71 00 - DOOR HARDWARE", True),
        (f"{PROJECT} - PROJECT NO. {NUMBER} - ISSUED FOR CONSTRUCTION 2026-11-20", False),
        ("PART 1 - GENERAL", True),
        ("1.01 SUMMARY", True),
        ("A. Section includes hardware for swinging doors.", False),
        ("1.02 RELATED REQUIREMENTS", True),
        ("A. Section 08 11 13 - Hollow Metal Doors and Frames.", False),
        ("B. Section 01 33 00 - Submittal Procedures.", False),
        ("1.04 SUBMITTALS", True),
        ("A. Product Data: For each type of hardware, with grade and finish marked.", False),
        ("B. Hardware Schedule: Organized by hardware set, listing every door by number.", False),
        ("C. Keying Schedule: After keying meeting with Owner.", False),
        ("D. Templates: For hardware applied to factory-prepared doors and frames.", False),
        ("E. Warranty: Manufacturer's 10-year warranty for door closers.", False),
        ("1.05 QUALITY ASSURANCE", True),
        ("A. Installer and supplier: Architectural Hardware Consultant (AHC) on staff.", False),
        ("B. Fire-rated openings: Hardware listed for use on rated assemblies, NFPA 80.", False),
        ("PART 2 - PRODUCTS", True),
        ("2.01 GENERAL", True),
        ("A. Provide hardware sets as scheduled in Article 3.05.", False),
        ("D. Provide closers on all fire-rated doors.", False),
        ("2.02 HINGES", True),
        ("A. Five-knuckle full mortise ball bearing, 4-1/2 x 4-1/2 inch, ANSI/BHMA A156.1.", False),
        ("2.03 LOCKSETS", True),
        ("A. Mortise locksets, ANSI/BHMA A156.13 Grade 1, lever trim.", False),
        ("2.04 CLOSERS", True),
        ("A. Surface closers, ANSI/BHMA A156.4 Grade 1, full rack and pinion.", False),
        ("2.06 FINISHES", True),
        ("A. Finish: BHMA 626 (satin chrome) unless otherwise scheduled.", False),
        ("PART 3 - EXECUTION", True),
        ("3.02 INSTALLATION", True),
        ("A. Mount hardware at heights recommended by DHI unless otherwise noted.", False),
        ("3.05 HARDWARE SETS", True),
        ("HW-1: 3 hinges; 1 storeroom lockset; 1 closer; 1 wall stop; 3 silencers.", False),
        ("HW-2: 3 hinges; 1 privacy lockset; 1 wall stop; 3 silencers.", False),
        ("END OF SECTION 08 71 00", True),
    ]
    page = doc.new_page(width=LETTER[0], height=LETTER[1])
    y = 60
    for s, bold in lines:
        if y > LETTER[1] - 60:
            page = doc.new_page(width=LETTER[0], height=LETTER[1])
            y = 60
        text(page, 54, y, s, 10, bold)
        y += 22 if bold else 18
    doc.save(str(path))
    doc.close()


def submittal(path):
    doc = fitz.open()
    p = doc.new_page(width=LETTER[0], height=LETTER[1])
    for i, s in enumerate(["SUBMITTAL TRANSMITTAL", f"Project: {PROJECT} ({NUMBER})",
                           "Submittal No.: 08 71 00-001   Revision: 0",
                           "Title: Door Hardware - Product Data and Hardware Schedule",
                           "Spec Section: 08 71 00", "Subcontractor: Example Hardware Supply (fictitious)",
                           "Submittal types: Product Data; Shop Drawings (Hardware Schedule)",
                           "Deviations from contract documents: NONE. All items as specified."]):
        text(p, 54, 70 + 24 * i, s, 12 if i else 16, bold=(i == 0))
    p = doc.new_page(width=LETTER[0], height=LETTER[1])
    text(p, 54, 60, "HARDWARE SCHEDULE", 14, True)
    for i, s in enumerate(["SET HW-1  Door 101: 3 hinges BB 4.5x4.5; storeroom lockset; closer CL-200; wall stop; silencers",
                           "SET HW-2  Door 103: 3 hinges BB 4.5x4.5; privacy lockset; wall stop; silencers",
                           "SET HW-3  Door 104: 3 hinges BB 4.5x4.5; privacy lockset; closer CL-200; wall stop",
                           "Finish: 630 (satin stainless steel) throughout."]):
        text(p, 54, 90 + 20 * i, s, 9)
    p = doc.new_page(width=LETTER[0], height=LETTER[1])
    text(p, 54, 60, "PRODUCT DATA - CL-200 SURFACE DOOR CLOSER", 14, True)
    for i, s in enumerate(["Model CL-200, surface mounted, rack and pinion.", "[X] ANSI/BHMA A156.4 Grade 2",
                           "[ ] ANSI/BHMA A156.4 Grade 1", "Finishes available: 626, 630, 689",
                           "Listed for use on fire doors."]):
        text(p, 54, 90 + 20 * i, s, 11)
    p = doc.new_page(width=LETTER[0], height=LETTER[1])
    text(p, 54, 60, "PRODUCT DATA - ML-900 MORTISE LOCKSET", 14, True)
    for i, s in enumerate(["Mortise lockset, lever trim.", "[X] ANSI/BHMA A156.13 Grade 1",
                           "Functions: storeroom, privacy, passage.", "Finish: 630"]):
        text(p, 54, 90 + 20 * i, s, 11)
    doc.save(str(path))
    doc.close()


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[1] / "examples" / "sample-project"
    for sub in ("drawings", "specs", "submittals"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    cover(doc)
    floor_plan(doc)
    door_schedule(doc)
    doc.save(str(root / "drawings" / "Sample Clinic - Architectural.pdf"))
    doc.close()
    spec(root / "specs" / "08 71 00 - DOOR HARDWARE.pdf")
    submittal(root / "submittals" / "08 71 00-001 R0 - Door Hardware.pdf")
    print(f"OK: sample project in {root}")


if __name__ == "__main__":
    main(sys.argv)
