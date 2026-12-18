"""Check each induction case, reachability of its guard, and two mutations."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

model = Path(__file__).with_name('memory.smt2').read_text()
solver = os.getenv('Z3') or shutil.which('z3') or next(
    (str(p) for p in sorted(Path('/nix/store').glob('*-z3-*/bin/z3'))), None)
if not solver:
    sys.exit('Install Z3 or set Z3 to its executable path.')
print(subprocess.check_output([solver, '-version'], text=True).strip())


def check(op, violation, expected, messages=True, children=True):
    query = model + f'''
(assert (= op {op}))
(assert (= protectMessages {str(messages).lower()}))
(assert (= protectChildren {str(children).lower()}))
'''
    if violation:
        query += '(assert (not post))\n'
    result = subprocess.run([solver, '-in', '-smt2'], input=query + '(check-sat)\n',
                            text=True, capture_output=True, timeout=15)
    if result.returncode or result.stdout.strip() != expected or result.stderr:
        sys.exit(f'{op}: expected {expected}, got {result.stdout} {result.stderr}')


for operation in ('init', 'publish', 'project', 'send', 'receive', 'release', 'collect'):
    check(operation, False, 'sat')
    check(operation, True, 'unsat')
    print(operation, 'enabled SAT, violation UNSAT')
check('collect', True, 'sat', messages=False)
check('collect', True, 'sat', children=False)
print('Both weakened collectors admit counterexamples.')
