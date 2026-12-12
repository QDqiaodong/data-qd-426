from unittest import TestCase
from demo import pair, request


class TextRelay(TestCase):
    def test_switch_with_pending_prefix(self):
        with pair() as (source, operator):
            self.assertEqual(request(source, 'FEED e282'), 'OK 2')
            self.assertEqual(request(operator, 'SWITCH 0 latin-1'), 'OK 1')
            self.assertEqual(request(source, 'FEED ff'), 'ERR encoding')
            self.assertEqual(request(source, 'FEED ace9'), 'OK 0 0/20AC 1/00E9')
            self.assertEqual(request(source, 'END'), 'OK')

    def test_surrogate_pair_spans_two_switches(self):
        with pair() as (source, operator):
            self.assertEqual(request(operator, 'SWITCH 0 utf-16-le'), 'OK 1')
            self.assertEqual(request(source, 'FEED 3dd800'), 'OK 3')
            self.assertEqual(request(operator, 'SWITCH 1 latin-1'), 'OK 2')
            self.assertEqual(request(operator, 'SWITCH 2 utf-8'), 'OK 3')
            self.assertEqual(request(source, 'FEED de41'), 'OK 0 1/1F600 3/0041')

    def test_bad_frame_rolls_back_whole_feed(self):
        with pair() as (source, other):
            self.assertEqual(request(source, 'FEED c3'), 'OK 1')
            self.assertEqual(request(source, 'FEED a9ff'), 'ERR encoding')
            self.assertEqual(request(source, 'END'), 'ERR incomplete')
            self.assertEqual(request(other, 'END'), 'OK')
            self.assertEqual(request(source, 'FEED a9'), 'OK 0 0/00E9')

    def test_policy_rejections(self):
        with pair() as (source, operator):
            self.assertEqual(request(operator, 'SWITCH 0 other'), 'ERR argument')
            self.assertEqual(request(operator, 'SWITCH 2 latin-1'), 'ERR argument')
            self.assertEqual(request(source, 'FEED c3a9'), 'OK 0 0/00E9')
