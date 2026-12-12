import tomllib

def load(path):
    with path.open('rb') as f:
        group = tomllib.load(f)['group']
    names = group['packages']
    if not isinstance(names, list) or not names or any(not isinstance(n,str) or not n or n.startswith('-') for n in names) or len(set(names)) != len(names):
        raise ValueError('Invalid package names')
    if group['architecture'] not in ('x86_64','aarch64','i586'):
        raise ValueError('Unsupported architecture')
    return group
