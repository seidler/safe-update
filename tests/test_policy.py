import unittest
from safe_update.models import Package
from safe_update.policy import assess, nvml_status, KMP

class PolicyTests(unittest.TestCase):
    def test_future_kernel_and_repo(self):
        p = Package(KMP, '620.85.02_k6.12.0_160100.10-lp161.2.1', repository='OBS')
        r = assess([KMP,'libnvidia-ml'], [p], p.version, '6.12.0-160100.9-default')
        self.assertEqual(r['kmp_targets'], ['6.12.0-160100.10-default'])
        self.assertEqual(set(r['statuses']), {'INCOMPLETE UPDATE','UNTRUSTED REPOSITORY','KERNEL UPDATE REQUIRED'})
        self.assertFalse(r['installation_approved'])
        self.assertEqual(assess([KMP],[p],p.version,r['kmp_targets'][0],['OBS'])['statuses'], ['CONSISTENT CANDIDATE'])
    def test_nvml(self):
        p = Package('libnvidia-ml','620.85.02-1')
        self.assertEqual(nvml_status([p],'620.70.06'),'NVML VERSION MISMATCH')
        self.assertEqual(nvml_status([p],'620.85.02'),'MATCH')
        self.assertEqual(nvml_status([p],None),'UNKNOWN')
