import unittest
import subprocess
import tempfile
from pathlib import Path
from safe_update.models import Package
from safe_update.transaction import plan, validate
from safe_update.cli import fmt

class TransactionTests(unittest.TestCase):
    def setUp(self):
        self.p = Package('a','620.85.02-1','x86_64','NVIDIA')
        self.xml = '<stream><install-summary><to-upgrade><solvable name="a" edition="620.85.02-1" arch="x86_64" repository="NVIDIA"/></to-upgrade></install-summary></stream>'
    def test_format(self):
        self.assertEqual(fmt((620,70,6)), '620.70.06')
    def test_plan(self):
        self.assertEqual(plan(['a'],[self.p],self.p.version),[self.p])
    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            plan(['a'],[self.p,Package('a','620.85.02-2','x86_64','CUDA')],self.p.version)
    def test_missing(self):
        with self.assertRaises(ValueError):
            plan(['a'],[],self.p.version)
    def test_exact(self):
        self.assertTrue(validate(self.xml,[self.p]))
    def test_removal(self):
        self.assertFalse(validate(self.xml.replace('</install-summary>','<to-remove/></install-summary>'),[self.p]))
    def test_wrong_version(self):
        self.assertFalse(validate(self.xml.replace('620.85.02','620.70.06'),[self.p]))
    def test_wrong_repo(self):
        self.assertFalse(validate(self.xml.replace('NVIDIA','CUDA'),[self.p]))
    def test_unknown(self):
        self.assertFalse(validate('<stream/>',[self.p]))
    def test_warning(self):
        self.assertFalse(validate(self.xml.replace('<stream>','<stream><message type="warning"/>'),[self.p]))
    def test_external_launcher(self):
        launcher = Path(__file__).resolve().parents[1]/'safe-update'
        with tempfile.TemporaryDirectory() as d:
            link = Path(d)/'launcher'
            link.symlink_to(launcher)
            for path in (launcher,link):
                self.assertEqual(subprocess.check_output([str(path),'--version'],cwd=d,text=True).strip(),'1.2.0')
