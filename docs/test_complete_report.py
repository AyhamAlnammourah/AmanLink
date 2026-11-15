import json
import re
import unittest
from pathlib import Path
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "AmanLink_Graduation_Project_Report_COMPLETE_DRAFT.docx"
METRICS = ROOT / "docs" / "INDEPENDENT_EVALUATION_SYNTHETIC_REPORT.json"

class CompleteReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = Document(DOC)
        cls.paragraphs = [p.text for p in cls.doc.paragraphs]
        cls.body = "\n".join(cls.paragraphs + [
            cell.text for table in cls.doc.tables for row in table.rows for cell in row.cells
        ])

    def test_five_chapters_and_required_preliminary_pages_exist(self):
        for value in (
            "ZARQA UNIVERSITY", "Department of Cybersecurity", "Declaration and Authorization",
            "Abstract", "الملخص", "Table of Contents", "List of Figures",
            "List of Tables", "List of Abbreviations",
            "Chapter 1  Introduction", "Chapter 2  Background and Literature Review",
            "Chapter 3  System Analysis, Threat Modeling and Design",
            "Chapter 4  Implementation and Security Evaluation",
            "Chapter 5  Conclusion and Future Work", "References",
        ):
            self.assertIn(value, self.paragraphs)

    def test_abstract_lengths_and_required_word_format(self):
        en = self.paragraphs[self.paragraphs.index("Abstract") + 1]
        ar = self.paragraphs[self.paragraphs.index("الملخص") + 1]
        self.assertTrue(150 <= len(en.split()) <= 250)
        self.assertTrue(150 <= len(ar.split()) <= 250)
        sec = self.doc.sections[0]
        for field, expected in (
            ("left_margin",3.5),("right_margin",2.5),("top_margin",2.5),("bottom_margin",2.5)
        ):
            self.assertAlmostEqual(getattr(sec,field).cm,expected,places=2)
        self.assertEqual(self.doc.styles["Normal"].font.name,"Times New Roman")
        self.assertEqual(self.doc.styles["Normal"].font.size.pt,12)
        self.assertAlmostEqual(self.doc.styles["Normal"].paragraph_format.line_spacing,1.5)

    def test_figures_tables_and_mermaid_sources_are_embedded(self):
        self.assertEqual(len(self.doc.inline_shapes),10)
        self.assertGreaterEqual(len(self.doc.tables),15)
        for label in ("Figure 3.1","Figure 3.2","Figure 3.3","Figure 4.7","Table 2.1","Table 4.3"):
            self.assertIn(label,self.body)
        xml=self.doc._element.xml
        self.assertIn("sequenceDiagram",self.body)
        self.assertIn("flowchart LR",self.body)
        self.assertIn("TOC",xml)

    def test_citations_resolve_to_ieee_references(self):
        refs=[p for p in self.paragraphs if re.match(r"^\[\d+\]",p)]
        ref_numbers={int(re.match(r"^\[(\d+)\]",p).group(1)) for p in refs}
        self.assertEqual(ref_numbers,set(range(1,29)))
        cited={int(n) for n in re.findall(r"\[(\d{1,2})\]",self.body)}
        self.assertTrue(cited.issubset(ref_numbers))
        self.assertEqual(cited,ref_numbers)
        self.assertEqual(len(refs),28)

    def test_supervisor_target_group_and_accessibility_limits_are_documented(self):
        for text in (
            "older adults", "less digital confidence", "caregiver-guided setup",
            "no older-adult participant study", "not establish accessibility conformance",
            "caregiver setup or large-text settings screens", "ethics-approved usability study",
            "no age-based risk labeling", "InfoHunter product",
        ):
            self.assertIn(text.lower(),self.body.lower())

    def test_technology_hints_are_limited_and_privacy_scoped(self):
        for text in (
            "x-powered-by", "self-reported header values", "reads no page body",
            "does not establish an integration with a distinct infohunter product",
        ):
            self.assertIn(text.lower(),self.body.lower())

    def test_complete_report_has_no_partial_draft_markers_or_future_chapter_language(self):
        self.assertNotIn("End of preliminary pages and Chapter 1 draft.",self.paragraphs)
        self.assertNotIn("The complete report is planned as five chapters.",self.body)

    def test_metrics_in_report_match_current_synthetic_aggregate(self):
        data=json.loads(METRICS.read_text(encoding="utf-8"))
        self.assertEqual(data["sample_count"],378)
        self.assertEqual(data["dataset_provenance_status"],"authored_synthetic_regression_only")
        sms=data["groups"]["sms"]["synthetic"]["metrics"]
        link=data["groups"]["link"]["synthetic"]
        self.assertEqual(sms["confusion_matrix"]["potential_threat"]["potential_threat"],51)
        self.assertEqual(link["scored"],17)
        self.assertEqual(link["not_applicable"],109)
        self.assertIn("378 authored synthetic cases",self.body.lower())
        self.assertIn("not a calibrated classifier benchmark",self.body.lower())
        self.assertIn("no independent, held-out, representative",self.body.lower())

    def test_open_security_and_evaluation_gaps_are_not_hidden(self):
        for text in (
            "4 framework advisory records","real google oauth round trip were not included",
            "no labeled cases","not evaluated by this offline script","does not independently validate dkim",
            "not a production deployment","not a penetration-test certification",
        ):
            self.assertIn(text.lower(),self.body.lower())

    def test_no_secret_key_material_is_embedded(self):
        self.assertNotRegex(self.body,r"AQ\.[A-Za-z0-9_-]{20,}")
        self.assertNotIn("ENGINE_API_SECRET=",self.body)

if __name__ == "__main__":
    unittest.main()
