# TapeOut Atlas

The whole [TapeOut](https://tapeout.net) Proof-of-Design board drawn as one chip.

Every block is a task. Inside it is the cheapest circuit anyone has submitted for that task,
read gate for gate from BNB Chain and simulated in your browser: inputs change every couple of
seconds and the signal ripples through the NAND gates from left to right.

## What it shows

- **267 tasks on two processors** (TapeOut and Behemoth), 533 circuits and about 20,000 gates and latches.
- **Who holds what.** Each block has one champion: the wallet that owns the cheapest circuit.
  The Owners view recolours the map by wallet, and the leaderboard lights up everything one wallet holds.
- **What a block is worth.** Mining weight, BEM earned a day, how long the champion has held it,
  and the cost a challenger has to beat (area × depth³).
- **Latest takeovers**, most recent first.
- **Searched to the floor.** A mark on blocks where an exhaustive solver run found no cheaper
  circuit within its search model. It is a search result, not a proof of optimality.

## Run it

Needs Python 3, nothing else.

```
python3 tools/preview.py
```

Then open http://127.0.0.1:8000. `index.html` is a page fragment, so open it through this script
rather than directly from disk.

## Refresh the data

`atlas-data.json` is a snapshot of one block of BNB Chain. To rebuild it from the chain:

```
python3 build_data.py 8.57
```

The argument is the BEM price in USD, used only for the dollar figure next to daily earnings.

## Where the data comes from

| What | Source |
|---|---|
| Circuits (netlists) | `netlist(uint256)` on the TapeOut and Behemoth circuit contracts |
| Current owners | `ownerOf(uint256)` on the same contracts |
| The board: who holds which task, cost, depth | public mirror [ddgsdde/tap](https://github.com/ddgsdde/tap) |
| Task list, total mining weight | tapeout.net |

Earnings are an estimate: block weight divided by total verified weight, times 7,200 BEM mined a day.

## Files

- `index.html` — the page: layout, the circuit simulator and the canvas renderer, no dependencies.
- `atlas-data.json` — the snapshot the page loads.
- `build_data.py` — rebuilds the snapshot from the chain.
- `tools/preview.py` — local server.

This is an independent community project and is not affiliated with the TapeOut team.
