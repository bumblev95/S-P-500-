import io
import csv
import json
import unittest
from pathlib import Path
from audit_prospective_recovery_jan2027 import verify, FOLDER

class RecoveryBoundaryTests(unittest.TestCase):
    def setUp(self):
        folder = Path(__file__).resolve().parents[1] / FOLDER
        self.issue = json.loads((folder / 'sources/issue.json').read_bytes())
        self.publication = json.loads((folder / 'sources/publication.json').read_bytes())
        self.protocol = json.loads((folder / 'sources/protocol.json').read_bytes())
        self.evidence = json.loads((folder / 'EVIDENCE.json').read_bytes())
        self.trends = list(csv.DictReader(io.StringIO((folder / 'sources/trend.csv').read_text())))

    def call(self):
        return verify(self.issue, self.publication, self.protocol, self.evidence, self.trends)

    def test_late_capture_is_rejected(self):
        self.issue['capturedAt'] = '2027-02-02T05:00:00Z'
        with self.assertRaises(ValueError):
            self.call()

    def test_modified_combination_is_rejected(self):
        self.issue['rows'][0]['methods']['fixed50']['predictedReturn'] += .01
        with self.assertRaisesRegex(ValueError, 'formula'):
            self.call()

    def test_changed_source_row_hash_is_rejected(self):
        self.issue['rows'][0]['sourceRows']['v5Sha256'] = 'invalid'
        with self.assertRaisesRegex(ValueError, 'manifest'):
            self.call()

if __name__ == '__main__':
    unittest.main()
