"""Read-only analysis and guarded solver simulation."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
from . import __version__
from .config import load
from .consistency import analyze
from .backends import zypper
from .transaction import plan, simulate

def fmt(v):
    return '.'.join(str(n).zfill(2) if i == 2 else str(n) for i,n in enumerate(v))

def config_path():
    # Root never implicitly reads a user's configuration.
    paths = [] if os.geteuid() == 0 else [Path(os.environ.get('XDG_CONFIG_HOME', Path.home()/'.config'))/'safe-update/nvidia-g07.toml']
    paths += [Path('/etc/safe-update/nvidia-g07.toml'), Path(__file__).with_name('nvidia-g07.toml')]
    return next(p for p in paths if p.is_file())

def kernel_status():
    result = {'loaded': None, 'on_disk': None, 'running_kernel': os.uname().release, 'errors': []}
    try:
        result['loaded'] = Path('/sys/module/nvidia/version').read_text().strip() or None
    except OSError as e:
        result['errors'].append(f'Loaded module: {e}')
    try:
        result['on_disk'] = zypper.run(['modinfo','-k',result['running_kernel'],'-F','version','nvidia']).strip() or None
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        result['errors'].append(f'On-disk module: {e}')
    known = bool(result['loaded'] and result['on_disk'])
    result['match'] = result['loaded'] == result['on_disk'] if known else None
    result['status'] = ('MATCH' if result['match'] else 'MISMATCH') if known else 'UNKNOWN'
    return result

def lock_names(xml):
    """Best-effort display only; never use this to authorize a transaction."""
    if xml is None:
        return None
    root = ET.fromstring(xml)
    if any(m.get('type') in ('error','warning') for m in root.iter('message')):
        return None
    lists = list(root.iter('lock-list')) + list(root.iter('locks'))
    if not lists:
        return None
    entries = [n for listing in lists for n in listing.findall('lock')]
    names = [n.get('name') or n.findtext('name') for n in entries]
    if any(not n for n in names) or (not entries and any(list(x) for x in lists)):
        return None
    return sorted(set(names))

def main(argv=None):
    parser = argparse.ArgumentParser(description='Read-only package consistency checker')
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ('status','check','dry-run'):
        mode.add_argument('--'+name,action='store_true')
    mode.add_argument('--version',action='version',version=__version__)
    parser.add_argument('--config',type=Path)
    parser.add_argument('--verbose',action='store_true')
    parser.add_argument('--json',action='store_true')
    parser.add_argument('--refresh',action='store_true',help='Explicitly refresh repository metadata (requires root)')
    if not (sys.argv[1:] if argv is None else argv):
        parser.print_help()
        return 0
    args = parser.parse_args(argv)
    try:
        cfg = load(args.config or config_path())
        names,arch = cfg['packages'],cfg['architecture']
        if args.refresh:
            if os.geteuid() != 0:
                raise ValueError('Refresh requires root; run sudo zypper refresh separately')
            zypper.run(['zypper','--non-interactive','refresh'])
        installed = zypper.installed(names,arch)
        checking = args.check or args.dry_run
        available = zypper.available(names,arch) if checking else []
        result = analyze(names,installed,available)
        versions = sorted({p.version for p in available},reverse=True)
        current = max((p.version for p in installed),default=())
        missing = {fmt(v): [n for n in names if not any(p.name==n and p.version==v for p in available)] for v in versions if v>current}
        try:
            locks = zypper.run(['zypper','--non-interactive','--no-refresh','--xmlout','locks'])
            ET.fromstring(locks)
        except (OSError,RuntimeError,ET.ParseError,subprocess.SubprocessError):
            locks = None
        data = {'group':cfg['name'],'installed':[asdict(p) for p in installed], 'consistent':result.consistent,
                'kernel':kernel_status(),'locks_xml':locks,'lock_names':lock_names(locks),'metadata_refreshed':args.refresh,
                'common':[fmt(v) for v in result.common], 'newer':[fmt(v) for v in result.newer],
                'missing_by_version':missing,'missing_repository_packages':list(result.missing_available),
                'installation_approved':False}
        if args.verbose:
            data['available'] = [asdict(p) for p in available]
        code = 0 if result.consistent else 2
        if args.dry_run:
            data['simulation'] = {'status':'no newer candidate'}
            if not result.consistent or locks is None:
                data['simulation'] = {'status':'blocked: inconsistent inventory or unknown locks'}
                code = 4
            elif result.newer:
                try:
                    selected = plan(names,available,result.newer[0])
                    data['simulation'] = simulate(selected)
                    code = 0 if data['simulation']['exact_plan_match'] else 4
                except (ValueError,RuntimeError,ET.ParseError,OSError,subprocess.SubprocessError) as e:
                    data['simulation'] = {'status':'blocked','reason':str(e)}
                    code = 4
        if not result.consistent:
            decision = 'BLOCKED: installed group inconsistent or incomplete'
        elif not checking:
            decision = 'NOT CHECKED: status only'
        elif not result.newer:
            decision = 'NO UPDATE: no newer complete package group'
        else:
            decision = 'NOT APPROVED: candidate requires further validation'
        data['decision'] = decision
        if args.json:
            print(json.dumps(data,indent=2))
        else:
            print('Group:',cfg['name'])
            for name in names:
                if args.verbose:
                    print(name+':', ', '.join(p.edition for p in installed if p.name==name) or 'MISSING')
                if args.verbose:
                    for p in sorted((p for p in available if p.name==name),key=lambda p:p.version,reverse=True):
                        print('  ',p.edition,p.repository)
            print('Installed versions:', 'consistent' if result.consistent else 'INCONSISTENT OR INCOMPLETE')
            print('Installed packages:', f'{len(set(p.name for p in installed))}/{len(names)}')
            print('Installed version:', ', '.join(fmt(v) for v in sorted({p.version for p in installed})) or 'UNKNOWN')
            k = data['kernel']
            print('Running kernel:', k['running_kernel'])
            print('Loaded kernel module:', k['loaded'] or 'UNKNOWN')
            print('On-disk kernel module:', k['on_disk'] or 'UNKNOWN')
            print('Kernel module status:', k['status'])
            for error in k['errors']:
                print('  ', error)
            print('Package locks:', 'UNKNOWN (inspect --json or zypper locks)' if data['lock_names'] is None else ', '.join(data['lock_names']) or 'none')
            if checking:
                print('Metadata:', 'refreshed' if args.refresh else 'cached; freshness not verified')
                print('Latest available version:', fmt(versions[0]) if versions else 'none')
                print('Latest complete version:', data['common'][0] if data['common'] else 'none')
                print('Common versions:', ', '.join(data['common']) or 'none')
                print('Newer candidates:', ', '.join(data['newer']) or 'none')
                for version, absent in missing.items():
                    print(version+' missing:', ', '.join(absent) or 'none')
            if args.dry_run:
                print('Simulation:', {k:v for k,v in data['simulation'].items() if k!='xml'})
            print('Update decision:', decision)
            print('No installation approval: kernel ABI, vendor and locks not fully validated.')
        return code
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,ET.ParseError,subprocess.SubprocessError) as e:
        if args.json:
            print(json.dumps({'error':str(e),'installation_approved':False}))
        else:
            print('Analysis aborted:',e,file=sys.stderr)
        return 3

if __name__ == '__main__':
    sys.exit(main())
