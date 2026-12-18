# Still v1 proposal | Pure blocks and immutable memory

The architectural outcome of a program is its returned value, a deterministic trap, or divergence. The initial target is a closed computation over immutable inputs. A host supplies a snapshot and consumes the output. Clocks, entropy, mutable files and network reads stay outside the pure core.

## Instructions as equations

Keep the v0 symbolic instruction vocabulary. Give each invocation its own single-assignment slots. A block is a finite directed acyclic graph of equations and a terminator. Recursion creates new graphs dynamically. The numbers below are local names. The destination is implicit in instruction order.

```text
fork/1                     ; %0 is an integer input
  %1 = call f 0
  %2 = call g 0
  %3 = add 1 2
       ret 3
```

Both calls can be issued when slot 0 is ready. A call connects the callee's return to a fresh caller slot. The add fires when both results arrive. No architectural spawn, lock or wait instruction is necessary. The scheduler can execute the entire block locally or split off an expensive call.

- lit, add and sub produce mathematical integers. pair constructs a fully initialized pair. fst and snd project one field.
- go transfers arguments and inherits the return destination. brz does the same for exactly one selected successor. ret supplies a result to the return destination.
- Preserve v0 strict semantics. Start parallel execution with terminating, trap-free kernels. In the general case all earlier instructions must succeed before committing a terminator, including unused expressions. Report a trap only after all earlier expressions succeed in source evaluation order. If an earlier expression diverges, a later trap cannot overtake it. Speculation needs a resource budget and fair progress for earlier work.

## Three distinct kinds of names

| Name | Meaning | Lifetime |
|---|---|---|
| Invocation and slot | A result that may still be pending | Until its consumers have received it |
| Opaque object handle | A completed immutable value | While reachable |
| Physical location | Storage for one replica | Until safely moved or reclaimed |

A pending slot is scheduler state. It cannot be stored inside a pair. A program cannot cast a handle to an integer or observe sharing. Two structurally equal values can have different handles. A node-local monotonic serial plus owner identifies an object in the model. A deployment with restarts needs unique owner incarnations or equivalent protection against stale references.

## Memory contract

Use a partial map H from handles to pairs of integers or handles. Small integers may travel inline. Ignore physical placement in the specification.

1. Construction takes ready operands. Choose a fresh h and extend H with h ↦ (x,y). No live entry may change. Children already exist, so heap edges point to older objects.
2. Publication makes the entire initialized object available. Receipt of a ready handle guarantees that projection can retrieve its original fields, possibly after a fetch. A replica may be installed only from complete data. Unrelated publications need no common order.
3. A projection reads one field. Updating a nested value constructs a new root and copies only the path to the changed field. Old roots continue to denote old versions.
4. Reclamation may remove entries outside the transitive closure of live roots. Include active and suspended frames, pending task inputs, retained outputs and messages in transit. Root handoff must never leave a gap.

For arrays, first experiment with fixed-size immutable chunks under a branching tree. Compare read depth, bytes copied per edit and remote fetches with flat immutable arrays before adding specialized instructions.

## Example handoff

A publishes a tail (20,30) and a root (10,tail). A sends the root to B and C, then releases its local roots. C receives first and constructs (99,tail). B's undelivered message keeps the old root alive. After B finishes, the old root can disappear. The shared tail survives until C releases the new root.

[memory.py](memory.py) models this contract with atomic operations and a global reachability scan. A node retains a set of direct handles and releases each after its last local use. [Tests](test_memory.py) exercise out-of-order delivery and collection. This is a separate reference model, independent of the v0 interpreter. Its global scan would defeat the scaling goal if used as the distributed runtime.

## First distributed experiment

Use reliable delivery and no worker failures initially. Try keeping a sender pin until the receiver has established an independent owner-tracked pin and acknowledged receipt. Include remote child edges in the retention protocol. Delay acknowledgments and reorder deliveries. Compare every projection against the reference model and check that all storage is eventually reclaimed after all roots disappear and messages drain. Measure messages per shared handle and owner load under fan-out. A popular object's owner could become the primary bottleneck. Compare copying small values with retaining remote references.
