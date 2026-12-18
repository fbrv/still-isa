import unittest
from scaling import costs


class ScalingTests(unittest.TestCase):
    def test_serial(self):
        self.assertEqual(costs(16, 1, 32), dict(chain=16, map=16, reduce=15, messages=0))

    def test_four_workers(self):
        # Three local adds, then two rounds of transfer and addition.
        self.assertEqual(costs(16, 4, 2), dict(chain=16, map=4, reduce=9, messages=3))

    def test_growing_input(self):
        for p in (1, 2, 4, 8, 16):
            self.assertEqual(costs(1024*p, p, 32)['map'], 1024)

    def test_invalid_partition(self):
        for args in [(8, 0, 0), (12, 3, 0), (5, 4, 0), (4, 8, 0), (4, 2, -1)]:
            with self.assertRaises(ValueError):
                costs(*args)
