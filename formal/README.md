# Verification contract

Every adopted ISA or memory change needs a formal transition rule, stated assumptions and a checked preservation argument for the properties it affects. Keep unproved extensions labelled as proposals. Run `./verify` from the project directory with Python 3.9+ and Z3 (tested with 4.16.0). Set Z3 to an executable path if needed. A solver error, timeout, unknown answer or unexpected result fails the command.

## First theorem | Abstract heap safety

For every finite sequence of enabled atomic operations starting from the empty state in [memory.smt2](memory.smt2), every rooted or in-flight handle and every positive field of a live object denotes a live object. References inside objects strictly decrease in allocation rank. Once published, an object's fields never change and a reclaimed handle cannot become live again.

The model uses mathematical integers. Positive field values identify objects by a ghost allocation rank. Other field values stand for scalar payloads. Node IDs and ticket IDs are arbitrary integers. A ticket contains zero or a single handle. Allocation rank abstracts away node-local naming. No worker needs to compute this rank. The model ignores destinations for receipt, allowing any receiver to take a ticket. It says nothing about authorization or routing.

### Proof structure

[verify.py](verify.py) asks Z3 to find a violating witness at an arbitrary node, handle, ticket or field. Each case also checks that its assumptions are satisfiable. This checks consistency, not reachability of every satisfying state.

1. Initialization establishes the invariant without assumptions about the previous heap.
2. For each of publish, project, send, receive, release and collect, assume the invariant and operation preconditions. Negate the postcondition. UNSAT rules out a one-step counterexample.
3. By induction these facts cover arbitrary finite trace lengths. The step relation also preserves old fields, monotonically advances the fresh rank and forbids resurrection. Strictly decreasing positive ranks exclude cycles.

The collector takes an arbitrary keep set covering local roots and messages, closed under positive fields of retained live pairs. This is an explicit premise. Even retaining everything is legal. The theorem proves safety under that contract and makes no claim about reclaiming garbage promptly. Receipt atomically transfers a message root to a local root. A real protocol must justify this abstraction.

Two negative controls must produce SAT. Without message protection a sole in-flight reference can dangle. Without child protection a retained parent can point into reclaimed storage.

## Remaining obligations

| Area | Required result before claiming verification |
|---|---|
| Reference implementation | Show that each Python operation refines the abstract step, including tracing closure and node-local naming |
| ISA | Define sequential small-step semantics, trap order and a precise observation relation |
| Language | Prove compilation preserves results, errors and divergence |
| Dataflow | Prove schedule independence for terminating pure kernels, then handle speculation, traps and fairness |
| Distributed memory | Refine atomic delivery into a message protocol that preserves continuous retention under reordering |
| Progress | State delivery and fairness assumptions, then prove progress and eventual reclamation separately |
| Hardware | Establish instruction-level refinement, including finite identifier reuse and overflow |

The current trusted base includes the handwritten specification, the case split in the runner and Z3's answers. There is no independently checked proof certificate or end-to-end implementation proof.
