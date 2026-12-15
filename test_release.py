"""Replay all 19 actual public query replies, no simulated index values."""
import json,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
from cci_api import ITEM,parse_response,query_plan,fetch_all,EXPECTED
ROOT=Path(__file__).parent
class ReleaseTests(unittest.TestCase):
 def test_all_actual_replies(self):
  seed={(r['month'],r['key'],r['basis']):r['value'] for r in json.loads((ROOT/'seed.json').read_text())}
  replies={};count=0
  for file in ('cci_live_partial_fixture.json','cci_live_remaining_fixture.json','cci_live_retry_fixture.json'):
   for e in json.loads((ROOT/file).read_text()):
    if not e['ok']:continue
    q=e['request'];items=''.join(k for k,v in ITEM.items() if v in q['CategoriesId'].split(','));metal=q['CategoryIds']=='7'
    raw=json.dumps({'PageHtml':e['PageHtml']},ensure_ascii=False).encode();self.assertNotIn((items,metal),replies);replies[items,metal]=raw
    rows=parse_response(raw,items,metal);count+=len(rows)
    for m,k,b,v,s in rows:self.assertEqual(seed[m,k,b],v)
  self.assertEqual(count,11857);self.assertEqual(set(replies),set(query_plan()))
  def send(body):
   q=json.loads(json.loads(body)['data']);items=''.join(k for k,v in ITEM.items() if v in q['CategoriesId'].split(','));return replies[items,q['CategoryIds']=='7']
  with patch('time.sleep'):
   rows=fetch_all(send,date(2026,11,1))
  self.assertEqual(len(rows),4509);self.assertEqual({r[1] for r in rows},EXPECTED)
  for m,k,b,v,s in rows:self.assertEqual(seed[m,k,b],v)
