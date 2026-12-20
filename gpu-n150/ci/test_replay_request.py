"""Strict tests for the one-shot R12 replay request stage."""
import json
import tempfile
import unittest
from pathlib import Path
from request_input import read_request, RequestError


class ReplayRequest(unittest.TestCase):
    def write(self,root,body):
        p=root/'request.json'
        p.write_text(json.dumps(body))
        return p

    def test_exact_replay_stage_passes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=self.write(root,dict(stage='R12-REPLAY',scope='REPLAY',reason='RUN012 regression replay only'))
            self.assertEqual(read_request(p)['stage'],'R12-REPLAY')

    def test_wrong_scope_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.write(Path(d),dict(stage='R12-REPLAY',scope='INVENTORY',reason='x'))
            with self.assertRaisesRegex(RequestError,'INVALID_SCOPE'):
                read_request(p)

    def test_extra_key_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.write(Path(d),dict(stage='R12-REPLAY',scope='REPLAY',reason='x',unsafe=True))
            with self.assertRaisesRegex(RequestError,'INVALID_SCOPE'):
                read_request(p)

    def test_empty_reason_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.write(Path(d),dict(stage='R12-REPLAY',scope='REPLAY',reason=''))
            with self.assertRaisesRegex(RequestError,'INVALID_SCOPE'):
                read_request(p)

    def test_duplicate_key_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'request.json'
            p.write_text('{"stage":"R12-REPLAY","stage":"R12-J02","scope":"REPLAY","reason":"x"}')
            with self.assertRaisesRegex(RequestError,'DUPLICATE_KEY'):
                read_request(p)

    def test_boolean_reason_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.write(Path(d),dict(stage='R12-REPLAY',scope='REPLAY',reason=True))
            with self.assertRaisesRegex(RequestError,'INVALID_SCHEMA'):
                read_request(p)

    def test_stage_case_is_strict(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.write(Path(d),dict(stage='r12-replay',scope='REPLAY',reason='x'))
            with self.assertRaisesRegex(RequestError,'INVALID_STAGE'):
                read_request(p)
