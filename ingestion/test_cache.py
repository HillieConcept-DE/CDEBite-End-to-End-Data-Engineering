import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pipeline import telemetry
from common import GPS


class Source:
    reads = 0
    parts = {'day=01/p.parquet': b'A'}

    def get_paginator(self, name):
        return self

    def paginate(self, Bucket, Prefix):
        yield {'Contents': [dict(Key=Prefix+k, ETag=v.hex(), Size=len(v)) for k, v in self.parts.items()]}

    def get_object(self, Bucket, Key, IfMatch):
        self.reads += 1
        return {'Body': io.BytesIO(bytes.fromhex(IfMatch))}


class Replay(unittest.TestCase):
    def test_changes_and_late_arrival(self):
        env = {'CDE_'+n.upper()+'_URI': 's3://example-bucket/'+n for n in GPS}
        source = Source()
        with tempfile.TemporaryDirectory() as d, patch.dict('os.environ', env):
            p = Path(d)
            telemetry(source, p/'first', p/'cache')
            telemetry(source, p/'again', p/'cache')
            self.assertEqual(source.reads, 2)
            source.parts = {'day=01/p.parquet': b'B', 'day=02/p.parquet': b'C'}
            telemetry(source, p/'changed', p/'cache')
            self.assertEqual(source.reads, 6)
            self.assertEqual(len(list((p/'changed').rglob('*.parquet'))), 4)
