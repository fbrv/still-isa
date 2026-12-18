import unittest
from memory import Memory


class MemoryTests(unittest.TestCase):
    def test_cross_node_sharing(self):
        m = Memory()
        tail = m.publish('A', 20, 30)
        old = m.publish('A', 10, tail)
        m.release('A', tail)
        m.send('A', 'B', 1, old)
        m.send('A', 'C', 2, old)
        m.release('A', old)
        m.collect()
        self.assertEqual(set(m.heap), {old, tail})
        m.receive(2)
        new = m.publish('C', 99, m.project('C', old, 1))
        m.release('C', old)
        m.release('C', tail)
        m.collect()
        m.receive(1)
        self.assertEqual(m.project('B', old, 0), 10)
        self.assertEqual(m.project('C', new, 0), 99)
        m.release('B', old)
        m.collect()
        self.assertEqual(set(m.heap), {tail, new})
        m.release('C', new)
        m.collect()
        self.assertFalse(m.heap)

    def test_no_access_before_delivery(self):
        m = Memory()
        ref = m.publish('A', 1, 2)
        m.send('A', 'B', 1, ref)
        with self.assertRaises(ValueError):
            m.project('B', ref, 0)

    def test_no_stale_reuse(self):
        m = Memory()
        ref = m.publish('A', 1, 2)
        m.release('A', ref)
        m.collect()
        self.assertNotEqual(ref, m.publish('A', 3, 4))
        with self.assertRaises(ValueError):
            m.publish('A', ref, 0)
