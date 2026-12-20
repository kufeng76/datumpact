import asyncio
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from tools.tour import replay


class Replay(unittest.TestCase):
    def test_recorded_decisions(self):
        data = asyncio.run(replay.capture())
        for key, status, value, raw, expected, received in [
            ('D06', 'OK', 0, 0, 0, 0), ('missing', 'NOT_READY', None, 0, None, 0),
            ('restore', 'OK', 0, 0, 0, 0), ('D04', 'NOT_READY', None, 0, None, 0),
            ('D03', 'CHECK_FAILED', None, 1, 2, 1), ('D01', 'OK', 2, 2, 5, 5)
        ]:
            row = data['cases'][key]
            self.assertEqual((row['raw'], row['expected'], row['received']), (raw, expected, received))
            result = row['response']
            self.assertEqual(result['status'], status)
            self.assertEqual('data' in result, status == 'OK')
            if value is not None:
                self.assertIs(type(result['data']['overdue_count']), int)
                self.assertEqual(result['data'], {'overdue_count': value})
            if key == 'D03':
                self.assertEqual(result['rule'], 'reconcile')
            self.assertTrue(set(result) <= {'status', 'product', 'version', 'data', 'rule', 'stage'})
        self.assertEqual(data['cases']['restore'], data['cases']['D06'])
        self.assertEqual(replay.serialize(data), (replay.MEDIA / 'records.js').read_text())

    def test_static_allowlist(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'site'
            replay.export(folder)
            self.assertEqual({p.name for p in folder.iterdir()}, replay.PUBLIC | {'.nojekyll'})
            self.assertTrue(all(p.suffix in {'.html', '.js', '.mp4', '.srt'} or p.name == '.nojekyll'
                                for p in folder.iterdir()))
            with self.assertRaises(FileExistsError):
                replay.export(folder)

    def test_export_rejects_changed_record_before_creating_site(self):
        from unittest.mock import patch
        source = replay.MEDIA
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "site"
            fixture = Path(tmp) / "records.js"
            fixture.write_text((source / fixture.name).read_text() + "// private\n")
            with patch.object(replay, "MEDIA", Path(tmp)), patch.object(replay, "PUBLIC", {fixture.name}):
                with self.assertRaises(ValueError):
                    replay.export(dest)
            self.assertFalse(dest.exists())

    def test_projection_rejects_numeric_lookalikes_and_extra_data(self):
        row = dict(status="OK", product=replay.PROJECT, version="1.0.0", stage="output")
        for data in ({"overdue_count": False}, {"overdue_count": 0.0}, {"overdue_count": -1},
                     {"overdue_count": 0, "private": "extra"}):
            with self.assertRaises(ValueError):
                replay.business(dict(row, data=data))
