"""Verifica sau actualizeaza inventarul SHA-256 al fisierelor livrate."""
import argparse
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
IGNORED = {'.git', 'tmp', '__pycache__', '.venv', '.pytest_cache'}


def inventory():
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(ROOT.rglob('*')) if p.is_file()
            and p.name != 'MANIFEST.sha256' and not (set(p.relative_to(ROOT).parts) & IGNORED)
            and p.suffix not in {'.pyc', '.pyo', '.aux', '.log', '.toc', '.out'}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--actualizeaza', action='store_true')
    args = parser.parse_args()
    actual = inventory()
    path = ROOT/'unelte/MANIFEST.sha256'
    if args.actualizeaza:
        path.write_text(''.join(f'{digest}  {name}\n' for name, digest in actual.items()), encoding='utf-8')
        print(f'Manifest actualizat: {len(actual)} fisiere.')
        return 0
    expected = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        digest, name = line.split('  ', 1); expected[name] = digest
    problems = sorted(name for name in set(actual) | set(expected) if actual.get(name) != expected.get(name))
    for name in problems: print('DIFERENTA:', name)
    print(f'Manifest: {"FAIL" if problems else "PASS"}, {len(actual)} fisiere.')
    return 1 if problems else 0


if __name__ == '__main__': sys.exit(main())
