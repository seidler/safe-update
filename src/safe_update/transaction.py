"""Conservative simulation. No lock bypass and no installation approval."""
import re
from .selection import choices_for
import xml.etree.ElementTree as ET
from .backends.zypper import run

def plan(names, available, version):
    """Require unambiguous exact editions and repositories; never guess."""
    selected = []
    for name in names:
        choices = choices_for(name, available, version)
        if len(choices) != 1:
            raise ValueError(f'{name}: {len(choices)} candidate records; exact selection ambiguous')
        p = choices.pop()
        if not re.fullmatch(r'[A-Za-z0-9_.+-]+', p.name) or not re.fullmatch(r'[A-Za-z0-9_.:+~-]+', p.edition):
            raise ValueError('Unsafe package specification')
        selected.append(p)
    return selected

def validate(xml, selected):
    """Accept only recognized upgrade records matching the exact plan.

    Unknown XML structures are deliberately rejected. Even a match is not
    approval: ABI, vendor and repository identity require further checks.
    """
    root = ET.fromstring(xml)
    if any(m.get('type') in ('error','warning') for m in root.iter('message')):
        return False
    summaries = root.findall('.//install-summary')
    if len(summaries) != 1:
        return False
    summary = summaries[0]
    if any(c.tag != 'to-upgrade' for c in summary):
        return False
    upgrades = summary.findall('to-upgrade')
    if len(upgrades) != 1 or any(c.tag != 'solvable' for c in upgrades[0]):
        return False
    expected = sorted((p.name,p.edition,p.arch,p.repository) for p in selected)
    actual = sorted(tuple(n.get(k,'') for k in ('name','edition','arch','repository')) for n in upgrades[0])
    return actual == expected

def simulate(selected):
    # Keep real locks intact. A solver refusal is a safe outcome.
    args = ['zypper','--non-interactive','--no-refresh','--xmlout','install','--dry-run','--no-recommends']
    args += [f'{p.name}.{p.arch}={p.edition}' for p in selected]
    xml = run(args)
    matched = validate(xml, selected)
    reasons = []
    if not matched:
        root = ET.fromstring(xml)
        reasons = [''.join(m.itertext()).strip() for m in root.iter('message')
                   if m.get('type') in ('error', 'warning')]
        actual = {tuple(n.get(k, '') for k in ('name','edition','arch','repository'))
                  for n in root.findall('.//install-summary/to-upgrade/solvable')}
        expected = {(p.name,p.edition,p.arch,p.repository) for p in selected}
        for label, rows in [('Missing upgrade', expected-actual), ('Unexpected upgrade', actual-expected)]:
            reasons.extend(label + ': ' + ' '.join(row) for row in sorted(rows))
        for section in root.findall('.//install-summary/*'):
            if section.tag != 'to-upgrade':
                reasons.append(section.tag + ': ' + ', '.join(n.get('name','?') for n in section))
        if not reasons:
            reasons.append('Unrecognized or duplicate solver records')
    return {'exact_plan_match': matched, 'xml': xml, 'reasons': reasons,
            'installation_approved': False}
