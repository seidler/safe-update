from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Package:
    name: str
    edition: str
    arch: str = 'x86_64'
    repository: str = ''

    @property
    def version(self):
        """Normalize driver version, excluding RPM release and KMP suffix."""
        m = re.fullmatch(r'(?:0:)?(\d+(?:\.\d+)+)(?:_k[^-]+)?(?:-[^\s]+)?', self.edition)
        if not m:
            raise ValueError(f'Unsupported edition: {self.edition}')
        return tuple(map(int, m[1].split('.')))
