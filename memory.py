"""Abstract memory oracle for Still. Each public operation is one atomic step."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Ref:
    owner: str
    serial: int


class Memory:
    def __init__(self):
        self.heap = {}
        self.roots = {}
        self.transit = {}
        self.next_serial = {}

    def _local(self, node, value):
        if type(value) is not int and value not in self.roots.get(node, set()):
            raise ValueError('expected integer or locally rooted handle')

    def publish(self, node, left, right):
        for value in (left, right):
            self._local(node, value)
        serial = self.next_serial.get(node, 0)
        self.next_serial[node] = serial + 1
        ref = Ref(node, serial)
        self.heap[ref] = (left, right)
        self.roots.setdefault(node, set()).add(ref)
        return ref

    def project(self, node, ref, index):
        self._local(node, ref)
        if not isinstance(ref, Ref) or index not in (0, 1):
            raise ValueError('expected pair and field 0 or 1')
        value = self.heap[ref][index]
        if isinstance(value, Ref):
            self.roots[node].add(value)
        return value

    def send(self, node, target, ticket, ref):
        self._local(node, ref)
        if ticket in self.transit or not isinstance(ref, Ref):
            raise ValueError('expected unused ticket and pair handle')
        self.transit[ticket] = (target, ref)

    def receive(self, ticket):
        target, ref = self.transit.pop(ticket)
        self.roots.setdefault(target, set()).add(ref)
        return ref

    def release(self, node, ref):
        """Caller has no remaining direct uses on this node."""
        self.roots[node].remove(ref)

    def collect(self):
        pending = [r for roots in self.roots.values() for r in roots]
        pending.extend(r for _, r in self.transit.values())
        live = set()
        while pending:
            ref = pending.pop()
            if ref not in live:
                live.add(ref)
                pending.extend(v for v in self.heap[ref] if isinstance(v, Ref))
        for ref in self.heap.keys() - live:
            del self.heap[ref]
