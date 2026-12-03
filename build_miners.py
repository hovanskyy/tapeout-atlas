#!/usr/bin/env python3
"""Builds miners-data.json: every circuit registered on the Proof-of-Design boards, who owns it, and each block's record history.

Everything is read from BNB Chain at one block, about 25 seconds in all:
  getMiner on the mining contract for every circuit id (task, size, depth, weight),
  ownerOf and netlist on the two circuit contracts.

What the page needs from it:
  miners   one entry per circuit, in the order they were minted: id, task, gates, mining weight, owner.
           Any netlist can be registered and mined on; only the top spot of a block is checked. So this list is
           "who burns transistors where", not a list of working designs.
  records  for each block, the circuits that compute the task and were cheaper than every one minted before them.
           "Computes the task" is tested here, by simulation against the block's champion: on every input for circuits
           with up to 16 inputs, on 4,096 random inputs for wider ones, and over the task's cycle count on random
           input sequences for clocked ones. The last record of every block costs exactly what its champion costs.

Usage: python3 build_miners.py   (writes miners-data.json; needs Python 3 only)"""
import hashlib, json, os, random, sys, time
import build_data as B

HERE = os.path.dirname(os.path.abspath(__file__))
words = lambda h: [int(h[k:k + 64], 16) for k in range(0, len(h), 64)] if h else []


def netlist(raw):
    """Hex of a netlist -> [(a, b)] with b = -1 for a latch, or None if it is not one."""
    els, p, n = [], 0, len(raw)
    while p < n:
        tag = raw[p:p + 2]
        if tag == '00' and p + 14 <= n: els.append((int(raw[p + 2:p + 8], 16), int(raw[p + 8:p + 14], 16))); p += 14
        elif tag == '01' and p + 8 <= n: els.append((int(raw[p + 2:p + 8], 16), -1)); p += 8
        else: return None
    return els


def stimuli(n_in, clocked, cycles, rng):
    """Test inputs as bit-vectors: one frame per clock cycle, one integer per input; bit k is that input in test k."""
    if not clocked:
        if n_in <= 16:                                   # every input combination at once
            n, ins = 1 << n_in, []
            for j in range(n_in):
                unit, pat = ((1 << (1 << j)) - 1) << (1 << j), 0
                for k in range(0, n, 1 << (j + 1)): pat |= unit << k
                ins.append(pat)
            return n, [ins]
        return 4096, [[rng.getrandbits(4096) for _ in range(n_in)]]
    n = 256 if n_in else 1
    return n, [[rng.getrandbits(n) for _ in range(n_in)] for _ in range(max(cycles, 1))]


def outputs(els, n_in, n_out, n, frames):
    """Simulate with the page's own rules (a latch shows last cycle's state). None if the netlist does not fit the task."""
    m = len(els)
    if m < n_out: return None
    mask, base = (1 << n) - 1, n_in + 2
    size = base + m
    if any(a >= size or b >= size for a, b in els): return None
    state, out = [0] * m, []
    for ins in frames:
        v = [0] * size; v[1] = mask
        v[2:2 + n_in] = ins
        for i, (a, b) in enumerate(els):
            if b < 0: v[base + i] = state[i]
        for i, (a, b) in enumerate(els):
            if b >= 0: v[base + i] = ~(v[a] & v[b]) & mask
        for i, (a, b) in enumerate(els):
            if b < 0: state[i] = v[a]
        out.append(tuple(v[size - n_out:]))
    return out


