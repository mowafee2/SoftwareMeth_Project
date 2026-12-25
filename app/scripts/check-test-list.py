#!/usr/bin/env python3
"""Compare the test functions in the code with portfolio/test-cases.md. Exit 1 on any difference."""
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
files = [*root.glob('app/*/*/tests.py'), *root.glob('app/*/*/test_*.py')]
code = [name for f in files for name in re.findall(r'^    def (test_\w+)', f.read_text(encoding='utf-8'), re.M)]
text = (root / 'portfolio/test-cases.md').read_text(encoding='utf-8')
listed = set(re.findall(r'`(test_\w+)`', text))
problems = [f'not listed: {n}' for n in sorted(set(code) - listed)] + [f'listed but not in the code: {n}' for n in sorted(listed - set(code))]
if not text.count(f'{len(code)} automated tests'):
    problems.append(f'the document should say "{len(code)} automated tests"')
print('\n'.join(problems) or f'test list OK: {len(code)} tests, all listed')
sys.exit(bool(problems))
