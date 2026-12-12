# safe_bfs.py - shortest path that avoids the hazards given in the observation (15 lines)
from collections import deque
MOVES = {0: (0, -1), 1: (1, 0), 2: (0, 1), 3: (-1, 0)}
def reset(seed): pass
def act(obs):
    (x, y), (gx, gy), n = tuple(obs["position"]), tuple(obs["goal"]), obs["size"]
    bad = {tuple(h) for h in obs["hazards"]}
    q, seen = deque([((x, y), None)]), {(x, y)}
    while q:
        p, first = q.popleft()
        if p == (gx, gy): return first if first is not None else 0
        for a, (dx, dy) in MOVES.items():
            c = (p[0] + dx, p[1] + dy)
            if 0 <= c[0] < n and 0 <= c[1] < n and c not in bad and c not in seen:
                seen.add(c); q.append((c, a if first is None else first))
    return 0
