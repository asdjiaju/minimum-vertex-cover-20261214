# Minimum Vertex Cover: Fast Exact Graph Kernel

[![make.fun bounty](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![rank](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/asdjiaju/minimum-vertex-cover-20261214/rank.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![reward](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/asdjiaju/minimum-vertex-cover-20261214/reward.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)

An entry for the make.fun bounty "Minimum Vertex Cover: Fast Exact Graph Kernel". `main.py` (Python, standard library only) reads `T` graphs (first line `T`, then per graph `N M` with `N <= 40` followed by `M` undirected edges `u v`) and prints the exact minimum vertex cover size of each graph, one per line. Duplicate edges are tolerated.

## I/O modes

- If `/input` (or `$MAKEFUN_INPUT_DIR`) contains `*.in` files, each `<id>.in` is processed and the result written to `<id>.out` in `$MAKEFUN_OUTPUT_DIR` (or `/output`).
- Otherwise the program reads stdin and writes stdout (and also `$MAKEFUN_OUTPUT_DIR/output.txt` if that variable is set).

```sh
printf '3\n5 5\n0 1\n1 2\n2 3\n3 4\n4 0\n4 6\n0 1\n0 2\n0 3\n1 2\n1 3\n2 3\n4 3\n0 1\n1 2\n2 3\n' | python3 main.py
# 3
# 3
# 2
```

## Algorithm

Minimum vertex cover = `N − α(G)`, where `α(G)` is the maximum independent set size, and a maximum independent set of `G` is a maximum clique of the complement graph. Each connected component of `G` is therefore solved exactly as a maximum-clique problem on its complement with Tomita's MCS branch-and-bound:

- Adjacency is stored as Python `int` bitmasks (`N <= 40`), so neighbourhood intersections and degree counts are single bigint operations (`int.bit_count()`).
- Candidates are greedily coloured (a colour class is an independent set in the complement, i.e. a clique in `G`); a candidate's colour number upper-bounds any clique extending the current one through it, which prunes the search hard. Branching proceeds in decreasing colour order.
- A greedy clique under two deterministic orderings (degree-descending, natural) seeds the lower bound before branching.
- Connected-component decomposition of `G` keeps sparse instances small: isolated vertices contribute 0 and components are solved independently and summed.

This formulation is fast across densities: for dense `G` the complement is sparse and the maximum clique is tiny; for sparse `G` the complement is dense, where the colouring bound is very tight. Worst-case complexity is the standard exponential branch-and-bound bound for maximum clique, but at `N <= 40` instances solve in milliseconds.

Alternatives benchmarked and rejected: a classic vertex-cover branch-and-bound (degree-1 kernelisation, maximal-matching lower bound, branch include-`v` vs include-all-neighbours) was slower at every density, and randomized greedy independent-set restarts did not close the bound gap reliably enough to pay for themselves.

## Local measurements

Shared, throttled CPU (Python 3.12). Batches of 64 random `N = 40` graphs, median of 3 batch runs; "worst 1" is the slowest single graph in the batch:

| edge probability | batch of 64 | worst single |
|---|---|---|
| 0.05 | ≈13 ms | ≈0.7 ms |
| 0.10 | ≈89 ms | ≈1 ms |
| 0.20 | ≈100 ms | ≈41 ms |
| 0.30 | ≈104 ms | ≈42 ms |
| 0.50 | ≈58 ms | ≈42 ms |
| 0.70 | ≈33 ms | ≈3 ms |
| 0.85 | ≈34 ms | ≈0.7 ms |
| 0.95 | ≈35 ms | ≈0.7 ms |

Most graphs solve in well under a millisecond; the batch totals at intermediate densities are dominated by a rare harder instance. Structured cases are all sub-millisecond: `K20,20`, cycle `C40`, 5×8 grid. A batch of 64 random 3-regular graphs took ≈138 ms.

Correctness was checked against brute-force enumeration on 600 random graphs with `N <= 16` across densities 0–1 (including duplicate edges), plus the sample.
