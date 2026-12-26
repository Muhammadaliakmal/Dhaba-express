"""Build downloadable PDF and Excel files from the same approved report data."""

from io import BytesIO
from textwrap import wrap
from xml.etree.ElementTree import Element, SubElement, tostring
from zipfile import ZIP_DEFLATED, ZipFile


def report_rows(report: dict):
    yield ["Dhaba Express sales report"]
    yield ["Start date", report["period_start"] or "All dates", "End date", report["period_end"] or "All dates"]
    yield ["Completed orders", report["total_orders"], "Revenue (PKR minor units)", report["total_revenue_cents"]]
    for title, keys, fields in (
        ("Sales by day", ("date", "orders", "revenue_cents"), ("Date", "Orders", "Revenue (minor units)")),
        ("Best sellers", ("food_id", "count"), ("Food ID", "Quantity")),
        ("Ingredient consumption", ("ingredient_id", "quantity"), ("Ingredient ID", "Quantity")),
        ("Inventory", ("name", "unit", "current_stock", "minimum_stock"), ("Ingredient", "Unit", "Current", "Minimum")),
        ("Cash payments", ("method", "status", "count", "total_cents"), ("Method", "Status", "Count", "Amount (minor units)")),
    ):
        group = {
            "Sales by day": "sales_trend", "Best sellers": "best_selling_items",
            "Ingredient consumption": "ingredient_consumption", "Inventory": "inventory_status",
            "Cash payments": "payment_reports",
        }[title]
        yield []
        yield [title]
        yield list(fields)
        yield from ([record[key] for key in keys] for record in report[group])


def to_excel(report: dict) -> bytes:
    """Create an Office Open XML workbook. Text cells never become formulas."""
    sheet = Element("worksheet", xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main")
    columns = SubElement(sheet, "cols")
    SubElement(columns, "col", min="1", max="1", width="42", customWidth="1")
    SubElement(columns, "col", min="2", max="4", width="24", customWidth="1")
    data = SubElement(sheet, "sheetData")
    for index, values in enumerate(report_rows(report), start=1):
        row = SubElement(data, "row", r=str(index))
        for column, value in zip("ABCD", values, strict=False):
            address = f"{column}{index}"
            if isinstance(value, int):
                SubElement(SubElement(row, "c", r=address), "v").text = str(value)
            else:
                cell = SubElement(row, "c", r=address, t="inlineStr")
                value = "".join(ch for ch in str(value) if ch >= " " and ch not in "\ufffe\uffff")
                SubElement(SubElement(cell, "is"), "t").text = value
    spreadsheet = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    office_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    package_rel = "http://schemas.openxmlformats.org/package/2006/relationships"
    output = BytesIO()
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml",
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>')
        archive.writestr("_rels/.rels",
            f'<Relationships xmlns="{package_rel}"><Relationship Id="rId1" Type="{office_rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        archive.writestr("xl/workbook.xml",
            f'<workbook xmlns="{spreadsheet}" xmlns:r="{office_rel}"><sheets><sheet name="Sales" sheetId="1" r:id="rId1"/></sheets></workbook>')
        archive.writestr("xl/_rels/workbook.xml.rels",
            f'<Relationships xmlns="{package_rel}"><Relationship Id="rId1" Type="{office_rel}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        archive.writestr("xl/worksheets/sheet1.xml", tostring(sheet, encoding="utf-8"))
    return output.getvalue()


def to_pdf(report: dict) -> bytes:
    """Create a paginated PDF using the standard Courier font and a text-only stream."""
    lines = [
        line
        for row in report_rows(report)
        for line in (wrap("  |  ".join(str(value) for value in row), width=89) or [""])
    ]
    pages = [lines[index:index + 45] for index in range(0, len(lines), 45)]
    references = " ".join(f"{4 + 2 * index} 0 R" for index in range(len(pages)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {len(pages)} /Kids [{references}] >>".encode("ascii"),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
    ]
    for index, lines_on_page in enumerate(pages):
        stream_id = 5 + index * 2
        objects.append((
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {stream_id} 0 R >>"
        ).encode("ascii"))
        body = bytearray(b"BT /F1 10 Tf 15 TL 36 748 Td\n")
        for line in [f"Dhaba Express  |  Page {index + 1} of {len(pages)}", "", *lines_on_page]:
            clean = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            body.extend(b"(" + clean.encode("cp1252", errors="replace") + b") Tj T*\n")
        body.extend(b"ET")
        objects.append(f"<< /Length {len(body)} >>\nstream\n".encode("ascii") + body + b"\nendstream")
    output = BytesIO()
    output.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for index, item in enumerate(objects, start=1):
        offsets.append(output.tell())
        output.write(f"{index} 0 obj\n".encode("ascii") + item + b"\nendobj\n")
    xref = output.tell()
    output.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets:
        output.write(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    return output.getvalue()
