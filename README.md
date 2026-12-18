# Still | An immutable instruction set and a small functional language

**Can we give every computed value a permanent meaning while running recursive programs in bounded storage?** Start with a contract that a compiler can rely on. Every value name has exactly one definition within its dynamic block invocation. No instruction can modify a pair. A machine may reclaim storage once no future observation can distinguish reuse from fresh allocation.

This is an executable research sketch. The ISA is symbolic. There is no binary encoding, hardware implementation or claim of novelty yet.

## Formal verification

Formal verification is required for adopted architecture changes. Run `./verify` with Python and Z3. The [proof scope and open obligations](formal/README.md) distinguish the verified abstract heap safety properties from the proposed ISA and unverified implementations.

## Try it

Run from this directory with Python 3.9 or newer. No dependencies.

```sh
python3 still.py examples/sum.st --dump
python3 still.py examples/share.st
python3 -m unittest -v
python3 experiment.py
```

## Follow one loop

```lisp
(def sum (n acc)
  (if0 n acc (sum (- n 1) (+ acc n))))
(def main () (sum 1000 0))
```

The compiler translates the recursive case to this block. Bare operand numbers denote slots except the literal payload.

```text
@3/2
  %2 = lit 1
  %3 = sub 0 2
  %4 = add 1 0
  go sum 3 4
```

For inputs 3 and 0 the five slots hold 3, 0, 1, 2, 3. The transfer passes 2 and 3 into a fresh invocation of sum. Both arithmetic instructions see the original n. A physical implementation can recycle slots after reading the outgoing arguments. A transfer that swaps two arguments must preserve parallel assignment semantics.

## ISA v0

A program is a finite map from labels to blocks. Execution starts at main/0. Each block declares its parameter count k. Instruction i, counting from zero, implicitly binds slot k+i unless it terminates the block. Every operand references an earlier slot or a parameter in this invocation. The verifier checks references, arities, targets and a single final terminator per block.

| Instruction | Meaning |
|---|---|
| lit N | Produce a signed mathematical integer |
| add x y, sub x y | Integer addition or subtraction |
| pair x y | Construct an immutable ordered pair of values |
| fst p, snd p | Project the first or second field |
| call f args… | Suspend this invocation and bind the eventual returned value |
| go f args… | Tail transfer with a fresh parameter frame |
| brz x t f args… | Tail transfer to t for integer zero, otherwise f, with the same argument list |
| ret x | Resume the caller with x, or yield the final result |

The machine state contains a code position, current frame and stack of suspended callers. A frame grows by appending results. Values form an acyclic graph because construction only refers to existing values. There are no addresses, pointer comparisons, stores, external effects or observable allocation counts in the language. Type mismatches trap. Divergence is possible. The interpreter's step limit is a host safeguard.

**Invariant.** A step preserves every previously defined value that remains accessible. Arithmetic and projections only read. Pair construction adds a node with fixed edges. Transfers copy references into fresh bindings. Return appends one binding to the suspended frame. Induction over steps gives stability of all reachable values. This argument assumes correct storage reclamation. It does not provide historical snapshots of discarded frames.

## Language v0

Expressions are decimal integers, lexical variables, (let name value body), (+ x y), (- x y), (pair x y), (fst p), (snd p), (if0 test yes no), and direct calls (f args…). Top-level definitions use (def f (params…) body). Semicolon comments run to end of line.

Evaluation is strict and left to right. Only the selected branch executes. The compiler aliases let bindings to slots, passes all in-scope variables to branch blocks and emits go for tail calls. Conditionals currently require tail position, including the body of a tail-position let. A helper function can return a conditional result. Functions are first-order and mutually recursive. Zero can serve as a list terminator when a separate length is known. There is no general pattern matching yet.

## Experiment 1 | Lifetime of bindings

[Recorded measurements](results.csv) compare two ways to sum 1 through n. Both are checked against n(n+1)/2.

| n | Form | Instructions | Total bindings | Peak frame slots | Suspended callers at peak depth |
|---:|---|---:|---:|---:|---:|
| 100 | Tail | 505 | 706 | 5 | 0 |
| 100 | Ordinary | 605 | 604 | 302 | 100 |
| 10000 | Tail | 50005 | 70006 | 5 | 0 |
| 10000 | Ordinary | 60005 | 60004 | 30002 | 10000 |

Bindings count parameters and results, including returned call results. Peak slots count the current frame and all suspended frames at instruction boundaries, retaining dead slots until a frame exits. The model excludes transfer scratch space, pair storage, integer width, metadata and host allocation overhead. Each ordinary recursive step saves three slots for the pending addition. The tail version produces more bindings but keeps only one frame. This isolates the effect of tail transfer and frame retention. Conventional machines can also optimize tail calls.

A separate test runs [share.st](examples/share.st). Replacing the first field of (10, (20, 30)) keeps both versions available. The test checks host object identity for the shared suffix. Pair allocation count alone cannot establish peak live heap size.

## Next experiments, in order

1. **Measure the heap.** Build lists of length n, repeatedly replace the head, and vary how many versions escape. Count distinct reachable pair nodes from live slots at every instruction boundary. For k retained versions of a nonempty list with a common suffix, predict n−1+k payload nodes, excluding the version index. Compare full-frame roots with last-use analysis. A growing live set with one retained version would expose accidental retention.
2. **Make the language higher-order.** Add a code label plus immutable environment for closures and an indirect tail call. Test a returned closure that captures an old version after its creator returns. Compare with a direct source evaluator on generated terminating programs.
3. **Test the ISA choice.** Lower identical programs to Still and a conventional register machine with the same pair representation, integer width, tail-call support and memory budget. Measure instruction bytes, data traffic, maximum live words and transfer copies. Specify overflow and handle representation before comparing. If implicit destinations save fewer bytes than block arguments cost, reconsider the encoding.
4. **Prototype hardware only after measurement.** Try a bounded frame store and parallel argument moves. Differentially test traces against the interpreter, including swaps, aliasing and exhaustion. Use the sequential interpreter as an oracle for a distributed execution model.

## Reading and distinctions

- [MIT tagged-token dataflow architecture](https://publications.csail.mit.edu/lcs/pubs/pdf/MIT-LCS-TR-332.pdf) explores distinguishing dynamic instances of computations. Still uses a sequential control stack and implicit invocation identity.
- [Making Data Structures Persistent](https://www.cs.cmu.edu/~sleator/papers/making-data-structures-persistent.pdf) motivates the separate question of access to old versions. Still keeps old roots available when the program retains them.
- [The Spineless Tagless G-machine](https://www.microsoft.com/en-us/research/wp-content/uploads/1992/04/spineless-tagless-gmachine.pdf) provides a comparison for higher-order lazy execution. Strict evaluation keeps thunk updates out of the first experiment.

## Experiment 2 | Horizontal scaling

[Local synchronization and horizontal scaling](scaling.md) proposes a distributed execution model and compares three idealized workloads. Run `python3 scaling.py` to reproduce [the cost estimates](scaling.csv).

## Proposed architecture

[Pure blocks and immutable memory](architecture.md) defines the proposed execution and memory contract and links to the executable memory model.
