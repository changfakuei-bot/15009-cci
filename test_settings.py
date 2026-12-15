import json,re,unittest
from pathlib import Path
ROOT=Path(__file__).parent
class SettingsTest(unittest.TestCase):
 def test_base(self):
  s=(ROOT/'public/index.html').read_text();self.assertIn("localStorage.getItem('cci-base-netlify-v2')||'2026-01'",s);self.assertIn("$('resetBase').onclick",s);self.assertIn('正式契約基準月：民國115年1月',s);self.assertNotIn("||'2025-12'",s)
 def test_data(self):
  s=(ROOT/'public/index.html').read_text();m=re.search(r'const SEED\s*=\s*(\[.*?\]);',s);self.assertIsNotNone(m);a=json.loads(m.group(1));b=json.loads((ROOT/'seed.json').read_text());key=lambda r:(r['month'],r['key'],r['basis']);self.assertEqual({key(r):r['value'] for r in a},{key(r):r['value'] for r in b});self.assertEqual(len(a),5564);self.assertEqual(len({r['key'] for r in a}),28)