def build(log=None):
    say = log or (lambda *a: None)
    t0 = time.time()
    tasks = {t['id']: t for t in json.load(open(os.path.join(HERE, 'tasks.json'), encoding='utf-8'))['tasks']}
    block = int(B.rpc('eth_blockNumber', []), 16) - 3; B.BLOCK = hex(block)
    stamp = int(B.rpc('eth_getBlockByNumber', [B.BLOCK, False])['timestamp'], 16)
    raw = {}
    for key, (addr, P, label) in B.PROC.items():
        a = bytes.fromhex(addr[2:])
        miner = lambda i: (B.MINING, B.MINER + B.keccak256(a + i.to_bytes(32, 'big')).hex())
        live = lambda h: bool(h) and len(h) >= 1280 and int(h[64:128], 16) > 0          # word 1 is the circuit id; 0 means no record
        # ids are handed out in order; there is no counter to ask, so find the top with a coarse sweep first
        grid = list(range(1, 80001, 250))
        top = max([i for i, h in zip(grid, B.batches([miner(i) for i in grid], 400)) if live(h)] or [0]) + 750
        ids = list(range(1, top + 1))
        rows = [words(h) for h in B.batches([miner(i) for i in ids], 400) if live(h)]
        own = B.batches([(addr, B.OWNER + B.pad(w[1])) for w in rows], 1500)
        net = B.batches([(addr, B.SEL + B.pad(w[1])) for w in rows], 120)
        raw[key] = [dict(cid=w[1], task=w[2], g=w[3], d=w[5], A=w[6], since=w[8], reg='0x%040x' % w[10], top=w[15], weight=w[19],
                         cost=w[6] * max(w[5], 1) ** 3, own=('0x' + o[-40:]) if o else '0x%040x' % w[10],
                         net=h[128:128 + int(h[64:128], 16) * 2] if h else '') for w, o, h in zip(rows, own, net)]
        say(label, 'circuits', len(rows), '| %.1fs' % (time.time() - t0))
    wallets, index = [], {}
    def wid(addr):
        if addr not in index: index[addr] = len(wallets); wallets.append(addr)
        return index[addr]
    boards, total = {}, 0
    for key, rows in raw.items():
        rows.sort(key=lambda r: r['cid'])
        # when a circuit was minted is not stored; it cannot be later than the start of any circuit minted after it
        t = stamp
        for r in reversed(rows): t = r['when'] = min(t, r['since'])
        champion = {r['task']: r for r in rows if r['top']}
        other = {r['task']: r for k, v in raw.items() if k != key for r in v if r['top']}
        by = {}
        for r in rows: by.setdefault(r['task'], []).append(r)
        hist, ok = {}, {}
        for tid, task in tasks.items():
            spec = champion.get(tid) or other.get(tid)        # a vacant block: the same task's champion on the other processor
            want_els = spec and netlist(spec['net'])
            if not want_els: continue
            n, frames = stimuli(task['nIn'], task['kind'] == 'seq', task['cyc'], random.Random(tid))
            want, best, steps = outputs(want_els, task['nIn'], task['nOut'], n, frames), None, []
            for r in by.get(tid, []):
                if best is not None and r['cost'] >= best: continue        # a tie does not take the record
                h = hashlib.md5(r['net'].encode()).digest()
                if h not in ok:
                    els = netlist(r['net'])
                    ok[h] = els is not None and outputs(els, task['nIn'], task['nOut'], n, frames) == want
                if ok[h]: best = r['cost']; steps.append([r['cid'], r['when'], r['g'], r['d'], r['cost'], wid(r['reg'])])
            if steps: hist[tid] = steps
        boards[key] = dict(cid=[r['cid'] for r in rows], task=[r['task'] for r in rows], g=[r['g'] for r in rows],
                           w=[r['weight'] for r in rows], own=[wid(r['own']) for r in rows], hist=hist)
        total += sum(r['weight'] for r in rows)
        say(key, 'record steps', sum(len(s) for s in hist.values()), '| last record costs what the champion costs:',
            sum(1 for tid, s in hist.items() if tid in champion and s[-1][4] == champion[tid]['cost']), 'of', len(champion))
    say('block', block, '| wallets', len(wallets), '| total weight', total, '| %.1fs' % (time.time() - t0))
    return dict(meta=dict(block=block, time=time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime(stamp)), built=int(time.time()), totalWeight=total),
                wallets=wallets, boards=boards)


if __name__ == '__main__':
    out = build(lambda *a: print(*a, file=sys.stderr))
    path = os.path.join(HERE, 'miners-data.json')
    json.dump(out, open(path, 'w', encoding='utf-8'), separators=(',', ':'))
    print('written', os.path.getsize(path), 'bytes', file=sys.stderr)
