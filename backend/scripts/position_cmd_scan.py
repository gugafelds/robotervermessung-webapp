"""
Read-only scan of motion.traj_position_cmd for corrupt samples from the controller websocket (see SESSION_NOTES
"Freeze-Ausnahme 11.11.2026": 21 trajectories with single corrupt commanded positions were found via SIDTW peaks).
Per segment, samples ordered by timestamp: k1 = distance of each sample from the straight line through its two direct
neighbours (mm; time-independent, the stream is irregularly timed). A corrupt sample leaves the path and comes back
(e.g. 8 mm in z in the middle of a linear segment). k1 alone also flags corners bridged by a gap in the stream (12.11.: 297 of
300 sampled hits > 1 mm; the sample lies on the path, only the chord across the gap cuts the corner), so a spike is counted only
where the sample is > 1 mm from both neighbours and the neighbours are closer to each other than half that distance (h = min jump).
The same test runs over runs of 1 to 3 samples (A = sample before, B = sample after the run; h = largest distance of a run sample
from the nearer of A and B), because a corrupt sample is sometimes followed by a half-value one (0, then 450 for 900 mm): both lie
on a line through the origin and give no k1.
Writes position_cmd_scan_1112.csv in the current folder (one row per segment). Usage: python3 backend/scripts/position_cmd_scan.py
"""
import csv

import numpy as np

import os
import sys
sys.path.insert(0, os.path.expanduser('~/robotervermessung-recorder/src/trajectory_generation'))  # stop_rule (read-only DB)
from trajectory_generation.db import stop_rule as sr

def metrics(P):
    """max k1, index of the max, samples with k1 > 0.5 mm, samples with k1 > 1 mm, flagged runs (overlapping, all w), largest h (mm), its first index"""
    if len(P) < 3:
        return np.nan, -1, 0, 0, 0, 0.0, -1
    a, b, m = P[:-2], P[2:], P[1:-1]
    ab = b - a
    L = np.linalg.norm(ab, axis=1)
    k1 = np.where(L > 1e-6, np.linalg.norm(np.cross(m - a, ab), axis=1) / np.maximum(L, 1e-6), np.linalg.norm(m - a, axis=1))
    best, ib, ns = 0.0, -1, 0
    for w in (1, 2, 3):  # run of w samples between A = P[i-1] and B = P[i+w]
        if len(P) < w + 2:
            break
        A, B = P[:-w - 1], P[w + 1:]
        h = np.max([np.minimum(np.linalg.norm(P[1 + j:len(P) - w + j] - A, axis=1),
                               np.linalg.norm(P[1 + j:len(P) - w + j] - B, axis=1)) for j in range(w)], axis=0)
        h = np.where((h > 1) & (np.linalg.norm(B - A, axis=1) < 0.5 * h), h, 0.0)
        ns += int((h > 0).sum())
        if h.max() > best:
            best, ib = float(h.max()), int(h.argmax()) + 1
    return k1.max(), int(k1.argmax()) + 1, int((k1 > 0.5).sum()), int((k1 > 1).sum()), ns, best, ib

def demo():
    t = np.linspace(0, 100, 200)[:, None] * np.array([[1.0, 0.5, 0.0]])
    assert metrics(t)[0] < 1e-9
    bad = t.copy()
    bad[100] += [0, 0, 5.0]
    k, i, _, n1, ns, hs, ih = metrics(bad)
    assert abs(k - 5.0) < 1e-9 and i == 100 and n1 == 1 and ns >= 1 and hs > 4.9 and 98 <= ih <= 100
    corner = np.array([[-2.0, 0, 0], [0, 0, 0], [0, 2.0, 0]])  # 90 deg corner, 2 mm steps: k1 1.41, no spike
    assert metrics(corner)[0] > 1 and metrics(corner)[4] == 0
    pair = t.copy() + [1000.0, 0, 900]
    pair[100], pair[101] = 0.0, pair[102] / 2  # zero, then half value: on a line through the origin, k1 small
    k, _, _, _, ns, hs, ih = metrics(pair)
    assert k < 5 and ns >= 1 and hs > 500 and 98 <= ih <= 101

if __name__ == '__main__':
    from pathlib import Path
    demo()
    out = Path.cwd() / 'position_cmd_scan_1112.csv'
    conn = sr._connect()
    conn.set_session(readonly=True, autocommit=False)  # named cursor needs a transaction
    cur = conn.cursor('scan')  # server-side cursor, streams the table
    cur.itersize = 200000
    cur.execute('SELECT seg_id, x_cmd, y_cmd, z_cmd FROM motion.traj_position_cmd ORDER BY seg_id, timestamp')
    n = 0
    with open(out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['seg_id', 'n', 'k1_max_mm', 'k1_argmax', 'n_over_0.5', 'n_over_1', 'n_spikes', 'spike_max_mm', 'spike_argmax'])
        seg, pts = None, []
        for s, x, y, z in cur:
            if s != seg:
                if seg is not None:
                    w.writerow([seg, len(pts), *(round(float(v), 4) for v in metrics(np.array(pts, float)))])
                    n += 1
                    if n % 20000 == 0:
                        print(n, 'segments', flush=True)
                seg, pts = s, []
            pts.append((x, y, z))
        if seg is not None:
            w.writerow([seg, len(pts), *(round(float(v), 4) for v in metrics(np.array(pts, float)))])
            n += 1
    print(n, 'segments ->', out)
