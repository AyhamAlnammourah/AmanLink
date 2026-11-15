"""Build the bilingual-title Arabic AmanLink defense report using python-docx."""

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_DIRECTION, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.shared import Cm, Pt, RGBColor


DOCS = Path(__file__).resolve().parent
SOURCE = DOCS / "AMANLINK_DEFENSE_REPORT_AR.md"
OUTPUT = DOCS / "AmanLink_Graduation_Defense_Report_AR.docx"
NAVY = "10243D"
TEAL = "076660"
INK = "202E3D"
MUTED = "435B70"
PALE = "EAF4F3"
FONT = "Arial"
WESTERN = re.compile(
    r"(\[\d+(?:[، ,–-]+\d+)*\]|[A-Za-z0-9][A-Za-z0-9_./:+%(),\-–]*"
    r"(?: [A-Za-z0-9][A-Za-z0-9_./:+%(),\-–]*)*)"
)


def element(parent, tag, **attrs):
    item = OxmlElement(f"w:{tag}")
    for key, value in attrs.items():
        item.set(qn(f"w:{key}"), str(value))
    parent.append(item)
    return item


def direction(p, rtl, align=None):
    pp = p._p.get_or_add_pPr()
    bidi = pp.find(qn("w:bidi"))
    if bidi is None:
        bidi = OxmlElement("w:bidi")
        pp.insert_element_before(bidi, "w:spacing", "w:jc", "w:outlineLvl", "w:rPr")
    bidi.set(qn("w:val"), "1" if rtl else "0")
    if align is None and rtl:
        pp.get_or_add_jc().set(qn("w:val"), "start")
    else:
        p.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.LEFT


def apply_font(subject, size, color, bold=False):
    subject.font.name = FONT
    subject.font.size = Pt(size)
    subject.font.bold = bold
    subject.font.color.rgb = RGBColor.from_string(color)
    rpr = subject._element.get_or_add_rPr()
    rpr.rFonts.set(qn("w:cs"), FONT)
    element(rpr, "bCs", val=int(bold))
    element(rpr, "szCs", val=int(size * 2))


def write(p, value, rtl=True):
    for part_index, part in enumerate(value.split("**")):
        chunks = WESTERN.split(part) if rtl else [part]
        for index, chunk in enumerate(chunks):
            if chunk:
                latin = not rtl or index % 2 == 1
                if rtl and latin:
                    chunk = "\u200e" + chunk + "\u200e"
                run = p.add_run(chunk)
                rpr = run._element.get_or_add_rPr()
                if part_index % 2:
                    run.bold = True
                    element(rpr, "bCs", val=1)
                element(rpr, "rtl", val=int(not latin))
                element(rpr, "lang", val="en-US", bidi="ar-JO")


def paragraph(target, value, style="Normal", rtl=True, align=None):
    p = target.add_paragraph(style=style)
    direction(p, rtl, align)
    write(p, value, rtl)
    return p


def define_styles(doc):
    specs = [
        ("Normal", 12.5, INK, False, 0, 8, 1.36, False),
        ("Heading 1", 27, NAVY, True, 0, 13, 1.12, True),
        ("Heading 2", 15, NAVY, True, 0, 5, 1.18, True),
        ("Panel", 11.5, TEAL, True, 4, 11, 1.25, True),
        ("Speaker", 9, TEAL, True, 11, 3, 1.13, True),
        ("Card", 11.5, INK, False, 3, 9, 1.29, False),
        ("Table Text", 10.5, INK, False, 0, 0, 1.18, False),
        ("Table Head", 10.5, "FFFFFF", True, 0, 0, 1.18, False),
        ("Diagram Node", 11, NAVY, True, 0, 0, 1.2, False),
        ("Diagram Arrow", 10, TEAL, True, 1, 1, 1.0, True),
        ("Cover Title", 44, NAVY, True, 3, 10, 1.1, True),
        ("Cover Line", 15, NAVY, True, 5, 8, 1.19, True),
        ("Cover Meta", 11.5, MUTED, False, 4, 10, 1.19, False),
        ("Running Footer", 9, MUTED, False, 0, 0, 1.0, False),
    ]
    for name, size, color, bold, before, after, line, keep in specs:
        if name not in doc.styles:
            doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style = doc.styles[name]
        apply_font(style, size, color, bold)
        fmt = style.paragraph_format
        fmt.space_before = Pt(before)
        fmt.space_after = Pt(after)
        fmt.line_spacing = line
        fmt.keep_with_next = keep
        fmt.widow_control = True


def borderless_with_padding(table):
    pr = table._tbl.tblPr
    borders = element(pr, "tblBorders")
    for side in ("top", "bottom", "left", "right", "insideH", "insideV"):
        element(borders, side, val="nil")
    margin = element(pr, "tblCellMar")
    for side, value in (("top", 85), ("bottom", 85), ("left", 145), ("right", 145)):
        element(margin, side, w=value, type="dxa")


