import unittest,json
from pathlib import Path
from cci_api import ITEM,parse_response
from refresh import initial,merge,KEYS
ROOT=Path(__file__).parent
class CloudTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  p=initial();cls.p=p; cls.special={};cls.total=[]
  for f in ('cci_live_partial_fixture.json','cci_live_remaining_fixture.json','cci_live_retry_fixture.json'):
   for e in json.loads((ROOT/f).read_text()):
    if not e['ok']:continue
    q=e['request'];items=''.join(k for k,v in ITEM.items() if v in q['CategoriesId'].split(','));metal=q['CategoryIds']=='7'
    for r in parse_response(json.dumps({'PageHtml':e['PageHtml']}).encode(),items,metal):cls.special[r[:3]]=r
  cls.special=list(cls.special.values());cls.total=[(r['month'],r['key'],r['basis'],r['value'],r['source']) for r in p['data'] if r['key']=='total']
 def test_replay(self):
  p=merge(self.p,self.special,self.total,'test','2026-11');self.assertEqual(len(p['data']),5564);self.assertFalse(p['revisions']);self.assertEqual(p['coverage']['available'],28)
 def test_revision(self):
  t=list(self.total);r=t[-1];t[-1]=(*r[:3],r[3]+.01,r[4]);p=merge(self.p,self.special,t,'test','2026-11');self.assertEqual(len(p['history']),2);self.assertEqual(len(p['revisions']),1);self.assertEqual(p['revisions'][0]['first'],r[3])
 def test_missing(self):
  with self.assertRaises(ValueError):merge(self.p,self.special[:-1],self.total,'test','2026-11')
 def test_stale(self):
  with self.assertRaises(ValueError):merge(self.p,[r for r in self.special if r[0]<'2026-11'],self.total,'test','2026-11')
