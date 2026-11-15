import unittest
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt
from docx.oxml.ns import qn

DOC = Path(__file__).with_name("AmanLink_Graduation_Project_Report_Preliminary_and_Chapter_1.docx")

def words(text):
    return [w for w in text.split() if w.strip()]

class ReportStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = Document(DOC)

    def test_english_and_arabic_abstracts_are_150_to_250_words(self):
        pars = [p.text for p in self.doc.paragraphs]
        en = pars[pars.index("Abstract") + 1]
        ar = pars[pars.index("الملخص") + 1]
        self.assertGreaterEqual(len(words(en)), 150)
        self.assertLessEqual(len(words(en)), 250)
        self.assertGreaterEqual(len(words(ar)), 150)
        self.assertLessEqual(len(words(ar)), 250)

    def test_required_page_geometry_is_set(self):
        sec = self.doc.sections[0]
        self.assertAlmostEqual(sec.left_margin.cm, 3.5, places=2)
        self.assertAlmostEqual(sec.right_margin.cm, 2.5, places=2)
        self.assertAlmostEqual(sec.top_margin.cm, 2.5, places=2)
        self.assertAlmostEqual(sec.bottom_margin.cm, 2.5, places=2)

    def test_body_style_uses_times_new_roman_12_and_one_and_half_spacing(self):
        style = self.doc.styles["Normal"]
        self.assertEqual(style.font.name, "Times New Roman")
        self.assertEqual(style.font.size.pt, 12)
        self.assertAlmostEqual(style.paragraph_format.line_spacing, 1.5)

    def test_required_chapter_one_sections_and_ieee_citations_exist(self):
        text = "\n".join(p.text for p in self.doc.paragraphs)
        for heading in (
            "1.1 Background", "1.3 Problem Statement", "1.4 Aim and Objectives",
            "1.5 Significance of the Project", "1.6 Scope and Limitations",
            "1.7 Ethical and Legal Considerations", "1.8 Methodology Overview",
            "1.9 Organization of the Report", "References",
        ):
            self.assertIn(heading, text)
        self.assertIn("[1]", text)
        self.assertIn("[2]", text)

    def test_toc_field_and_bilingual_abstract_are_present(self):
        xml = self.doc._element.xml
        self.assertIn('TOC', xml)
        text = "\n".join(p.text for p in self.doc.paragraphs)
        self.assertIn("Abstract", text)
        self.assertIn("الملخص", text)

    def test_scope_and_evaluation_limits_are_disclosed(self):
        text = "\n".join(p.text for p in self.doc.paragraphs)
        self.assertIn("do not establish external validity", text)
        self.assertIn("cannot by itself prove who sent the content", text)
        self.assertIn("synthetic accuracy as a real-world security guarantee", text)

if __name__ == "__main__":
    unittest.main()