def table(doc, headers, rows, widths=None, *, centered=False, rtl=True):
    layout = doc.add_table(rows=0, cols=len(headers))
    layout.alignment = WD_TABLE_ALIGNMENT.CENTER
    layout.table_direction = WD_TABLE_DIRECTION.RTL if rtl else WD_TABLE_DIRECTION.LTR
    layout.autofit = False
    widths = widths or [16.1 / len(headers)] * len(headers)
    for col, width in zip(layout.columns, widths):
        col.width = Cm(width)
    borderless_with_padding(layout)
    sequence = [headers, *rows] if headers[0] else rows
    for index, values in enumerate(sequence):
        header = bool(headers[0]) and index == 0
        row = layout.add_row()
        row_pr = row._tr.get_or_add_trPr()
        element(row_pr, "cantSplit")
        if header:
            element(row_pr, "tblHeader")
        for column, (cell, value) in enumerate(zip(row.cells, values)):
            cell.width = Cm(widths[column])
            fill = NAVY if header else (PALE if index % 2 == 0 or centered else "F5F7FA")
            element(cell._tc.get_or_add_tcPr(), "shd", fill=fill, val="clear")
            p = cell.paragraphs[0]
            p.style = "Table Head" if header else ("Diagram Node" if centered else "Table Text")
            direction(p, rtl, WD_ALIGN_PARAGRAPH.CENTER if centered else None)
            write(p, value, rtl)
        if index != len(sequence) - 1:
            for cell in row.cells:
                cell.paragraphs[0].paragraph_format.keep_with_next = True
    return layout


def footer(section):
    p = section.footer.paragraphs[0]
    p.style = "Running Footer"
    direction(p, False, WD_ALIGN_PARAGRAPH.CENTER)
    write(p, "AmanLink   /   ", False)
    element(p._p, "fldSimple", instr="PAGE")


def cover(doc):
    center = WD_ALIGN_PARAGRAPH.CENTER
    p = paragraph(doc, "جامعة الزرقاء", "Cover Line", align=center)
    p.paragraph_format.space_before = Pt(42)
    paragraph(doc, "كلية تكنولوجيا المعلومات  •  قسم الأمن السيبراني", "Cover Line", align=center)
    paragraph(doc, "ZARQA UNIVERSITY  /  FACULTY OF INFORMATION TECHNOLOGY", "Cover Meta", False, center)
    p = paragraph(doc, "AmanLink", "Cover Title", False, center)
    p.paragraph_format.space_before = Pt(42)
    paragraph(doc, "منصة ثنائية اللغة لتحليل مؤشرات التصيّد والهندسة الاجتماعية", "Cover Line", align=center)
    paragraph(doc, "A Bilingual Platform for Rule-Based Phishing Risk Analysis", "Cover Meta", False, center)
    p = paragraph(doc, "تقرير مشروع التخرج ودليل المناقشة", "Cover Line", align=center)
    p.paragraph_format.space_before = Pt(19)
    table(doc, ["عضو الفريق", "الاسم الكامل", "الرقم الجامعي"],
          [[f"Member {number}", "____________________", "_______________"] for number in range(1, 6)],
          [3.5, 7.6, 5.0])
    p = paragraph(doc, "**المشرف الأكاديمي** ____________________", "Cover Meta", align=center)
    p.paragraph_format.space_before = Pt(17)
    paragraph(doc, "**العام الجامعي / الفصل** ____________________", "Cover Meta", align=center)
    paragraph(doc, "تحديث التقرير حتى 15 نوفمبر 2026", "Cover Meta", align=center)


def contents(doc):
    table(doc, ["المتحدث", "الفصل أو القسم", "الصفحة", "مدة الشرح"], [
        ["—", "الملخص / Abstract", "2", "—"],
        ["Member 1", "1. المشكلة ونمذجة التهديد", "4–6", "3 دقائق"],
        ["Member 2", "2. المصادقة والتفويض وحماية الاتصال", "7–9", "4 دقائق"],
        ["Member 3", "3. تحليل الأدلة وحدود الفحوص", "10–12", "5 دقائق"],
        ["Member 4", "4. التشفير والخصوصية وإدارة البيانات", "13–15", "4 دقائق"],
        ["Member 5", "5. التحقق والنتائج والجاهزية الأمنية", "16–18", "4 دقائق"],
        ["الأعضاء الخمسة", "الأسئلة المشتركة", "19", "حسب اللجنة"],
        ["—", "المراجع ومصادر التحقق", "20–21", "—"],
    ], [3.3, 7.3, 2.4, 3.1])


