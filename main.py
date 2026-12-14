#!/usr/bin/env python3
"""Minimum Vertex Cover: Fast Exact Graph Kernel.

Input:  first line T (1 <= T <= 64). Each graph: a line "N M"
        (1 <= N <= 40) followed by M lines "u v" (undirected edges,
        0-indexed vertices; duplicate edges are tolerated).
Output: the exact minimum vertex cover size of each graph, one per line.

Dual I/O mode:
  * If the input directory (/input, or $MAKEFUN_INPUT_DIR) contains *.in
    files, each <id>.in is processed and written to <id>.out in the output
    directory ($MAKEFUN_OUTPUT_DIR, or /output).
  * Otherwise stdin is read and the result is written to stdout (and, if
    $MAKEFUN_OUTPUT_DIR is set, also to $MAKEFUN_OUTPUT_DIR/output.txt).

Algorithm (Python standard library only):
  Minimum vertex cover = N - (maximum independent set), and a maximum
  independent set of G is a maximum clique of the complement graph. So each
  connected component of G is solved exactly as a maximum-clique problem on
  its complement with Tomita's MCS branch-and-bound:

  * Adjacency is stored as Python int bitmasks (N <= 40 fits easily), so
    neighbourhood intersections and degree counts are single bigint ops
    (int.bit_count()).
  * Candidates are greedily coloured (colour class = independent set in the
    complement = clique in G); the colour number of a candidate is an upper
    bound on any clique extending the current one through it, which prunes
    the search hard. Candidates are branched on in decreasing colour order.
  * A greedy clique (degree-descending and natural orderings) seeds the
    lower bound before branching.
  * Connected-component decomposition of G keeps sparse instances small:
    isolated vertices contribute 0, and components are solved independently
    and summed.

  This formulation is fast across densities: for dense G the complement is
  sparse and the maximum clique is tiny; for sparse G the complement is
  dense, where the colouring bound is very tight. Worst-case complexity is
  the usual exponential branch-and-bound bound for maximum clique, but at
  N <= 40 random and structured instances solve in well under a millisecond
  to a few tens of milliseconds each (see README for measurements).
"""

import glob
import os
import sys

sys.setrecursionlimit(10000)


def max_clique_size(adj, verts):
    """Exact maximum clique size (Tomita MCS branch-and-bound).

    adj: list of int bitmasks of neighbours (no self-loops), indexed by
         vertex id. verts: vertex ids of the (sub)graph to solve.
    """
    if not verts:
        return 0

    vset = 0
    for v in verts:
        vset |= 1 << v
    deg = {v: (adj[v] & vset).bit_count() for v in verts}
    order_deg = sorted(verts, key=lambda v: -deg[v])

    # Greedy clique lower bound, two deterministic orderings.
    best = 0
    for ordering in (order_deg, verts):
        cand = vset
        size = 0
        for v in ordering:
            if (cand >> v) & 1:
                size += 1
                cand &= adj[v]
                if not cand:
                    break
        if size > best:
            best = size
    if best == len(verts):
        return best

    def color_sort(P):
        """Greedy colouring of candidate list P.

        Returns (order, colors) with order sorted by colour number
        ascending; colors[i] bounds any clique using order[i] together
        with earlier candidates. Colour classes are independent sets.
        """
        order = []
        colors = []
        uncolored = P
        color = 0
        while uncolored:
            color += 1
            rest = []
            forbidden = 0  # neighbours of this colour class (plus members)
            for v in uncolored:
                if not (forbidden >> v) & 1:
                    order.append(v)
                    colors.append(color)
                    forbidden |= adj[v] | (1 << v)
                else:
                    rest.append(v)
            uncolored = rest
        return order, colors

    def expand(P, depth):
        nonlocal best
        order, colors = color_sort(P)
        for i in range(len(order) - 1, -1, -1):
            if depth + colors[i] <= best:
                return
            v = order[i]
            av = adj[v]
            new_p = [u for u in order[:i] if (av >> u) & 1]
            if new_p:
                expand(new_p, depth + 1)
            elif depth + 1 > best:
                best = depth + 1
            # v is dropped implicitly: later iterations only use order[:i]

    expand(order_deg, 0)
    return best


def min_vertex_cover(n, edges):
    """Exact minimum vertex cover size of one graph."""
    if n <= 0:
        return 0
    adj = [0] * n
    for u, v in edges:
        if u != v and 0 <= u < n and 0 <= v < n:
            adj[u] |= 1 << v
            adj[v] |= 1 << u

    seen = [False] * n
    total = 0
    for s in range(n):
        if seen[s]:
            continue
        # Connected component of s (iterative DFS over bitmasks).
        comp = []
        stack = [s]
        seen[s] = True
        while stack:
            x = stack.pop()
            comp.append(x)
            nb = adj[x]
            while nb:
                lsb = nb & -nb
                y = lsb.bit_length() - 1
                nb &= ~lsb
                if not seen[y]:
                    seen[y] = True
                    stack.append(y)
        if len(comp) == 1:
            continue  # isolated vertex: cover contribution 0
        # Complement adjacency within the component:
        # max independent set of G == max clique of complement.
        comp_mask = 0
        for v in comp:
            comp_mask |= 1 << v
        comp_adj = [0] * n
        for v in comp:
            comp_adj[v] = comp_mask & ~adj[v] & ~(1 << v)
        alpha = max_clique_size(comp_adj, comp)
        total += len(comp) - alpha
    return total


def solve_bytes(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    t = nums[0]
    idx = 1
    out = []
    for _ in range(t):
        if idx >= len(nums):
            break
        n = nums[idx]
        m = nums[idx + 1] if idx + 1 < len(nums) else 0
        idx += 2
        edges = []
        for _ in range(m):
            if idx + 1 >= len(nums):
                idx = len(nums)
                break
            edges.append((nums[idx], nums[idx + 1]))
            idx += 2
        out.append(str(min_vertex_cover(n, edges)))
    if not out:
        return b""
    return ("\n".join(out) + "\n").encode()


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    try:
        files = sorted(glob.glob(os.path.join(input_dir, "*.in")))
    except Exception:
        files = []

    if files:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        os.makedirs(out_dir, exist_ok=True)
        for path in files:
            with open(path, "rb") as f:
                data = f.read()
            base = os.path.basename(path)
            out_name = base[:-3] + ".out" if base.endswith(".in") else base + ".out"
            with open(os.path.join(out_dir, out_name), "wb") as f:
                f.write(solve_bytes(data))
    else:
        result = solve_bytes(sys.stdin.buffer.read())
        sys.stdout.buffer.write(result)
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
        if out_dir:
            try:
                os.makedirs(out_dir, exist_ok=True)
                with open(os.path.join(out_dir, "output.txt"), "wb") as f:
                    f.write(result)
            except Exception:
                pass  # stdout remains the primary channel in pipe mode


if __name__ == "__main__":
    main()
