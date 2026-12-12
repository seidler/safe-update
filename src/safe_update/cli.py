import argparse
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
from . import __version__
from .config import load
from .consistency import analyze
from .backends import zypper

def main(argv=None):
    parser = argparse.ArgumentParser(description='Read-only package consistency checker')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--status',action='store_true')
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--version',action='version',version=__version__)
    parser.add_argument('--config',type=Path,default=Path(__file__).with_name('nvidia-g07.toml'))
    parser.add_argument('--verbose',action='store_true')
    args = parser.parse_args(argv)
    try:
        cfg = load(args.config)
        names,arch = cfg['packages'],cfg['architecture']
        installed = zypper.installed(names,arch)
        available = zypper.available(names,arch) if args.check else []
        result = analyze(names,installed,available)
        print('Group:',cfg['name'])
        for name in names:
            print(name+':', ', '.join(p.edition for p in installed if p.name==name) or 'MISSING')
            if args.verbose:
                for p in sorted((p for p in available if p.name==name),key=lambda p:p.version,reverse=True):
                    print('  ',p.edition,p.repository)
        print('Installed versions:', 'consistent' if result.consistent else 'INCONSISTENT OR INCOMPLETE')
        if args.check:
            print('Cached metadata only; freshness not verified')
            print('Missing repository packages:', ', '.join(result.missing_available) or 'none')
            for label,versions in [('Common versions',result.common),('Newer candidates',result.newer)]:
                print(label+':', ', '.join('.'.join(map(str,v)) for v in versions) or 'none')
            print('No installation approval: solver, kernel ABI and locks not validated.')
        return 0 if result.consistent else 2
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,ET.ParseError,subprocess.SubprocessError) as e:
        print('Analysis aborted:',e,file=sys.stderr)
        return 3

if __name__ == '__main__':
    sys.exit(main())
