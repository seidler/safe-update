import unittest
from unittest.mock import patch
from types import SimpleNamespace
from safe_update.models import Package
from safe_update.selection import choices_for
from safe_update.policy import assess, KMP
from safe_update.backends.zypper import repository_aliases, resolve_repositories, nvml_runtime

class V14(unittest.TestCase):
    def test_alias(self):
        mapping, rows = repository_aliases('<stream><repo alias="openSUSE:repo-oss" name="repo-oss (16.1)"/><repo alias="NVIDIA" name="NVIDIA"/></stream>')
        p = Package(KMP,'620.70.06_k6.12.0_160100.9-1',repository='repo-oss (16.1)')
        self.assertEqual(resolve_repositories([p],mapping)[0].repository,'openSUSE:repo-oss')
    def test_duplicate_name(self):
        mapping,_ = repository_aliases('<stream><repo alias="a" name="same"/><repo alias="b" name="same"/></stream>')
        self.assertNotIn('same',mapping)
    def test_release(self):
        a,b = [Package('libnvidia-ml','620.85.02-lp161.'+r+'.1',repository='NVIDIA') for r in ('15','16')]
        # Stub RPM comparator to verify delegation, not RPM semantics.
        with patch.dict('sys.modules', {'rpm':SimpleNamespace(labelCompare=lambda x,y:(x>y)-(x<y))}):
            self.assertEqual(choices_for(a.name,[a,b],a.version),{b})
    def test_cross_repo(self):
        a,b = [Package('libnvidia-ml','620.85.02-1',repository=r) for r in ('NVIDIA','CUDA')]
        self.assertEqual(choices_for(a.name,[a,b],a.version),{a,b})
    def test_real_partial(self):
        from pathlib import Path
        from safe_update.config import load
        names=load(Path('config/nvidia-g07.toml'))['packages']
        rows=[Package(n,'620.85.02-lp161.16.1',repository='NVIDIA') for n in names if n not in (KMP,'nvidia-open-driver-G07-signed-kmp-meta')]
        r=assess(names,rows,(620,85,2),'6.12.0-160100.9-default',['NVIDIA'])
        self.assertEqual(len(r['missing']),2)
        self.assertIn('KMP MISSING',r['statuses'])
        self.assertNotIn('KMP TARGET UNKNOWN',r['statuses'])
        self.assertFalse(r['installation_approved'])
    @patch('safe_update.backends.zypper.run',return_value='620.70.06\n')
    def test_runtime(self,run):
        self.assertEqual(nvml_runtime()['versions'],['620.70.06'])
    @patch('safe_update.backends.zypper.run',side_effect=RuntimeError('NVML mismatch'))
    def test_runtime_failure(self,run):
        self.assertEqual(nvml_runtime()['status'],'FAILED')
