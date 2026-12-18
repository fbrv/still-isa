# Can Still scale without a global barrier?

**Hypothesis.** Pure computation over immutable inputs can run across independent workers with coordination confined to dependency edges. Throughput should grow with worker count when work, memory and bandwidth grow together and each worker communicates with a bounded set of peers.

## Proposed execution contract

Consider ( + (f x) (g x) ). Give f and g the same immutable input. Each sends its result to one input port of the addition. A worker that receives one operand can run unrelated tasks until the second arrives. Only the addition needs both. An unrelated slow worker never participates in this join.

- Each dynamic invocation has a unique identity, for example a root request ID followed by a path of call sites. A result name combines this identity with a slot. Repeated loop iterations must remain distinct. A compact implementation needs a safe rule for recycling IDs.
- Each result has one logical producer. The producer publishes a fully initialized value. Receivers must observe its initialized contents before use. A single local owner handles incoming messages for a given join and schedules it once. This assumes reliable, exactly-once delivery for the first prototype.
- Each worker owns its ready queue and pending joins. A single event loop can serialize arrivals locally. Readiness bits, queues, buffer credits and reclamation metadata are mutable implementation state. This design makes no formal lock-free progress guarantee.
- Branches activate only the chosen successor. The current language evaluates arguments left to right. Begin with total, pure integer kernels. Extending parallel evaluation to traps or divergence requires preserving observable evaluation order.
- Keep short arithmetic chains local. Send coarse tasks such as a chunk of a reduction. Passing an immutable handle is cheap only when the receiver can obtain its data cheaply.

## Cost experiment

Run `python3 scaling.py`. Each row of [scaling.csv](scaling.csv) compares three distinct workloads. Inputs are already evenly partitioned for map and reduction. A local operation costs one time unit. Each remote partial sum takes L units to arrive. Disjoint links run concurrently. P is a power of two dividing N.

| Workload | Completion time | Why |
|---|---|---|
| Chain of N dependent operations on one worker | N | Each operation needs the previous answer |
| Map N items with local outputs | N/P | No result collection |
| Sum N integers into one result | N/P − 1 + (L + 1) log₂ P | Local sums followed by a binary tree of joins |

The tree sends P − 1 messages in total. Only log₂ P transfers lie along the longest path. The formula assumes balanced arrivals. Tree levels describe dependencies and impose no explicit barrier. The reduction uses associative addition over mathematical integers. Arbitrary recursive functions cannot be rearranged this way.

For N = 65,536 and L = 32, the fastest tested tree uses 1,024 workers and takes 393 units. Doubling to 2,048 saves 32 local additions along the critical path but adds a transfer and addition costing 33. A scheduler allowed to leave workers idle could keep the faster plan.

For N = 1,024 P, map time stays at 1,024 units. Reduction time grows by L + 1 on every doubling. Report throughput for independent requests separately from latency for one answer.

These are analytical predictions, independent of the interpreter. They exclude startup, skew, bandwidth contention, scheduling, failures, and garbage collection. The work and span lower bound T ≥ max(W/P, S) uses total work W and longest dependency path S. See [CMU's discussion of parallel scheduling](https://csd.cmu.edu/sites/default/files/phd-thesis/CMU-CS-24-141.pdf). For a practical example of lifetime coordination see [Ray's distributed reference counting](https://docs.ray.io/en/latest/ray-core/scheduling/memory-management.html).

## Next falsifiable test

Build a discrete-event simulator with bounded inboxes, variable link delays and per-worker queues. Compare results with the sequential interpreter under randomized message order. Delay one leaf and check that unrelated subtrees still finish. Measure peak pending joins, messages, bytes and time stalled on full buffers. Repeat with shared inputs and slow consumers to expose hot spots. A deadlock or dependence on a global readiness scan would invalidate the proposed local scheduling protocol.
