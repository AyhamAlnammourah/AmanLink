"""Verify that the Word report preserves the five-person defense sequence and evidence."""

import re
import unittest

from docx import Document
from docx.oxml.ns import qn

from build_defense_report_ar import OUTPUT, SOURCE


def clean(text):
    return text.replace("\u200e", "").replace("\u200f", "")


class DefenseReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = Document(OUTPUT)
        cls.paragraphs = cls.doc.paragraphs
        cls.full_text = "\n".join(clean(p.text) for p in cls.paragraphs)

    def test_chapter_openers_and_section_assignments_follow_defense_order(self):
        assignments = [clean(p.text) for p in self.paragraphs if p.style.name == "Panel"]
        self.assertEqual([re.search(r"Member (\d)", value)[1] for value in assignments],
                         [str(member) for member in range(1, 6) for _ in range(3)])
        for index, p in enumerate(self.paragraphs):
            if p.style.name == "Panel":
                self.assertEqual(self.paragraphs[index + 1].style.name, "Heading 1")
            if re.match(r"[1-5]\.\d ", clean(p.text)):
                chapter = clean(p.text)[0]
                self.assertEqual(self.paragraphs[index - 1].style.name, "Speaker")
                self.assertIn(f"Member {chapter}", clean(self.paragraphs[index - 1].text))

    def test_every_member_has_a_script_and_demonstration_with_four_handoffs(self):
        for member in range(1, 6):
            for label in ("نص مقترح", "ما تعرضه"):
                self.assertIn(f"Member {member}  •  {label}", self.full_text)
            if member < 5:
                self.assertRegex(self.full_text, rf"Member {member}  •  جملة التسليم.*Member {member + 1}")
        self.assertEqual(self.full_text.count("جملة التسليم"), 4)

    def test_cover_and_contents_list_all_members_and_planned_pages(self):
        self.assertIn("جامعة الزرقاء", self.full_text)
        self.assertIn("كلية تكنولوجيا المعلومات", self.full_text)
        self.assertIn("قسم الأمن السيبراني", self.full_text)
        cover_members = [clean(row.cells[0].text) for row in self.doc.tables[0].rows[1:]]
        self.assertEqual(cover_members, [f"Member {member}" for member in range(1, 6)])
        headings = [p for p in self.paragraphs if p.style.name == "Heading 1"]
        self.assertEqual(len(headings), SOURCE.read_text(encoding="utf-8").count("\n@page "))
        self.assertEqual(len(headings), 20)
        page_starts = [p for p in self.paragraphs if p.paragraph_format.page_break_before]
        self.assertEqual(len(page_starts), 20)
        contents = [[clean(cell.text) for cell in row.cells] for row in self.doc.tables[1].rows]
        for member in range(1, 6):
            start = 4 + (member - 1) * 3
            self.assertEqual(contents[member + 1][2], f"{start}–{start + 2}")
        self.assertTrue(all(p.style.name in ("Panel", "Heading 1") for p in page_starts))

    def test_bilingual_abstract_uses_appropriate_paragraph_directions(self):
        for heading, setting in (("الملخص", "1"), ("Abstract", "0")):
            index = next(i for i, p in enumerate(self.paragraphs) if clean(p.text) == heading)
            for p in self.paragraphs[index:index + 2]:
                self.assertEqual(p._p.pPr.find(qn("w:bidi")).get(qn("w:val")), setting)
                expected_alignment = "start" if setting == "1" else "left"
                self.assertEqual(p._p.pPr.find(qn("w:jc")).get(qn("w:val")), expected_alignment)
        for table in self.doc.tables:
            self.assertTrue(table.table_direction)
        for p in self.paragraphs:
            if p.style.name == "Panel":
                self.assertTrue(any(re.fullmatch(r"Member [1-5]", clean(run.text)) for run in p.runs))

    def test_report_exposes_synthetic_coverage_and_security_limits(self):
        tables = [[clean(cell.text) for cell in row.cells] for table in self.doc.tables for row in table.rows]
        self.assertIn(["الرسائل القصيرة", "126/126", "75.4%", "55.6%"], tables)
        self.assertIn(["الرسائل المركّبة", "126/126", "75.4%", "55.6%"], tables)
        self.assertIn(["الروابط", "17/126", "23.5%", "14.0%"], tables)
        for expected in ("378", "269", "30 يوماً", "المجدول", "قارئات الشاشة", "نتيجة التحليل غير حاسمة"):
            self.assertIn(expected, self.full_text)
        self.assertEqual(sum(relation.is_external for relation in self.doc.part.rels.values()), 14)

    def test_security_questions_are_distributed_across_all_five_members(self):
        expected = (
            ("1.7", "1.8", "1.9", "حدود الثقة", "السّلبيات الكاذبة"),
            ("2.5", "2.6", "2.7", "2.8", "OAuth state", "CSRF", "RS256", "loopback", "XSS"),
            ("3.6", "3.7", "3.8", "3.9", "SSRF", "Authentication-Results", "DKIM"),
            ("4.5", "4.6", "4.7", "AES-256-CBC", "HMAC-SHA-256", "APP_KEY"),
            ("5.6", "5.7", "5.8", "مصفوفة الالتباس", "الجاهزية للنشر"),
        )
        technical = re.split(r"الفصل (?:الأول|الثاني|الثالث|الرابع|الخامس) \| أسئلة[^\n]+\n", self.full_text)
        self.assertEqual(len(technical), 6)
        for section, terms in zip(technical[1:], expected):
            own_questions = section.split("متابعة الفصل", 1)[0]
            for term in terms:
                self.assertIn(term, own_questions)
