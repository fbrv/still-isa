from pathlib import Path
import unittest

from experiment import FORMS
from still import compile_source, run, verify


class StillTests(unittest.TestCase):
    def test_sums(self):
        for n in range(101):
            for form in FORMS.values():
                self.assertEqual(run(compile_source(form.format(n)))[0], sum(range(n+1)))

    def test_storage(self):
        for n in (10, 10000):
            _, tail = run(compile_source(FORMS['tail'].format(n)))
            _, ordinary = run(compile_source(FORMS['ordinary'].format(n)))
            self.assertEqual((tail['depth'], tail['peak_slots']), (0, 5))
            self.assertEqual(ordinary['depth'], n)
            self.assertGreaterEqual(ordinary['peak_slots'], n)

    def test_persistence(self):
        src = Path(__file__).with_name('examples') / 'share.st'
        (old, new), metrics = run(compile_source(src.read_text()))
        self.assertEqual((old, new), ((10, (20, 30)), (99, (20, 30))))
        self.assertIs(old[1], new[1])
        self.assertEqual(metrics['pairs'], 4)

    def test_shadowing_and_branch(self):
        src = '(def main () (let x 4 (let x (+ x 1) (if0 0 x (fst 0)))))'
        self.assertEqual(run(compile_source(src))[0], 5)

    def test_invalid_code(self):
        for code in [[('ret', 0)], [('add', 0, 1), ('ret', 0)],
                     [('go', 'main', 0)], [('lit', 0)], [('go', 'missing')],
                     [('go', 'main'), ('go', 'main')]]:
            with self.assertRaises(ValueError):
                verify({'main': (0, code)})

    def test_errors(self):
        with self.assertRaises(TypeError):
            run(compile_source('(def main () (+ 1 (pair 2 3)))'))
        with self.assertRaises(RuntimeError):
            run(compile_source('(def main () (main))'), 100)
        with self.assertRaises(ValueError):
            compile_source('(def main () x)')