def metrics(doc):
    report = json.loads((DOCS / "INDEPENDENT_EVALUATION_SYNTHETIC_REPORT.json").read_text(encoding="utf-8"))
    rows = []
    for key, label in (("sms", "الرسائل القصيرة"), ("message", "الرسائل المركّبة"), ("link", "الروابط")):
        group = report["groups"][key]["synthetic"]
        values = group["metrics"]
        rows.append([label, f"{group['scored']}/{group['samples']}",
                     f"{values['accuracy']:.1%}", f"{values['macro_f1']:.1%}"])
    table(doc, ["مسار الفحص", "محتسبة / إجمالي", "الدقة", "متوسط F1 الكلي"], rows, [4.7, 4.6, 2.9, 3.9])


def diagram(doc, rows):
    path = rows[:-1]
    for index, (title, detail) in enumerate(path):
        layout = table(doc, [""], [[f"{title}  |  {detail}"]], [16.1], centered=True)
        if index < len(path) - 1:
            layout.cell(0, 0).paragraphs[0].paragraph_format.keep_with_next = True
            paragraph(doc, "↕", "Diagram Arrow", align=WD_ALIGN_PARAGRAPH.CENTER)
    title, detail = rows[-1]
    paragraph(doc, f"**مسار التخزين من Laravel إلى {title}**  |  {detail}", "Card")


def reference(doc, content):
    description, *urls = content.split(" | ")
    p = paragraph(doc, description)
    for index, url in enumerate(urls):
        rel_id = p.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
        link = element(p._p, "hyperlink")
        link.set(qn("r:id"), rel_id)
        run = element(link, "r")
        rpr = element(run, "rPr")
        element(rpr, "color", val=TEAL)
        element(rpr, "u", val="single")
        element(run, "t").text = "   [المصدر]" if len(urls) == 1 else f"   [المصدر {index + 1}]"


def build_defense_report():
    doc = Document()
    define_styles(doc)
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.left_margin, section.right_margin = Cm(2.45), Cm(2.45)
    section.top_margin, section.bottom_margin = Cm(2.1), Cm(2.0)
    section.footer_distance = Cm(0.9)
    section.different_first_page_header_footer = True
    footer(section)
    doc.core_properties.title = "AmanLink | تقرير مشروع التخرج ودليل المناقشة"
    doc.core_properties.subject = "جامعة الزرقاء | كلية تكنولوجيا المعلومات | الأمن السيبراني"
    doc.core_properties.author = "AmanLink Project Team"
    cover(doc)
    rtl = True
    member = None
    assignment = []
    lines = iter(SOURCE.read_text(encoding="utf-8").splitlines())
    for line in lines:
        if not line or line.startswith(("# ", "<!--")):
            continue
        if line.startswith("@member "):
            assignment = line.removeprefix("@member ").split(" | ")
        elif line.startswith("@page "):
            page_title = line.removeprefix("@page ")
            member = None
            if assignment:
                number, *details = assignment
                member = f"Member {number}"
                panel_text = "  •  ".join((member, *(details or ["متابعة الفصل"])))
                p = paragraph(doc, panel_text, "Panel")
                p.paragraph_format.page_break_before = True
                paragraph(doc, page_title, "Heading 1")
            else:
                p = paragraph(doc, page_title, "Heading 1")
                p.paragraph_format.page_break_before = True
            assignment = []
        elif line == "@english":
            rtl = False
        elif line == "@arabic":
            rtl = True
        elif line.startswith("## "):
            if member:
                paragraph(doc, f"المتحدث  /  {member}", "Speaker")
            paragraph(doc, line.removeprefix("## "), "Heading 2", rtl)
        elif line.startswith("@table "):
            headers = line.removeprefix("@table ").split(" | ")
            rows = []
            for data in lines:
                if data == "@endtable":
                    break
                rows.append(data.split(" | "))
            table(doc, headers, rows, [4.3, 11.8])
        elif line == "@diagram":
            rows = []
            for data in lines:
                if data == "@enddiagram":
                    break
                rows.append(data.split(" | "))
            diagram(doc, rows)
        elif line == "@toc":
            contents(doc)
        elif line == "@metrics":
            metrics(doc)
        elif line.startswith("@ref "):
            reference(doc, line.removeprefix("@ref "))
        elif line.startswith("@"):
            tag, value = line.split(" ", 1)
            label = {"@say": "نص مقترح", "@demo": "ما تعرضه", "@handoff": "جملة التسليم"}[tag]
            paragraph(doc, f"**{member}  •  {label}**  |  {value}", "Card")
        else:
            p = paragraph(doc, line, rtl=rtl)
            last = p._p.getprevious()
            if last is not None and last.tag == qn("w:tbl"):
                p.paragraph_format.space_before = Pt(8)
    doc.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    print(build_defense_report())
