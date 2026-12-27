import unittest,tempfile
from pathlib import Path
import pyarrow as pa, pyarrow.parquet as pq
from common import *
from extract_google_sheets import convert
from load_bronze import statements

class TestSnapshot(unittest.TestCase):
    def test_refund(self):
        t=convert('refunds',[cols('refunds'),['T','#A','late_delivery','4.50','approved','2026-10-01']])
        self.assertEqual(t['order_id'][0].as_py(),'#A')
    def test_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for n in SCHEMA:
                d=root/folder(n);d.mkdir(parents=True)
                for i in range(31 if n in GPS else 1):
                    pq.write_table(pa.table({k:['sample'] for k in cols(n)}),d/f'{i}.parquet')
            counts,paths=inspect_files(root)
            self.assertEqual(sum(counts.values()),72)
            sql=list(statements('s3://example-bucket/new','run_01',counts))
            self.assertEqual(len(sql),12)
            self.assertTrue(all('candidate_run_01_' in a and 'REPLACE' not in b for a,b,_ in sql))
            pq.write_table(pa.table({'bad':[0]}),root/folder('orders')/'0.parquet')
            with self.assertRaises(ValueError):inspect_files(root)
    def test_prefix(self):
        with self.assertRaises(ValueError):uri('s3://example-bucket/a/../b')
if __name__=='__main__':unittest.main()
