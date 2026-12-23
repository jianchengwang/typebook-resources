"""Index reviewed build-time extensions separately from portable user packages."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1] / 'apps'


def index():
    files = {}
    for folder in [ROOT / 'runtime', *sorted(ROOT.glob('*/runtime'))]:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix in {'.ts', '.vue', '.mjs', '.css'}:
                if path.is_symlink():
                    raise ValueError(path)
                files[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return json.dumps(files, sort_keys=True, indent=2) + '\n'


if __name__ == '__main__':
    target = ROOT / 'runtime.json'
    if sys.argv[1:] == ['--write']:
        target.write_text(index())
    if target.read_text() != index():
        sys.exit('Run python3 tools/app_runtime.py --write')
