"""Read installed RPMs and cached repository metadata; never install packages."""
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
from ..models import Package

SYSTEM_PATH = '/usr/bin:/usr/sbin:/bin:/sbin'

def executable(name):
    """Resolve system tools without trusting the caller's PATH."""
    if name not in ('rpm', 'zypper', 'modinfo'):
        raise ValueError(f'Unsupported system tool: {name}')
    path = shutil.which(name, path=SYSTEM_PATH)
    if not path:
        raise FileNotFoundError(f'{name} not found in {SYSTEM_PATH}')
    return path

def run(args):
    p = subprocess.run([executable(args[0]), *args[1:]], capture_output=True, text=True, timeout=180, env={**os.environ,'LC_ALL':'C','PATH':SYSTEM_PATH})
    if p.returncode:
        raise RuntimeError(f'{args[0]} exited {p.returncode}: {p.stderr[:500]}')
    return p.stdout

def installed(names, arch):
    import re
    rows = []
    for line in run(['rpm','-qa','--qf',r'%{NAME}\t%{VERSION}-%{RELEASE}\t%{ARCH}\n']).splitlines():
        n,e,a = line.split('\t')
        if (n in names or re.fullmatch(r'cuda-drivers(?:-[0-9]+)?', n)) and a == arch:
            rows.append(Package(n,e,a,'@System'))
    return rows

def parse_search(xml,names,arch):
    root = ET.fromstring(xml)
    lists = root.findall('.//solvable-list')
    if not lists or any(m.get('type') in ('error','warning') for m in root.iter('message')):
        raise ValueError('Missing search results or zypper warning/error')
    rows = []
    for listing in lists:
        for n in listing.findall('solvable'):
            if n.get('name') not in names or n.get('kind') != 'package' or n.get('arch') != arch:
                continue
            repo = n.attrib['repository']
            if repo not in ('@System','(System Packages)','System Packages'):
                rows.append(Package(n.attrib['name'],n.attrib['edition'],arch,repo))
    return rows

def available(names,arch):
    return parse_search(run(['zypper','--non-interactive','--no-refresh','--xmlout','search','--details','--match-exact','--type','package',*names]),names,arch)
