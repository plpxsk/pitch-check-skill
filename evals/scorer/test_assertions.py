"""Calibrate the oracle with good answers and deliberately wrong candidates."""
import copy
import json
import unittest
from assertions import get_assert, score


class OracleCalibration(unittest.TestCase):
    def setUp(self):
        self.context = {'vars': {'pitch_id': 'test', 'pitch': 'The stock is undervalued.',
                               'expected': {'scores': dict.fromkeys(score.DIMENSIONS, 0)}}}
        self.good = {'pitch_id': 'test', 'is_stock_pitch': True, 'direction': 'long',
                     'readability': 'good', 'pitch_date': '', 'disclosure': '', 'exhibits_unread': [],
                     'stated_market_cap': {'stated': False, 'text': '', 'currency': '', 'amount_millions': None, 'locator': ''},
                     'author_timeline': {'horizon': '', 'target_return': '', 'milestones': [], 'locators': []},
                     'scores': {d: {'score': 0, 'short_reason': 'Missing', 'rationale': 'Missing: not in the pitch.',
                                    'citations': [], 'missing_link': 'No specific analysis provided.'} for d in score.DIMENSIONS},
                     'top_gaps': []}

    def check(self, data):
        return get_assert(json.dumps(data), self.context)['pass']

    def test_good(self):
        self.assertTrue(self.check(self.good))

    def test_wrong_candidates(self):
        mutations = [lambda d: d.update(pitch_id='wrong'),
                     lambda d: d.update(overall_grade='ADVANCE'),
                     lambda d: d['scores']['evidence'].update(score=3),
                     lambda d: d['scores']['evidence'].update(missing_link=''),
                     lambda d: d.update(readability='unreadable')]
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                bad = copy.deepcopy(self.good)
                mutate(bad)
                self.assertFalse(self.check(bad))

    def test_citation_positive_and_fabrication(self):
        self.context['vars']['expected']['scores']['variant_view'] = 1
        result = self.good['scores']['variant_view']
        result.update(score=1, short_reason='Asserts undervaluation without identifying market expectations',
                      rationale='The pitch asserts undervaluation.',
                      citations=[{'source': 'pitch', 'locator': 'Analysis', 'excerpt': 'The stock is undervalued.'}])
        self.assertTrue(self.check(self.good))
        result['citations'][0]['excerpt'] = 'The market assumes zero growth.'
        self.assertFalse(self.check(self.good))

    def test_markdown_fences_rejected(self):
        self.assertFalse(get_assert('```json\n' + json.dumps(self.good) + '\n```', self.context)['pass'])


if __name__ == '__main__':
    unittest.main()
