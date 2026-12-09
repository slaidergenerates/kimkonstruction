#!/usr/bin/env python3
"""Rasterize a drawing page as one overview image plus overlapping tiles small enough for vision to read.

A full 30"x42" sheet at 200 DPI is about 6000x8400 px. Vision models shrink an image that large to roughly
1500 px on its long edge before looking at it, so dimension strings and notes become unreadable. This script
makes the images the model actually needs:

- overview.png: the whole page, sized so its long edge is --overview-px (default 1500). Use it to orient:
  title block, north arrow, grids, where the views are. Never read a dimension or a note from it.
- tile_RC.png: the page cut into a grid of overlapping tiles at --dpi (default 200), each at most --max-px
  (default 1500) on its long edge, so nothing on the sheet is read at less than full resolution. The overlap
  (default 8% of a tile) keeps a note or a dimension string that crosses a tile edge whole in one tile.
- tiles.json: for each tile its file, row, column, and its box as fractions of the page (x1, y1, x2, y2 from
  the top left), so a finding can be cited by position, re-cropped sharper with
  rasterize_page.py --crop (the fractions times 100), or marked up with annotate_pdf.py.

Usage:
    tile_page.py "<sheet.pdf>" <page> --output-dir "<project>/.construction/skills/<skill>/tiles/<sheet>"
    tile_page.py "<sheet.pdf>" <page> --output-dir "<dir>" --dpi 300 --max-px 1500 --overlap 0.08
    tile_page.py "<sheet.pdf>" <page> --output-dir "<dir>" --region 0.5,0.5,1,1   (tile only part of the page)

<page> is 1-based. Prints one line per image written and the grid size. Existing images in the folder with the
same names are replaced; nothing else in it is touched.
"""
import argparse
import json
import math
import sys
from pathlib import Path


def grid(width_px, height_px, max_px, overlap):
    """(rows, cols) so that every tile, overlap included, is at most max_px on each edge."""
    def count(length):
        if length <= max_px:
            return 1
        # n tiles of size s with overlap o*s cover n*s - (n-1)*o*s = length; s <= max_px.
        return max(1, math.ceil((length - overlap * max_px) / (max_px * (1 - overlap))))
    return count(height_px), count(width_px)


def spans(n, overlap):
    """n overlapping spans covering 0..1, as (start, end) fractions."""
    if n == 1:
        return [(0.0, 1.0)]
    size = 1.0 / (n - (n - 1) * overlap)
    step = size * (1 - overlap)
    out = []
    for i in range(n):
        a = i * step
        b = min(1.0, a + size)
        if i == n - 1:
            a, b = max(0.0, 1.0 - size), 1.0
        out.append((round(a, 4), round(b, 4)))
    return out


def tile(pdf_path, page_num, output_dir, dpi=200, max_px=1500, overlap=0.08, overview_px=1500, region=None):
    try:
        import fitz  # pymupdf
    except ImportError:
        print("ERROR: pymupdf not installed. Run: pip install PyMuPDF", file=sys.stderr)
        return 1
    if not 0 <= overlap < 0.5:
        print("ERROR: --overlap must be at least 0 and below 0.5", file=sys.stderr)
        return 1
    doc = fitz.open(pdf_path)
    if page_num < 1 or page_num > len(doc):
        print(f"ERROR: Page {page_num} out of range (1-{len(doc)})", file=sys.stderr)
        return 1
    page = doc[page_num - 1]
    rect = page.rect
    rx1, ry1, rx2, ry2 = region or (0.0, 0.0, 1.0, 1.0)
    if not (0 <= rx1 < rx2 <= 1 and 0 <= ry1 < ry2 <= 1):
        print("ERROR: --region must be x1,y1,x2,y2 fractions of the page with x1<x2, y1<y2", file=sys.stderr)
        return 1

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Overview of the whole page.
    long_pts = max(rect.width, rect.height)
    ov_zoom = overview_px / long_pts
    ov = page.get_pixmap(matrix=fitz.Matrix(ov_zoom, ov_zoom))
    ov.save(str(out / "overview.png"))
    print(f"OK: overview.png ({ov.width}x{ov.height}px, whole page, orientation only)")

    zoom = dpi / 72.0
    region_w_px = rect.width * (rx2 - rx1) * zoom
    region_h_px = rect.height * (ry2 - ry1) * zoom
    rows, cols = grid(region_w_px, region_h_px, max_px, overlap)
    row_spans, col_spans = spans(rows, overlap), spans(cols, overlap)

    tiles = []
    for r, (ya, yb) in enumerate(row_spans, start=1):
        for c, (xa, xb) in enumerate(col_spans, start=1):
            x1 = rx1 + (rx2 - rx1) * xa
            x2 = rx1 + (rx2 - rx1) * xb
            y1 = ry1 + (ry2 - ry1) * ya
            y2 = ry1 + (ry2 - ry1) * yb
            clip = fitz.Rect(rect.x0 + rect.width * x1, rect.y0 + rect.height * y1,
                             rect.x0 + rect.width * x2, rect.y0 + rect.height * y2)
            pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip)
            name = f"tile_{r}{c}.png" if rows < 10 and cols < 10 else f"tile_{r:02d}_{c:02d}.png"
            pix.save(str(out / name))
            tiles.append({"file": name, "row": r, "col": c,
                          "box": [round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4)],
                          "px": [pix.width, pix.height]})
            print(f"OK: {name} ({pix.width}x{pix.height}px) box {tiles[-1]['box']}")

    index = {"pdf": str(pdf_path), "page": page_num, "dpi": dpi, "rows": rows, "cols": cols,
             "overlap": overlap, "region": [rx1, ry1, rx2, ry2],
             "page_size_in": [round(rect.width / 72, 2), round(rect.height / 72, 2)],
             "overview": "overview.png", "tiles": tiles}
    (out / "tiles.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    doc.close()
    print(f"OK: {rows}x{cols} tiles at {dpi} DPI, index in {out / 'tiles.json'}")
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description="Overview plus overlapping vision-sized tiles of a drawing page")
    p.add_argument("pdf", help="Path to PDF file")
    p.add_argument("page", type=int, help="Page number (1-based)")
    p.add_argument("--output-dir", required=True, help="Folder for overview.png, tile_*.png and tiles.json")
    p.add_argument("--dpi", type=int, default=200, help="Tile resolution (default 200; 300 for fine print)")
    p.add_argument("--max-px", type=int, default=1500, help="Longest tile edge in pixels (default 1500)")
    p.add_argument("--overlap", type=float, default=0.08, help="Overlap between tiles as a fraction (default 0.08)")
    p.add_argument("--overview-px", type=int, default=1500, help="Longest overview edge in pixels (default 1500)")
    p.add_argument("--region", help="Tile only this part of the page: x1,y1,x2,y2 as 0-1 fractions")
    args = p.parse_args(argv)
    region = None
    if args.region:
        try:
            region = tuple(float(v) for v in args.region.split(","))
            assert len(region) == 4
        except (ValueError, AssertionError):
            print("ERROR: --region must be four comma-separated numbers", file=sys.stderr)
            return 1
    return tile(args.pdf, args.page, args.output_dir, args.dpi, args.max_px, args.overlap, args.overview_px, region)


if __name__ == "__main__":
    sys.exit(main())
