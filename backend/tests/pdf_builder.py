"""Build tiny single-page PDFs for tests without any PDF-writing dependency."""


def _escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(texts, rules=()):
    """texts: [(x, y, text)] in points from the bottom-left; rules: [(x1, y1, x2, y2)] stroked lines."""
    ops = [f"{x1} {y1} m {x2} {y2} l S" for x1, y1, x2, y2 in rules]
    ops.append("BT /F1 10 Tf")
    ops += [f"1 0 0 1 {x} {y} Tm ({_escape(text)}) Tj" for x, y, text in texts]
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref_at = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref_at)
    return out


def build_table_pdf(rows, column_edges, top=700, row_height=20):
    """Draw a fully ruled grid with one row of cells per entry in rows."""
    bottom = top - row_height * len(rows)
    rules = [(column_edges[0], top - i * row_height, column_edges[-1], top - i * row_height)
             for i in range(len(rows) + 1)]
    rules += [(x, top, x, bottom) for x in column_edges]
    texts = [
        (column_edges[col] + 4, top - (r + 1) * row_height + 6, value)
        for r, row in enumerate(rows)
        for col, value in enumerate(row)
    ]
    return build_pdf(texts, rules)
