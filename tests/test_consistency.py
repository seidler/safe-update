import unittest
from safe_update.models import Package as P
from safe_update.consistency import analyze
from safe_update.backends.zypper import parse_search

class Tests(unittest.TestCase):
    def test_regression(self):
        names = ('kernel','compute','libnvidia-ml','libnvidia-cfg','nvidia-persistenced')
        old = [P(n,'620.70.06-1') for n in names]
        partial = [P(n,'620.85.02-1') for n in names[2:]]
        r = analyze(names,old[:2]+partial,old+partial)
        self.assertFalse(r.consistent)
        self.assertEqual(r.common,((620,70,6),))
        self.assertFalse(r.newer)
        self.assertFalse(analyze(names,old,old+partial).newer)
    def test_complete(self):
        names=('a','b')
        self.assertEqual(analyze(names,[P(n,'620.70.06-1') for n in names],[P(n,'620.85.02-1') for n in names]).newer,((620,85,2),))
    def test_missing(self):
        self.assertFalse(analyze(('a','b'),[P('a','1.2-1')],[]).consistent)
    def test_kmp(self):
        self.assertEqual(P('a','620.70.06_k6.12.0_160100.9-160100.1.1').version,(620,70,6))
    def test_unknown(self):
        with self.assertRaises(ValueError):
            _=P('a','unknown').version
    def test_xml(self):
        xml='<stream><search-result><solvable-list><solvable name="a" kind="package" edition="620.70.06-1" arch="x86_64" repository="NVIDIA"/></solvable-list></search-result></stream>'
        self.assertEqual(parse_search(xml,('a',),'x86_64'),[P('a','620.70.06-1','x86_64','NVIDIA')])
    def test_bad_xml(self):
        with self.assertRaises(ValueError):
            parse_search('<stream/>',('a',),'x86_64')
    def test_order(self):
        self.assertGreater(P('a','620.100.01-1').version,P('a','620.85.02-1').version)
    def test_multiple(self):
        self.assertFalse(analyze(('a',),[P('a','1.2-1'),P('a','1.3-1')],[]).consistent)
