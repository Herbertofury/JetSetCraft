#!/usr/bin/env python3
"""Exercise the real research-browser builder without editing its source catalogue."""
from collections import Counter
import json
import unittest
from unittest.mock import Mock, patch

import build_research_browser as builder


class ResearchPassTests(unittest.TestCase):
    def catalogue(self):
        rows = []
        for identifier, batch, checked, legacy in (
            ('older', '2026-10-31', '2026-10-31', False),
            ('newer', '2026-11-01', '2026-11-01', False),
            ('historical', 'legacy', 'Earlier atlas; not reverified in this pass', True),
        ):
            rows.append(dict(id=identifier, title=identifier, category='Movement',
                             source_url='https://example.invalid/reference', lesson='Movement',
                             application='Test route', checked=checked, batch=batch, legacy=legacy,
                             priority='Legacy' if legacy else 'P1'))
        return dict(checked='November 1, 2026', entries=rows,
                    passes=[dict(id='2026-10-31', label='Earlier pass', entry_count=1),
                            dict(id='2026-11-01', label='Later pass', entry_count=1)],
                    latest_batch='2026-11-01', counts=dict(Counter(row['category'] for row in rows)),
                    new_entries=2, legacy_entries=1)

    def build(self, catalogue):
        source = Mock()
        source.read_text.return_value = json.dumps(catalogue)
        template = Mock()
        template.read_text.return_value = '__LATEST_COUNT__|__FRESH_COUNT__|__LEGACY_COUNT__|__TOTAL_COUNT__|__CATALOGUE_JSON__'
        with patch.object(builder, 'SOURCE', source), patch.object(builder, 'TEMPLATE', template):
            return builder.build()

    def test_current_and_historical_records_keep_their_own_dates(self):
        catalogue = self.catalogue()
        self.assertTrue(self.build(catalogue).startswith('1|2|1|3|'))
        self.assertEqual(json.loads(self.build(catalogue).split('|', 4)[4]), catalogue)
        catalogue['passes'].reverse()
        self.assertTrue(self.build(catalogue).startswith('1|2|1|3|'))

    def test_older_record_cannot_claim_to_have_been_checked_in_newer_pass(self):
        catalogue = self.catalogue()
        catalogue['entries'][0]['checked'] = '2026-11-01'
        with self.assertRaisesRegex(ValueError, 'checked date must match'):
            self.build(catalogue)

    def test_newer_record_cannot_claim_an_undeclared_check_date(self):
        catalogue = self.catalogue()
        catalogue['entries'][1]['checked'] = '2026-12-01'
        with self.assertRaisesRegex(ValueError, 'checked date must match'):
            self.build(catalogue)

    def test_latest_pointer_cannot_roll_back_to_older_pass(self):
        catalogue = self.catalogue()
        catalogue['latest_batch'] = '2026-10-31'
        with self.assertRaisesRegex(ValueError, 'most recent declared research pass'):
            self.build(catalogue)


if __name__ == '__main__':
    unittest.main()
