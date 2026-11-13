import copy
import csv
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from core.evaluation_v2 import evaluate_v2,language,validate_samples,SCANNERS

class EvaluationV2Test(unittest.TestCase):
 def samples(self):
  return [dict(text=t,url='',label=label,source='synthetic fixture',kind=kind) for t,label,kind in [
   ('عينة عربية أولى','potential_threat','synthetic'),('عينة عربية ثانية','no_warning','synthetic'),('عينة عربية ثالثة','use_caution','synthetic'),
   ('First English fixture','potential_threat','real'),('Second English fixture','no_warning','real')]]
 def test_known_multiclass_metrics_intersections_and_no_mixed_kind_pool(self):
  predictions=['potential_threat','potential_threat','no_warning','use_caution','no_warning'];samples=self.samples()
  with patch('core.evaluation_v2.measure',side_effect=lambda scanner,row:(predictions[samples.index(row)],'ok')):
   report=evaluate_v2(samples)
  self.assertEqual({'synthetic','real'},set(report['groups']))
  for scanner in SCANNERS:
   ar=report['groups']['synthetic'][scanner]['ar'];self.assertEqual(3,ar['scored'])
   red=ar['verdicts']['potential_threat'];self.assertEqual([1,1,0,1],[red[k] for k in ['tp','fp','fn','tn']]);self.assertEqual(.5,red['precision']);self.assertEqual(1,red['recall']);self.assertAlmostEqual(2/3,red['f1'])
   self.assertIsNone(ar['verdicts']['use_caution']['precision']);self.assertEqual(0,ar['verdicts']['use_caution']['recall'])
   self.assertEqual(2,report['groups']['real'][scanner]['en']['count']);self.assertIsNone(report['groups']['real'][scanner]['ar']['verdicts']['no_warning']['f1'])
  raw=json.dumps(report,ensure_ascii=False);self.assertNotIn(samples[0]['text'],raw);self.assertNotIn('synthetic fixture',raw)
 def test_unavailable_and_inapplicable_never_become_predictions_or_scores(self):
  with patch('core.evaluation_v2.measure',return_value=(None,'unavailable')):report=evaluate_v2(self.samples())
  g=report['groups']['synthetic']['sms']['ar'];self.assertEqual(0,g['scored']);self.assertEqual(3,g['unavailable']);self.assertIsNone(g['verdicts']['potential_threat']['recall'])
 def test_actual_local_scanners_called_and_missing_url_not_applicable(self):
  result={'threat_level':'no_warning','details':{}}
  with patch('core.evaluation_v2.scan_sms',return_value=result) as sms,patch('core.evaluation_v2.scan_link',return_value=result) as link,patch('core.evaluation_v2.analyze_message',return_value=result) as combined:
   report=evaluate_v2(self.samples());self.assertEqual(5,sms.call_count);link.assert_not_called();self.assertEqual(5,combined.call_count)
  self.assertEqual(3,report['groups']['synthetic']['link']['ar']['not_applicable'])
 def test_language_heuristic_removes_urls_and_does_not_assume_url_language(self):
  self.assertEqual('ar',language('وصلني https://example.test/login'));self.assertEqual('mixed',language('رمز OTP'))
  self.assertEqual('en',language('Hello'));self.assertEqual('und',language('https://example.test'));self.assertEqual('und',language('12345'))
 def test_duplicates_bad_labels_nul_and_size_rejected_without_raw_errors(self):
  rows=self.samples();rows[1]['text']=rows[0]['text'];rows[1]['kind']='real'
  with self.assertRaises(ValueError):validate_samples(rows)
  for field,value in [('label','phishing'),('kind','unknown'),('url','x'*2001),('text','PRIVATE\x00')]:
   rows=self.samples();rows[0][field]=value
   with self.assertRaises(ValueError) as error:validate_samples(rows)
   self.assertNotIn('PRIVATE',str(error.exception))
 def test_bundled_arabic_english_development_data_runs_without_external_calls_and_contains_all_labels(self):
  path=Path(__file__).parent/'data'/'evaluation_v2_synthetic.csv'
  with path.open(encoding='utf-8',newline='') as f:rows=list(csv.DictReader(f))
  self.assertEqual(126,len(rows));self.assertEqual({'synthetic'},{r['kind'] for r in rows});self.assertEqual({'potential_threat','use_caution','no_warning'},{r['label'] for r in rows})
  report=evaluate_v2(rows);self.assertEqual([],report['external_apis_used']);self.assertEqual(126,report['sample_count'])
  reverse=evaluate_v2(list(reversed(rows)));self.assertEqual(report['dataset_sha256'],reverse['dataset_sha256']);self.assertEqual(report['groups'],reverse['groups'])
if __name__=='__main__':unittest.main()
