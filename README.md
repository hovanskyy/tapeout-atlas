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
- **Your own inputs.** Click a block's input lamps, or type numbers where the block reads as arithmetic
  (13 × 17 on the 8×8 multiplier), and watch the champion's circuit compute the answer. Clocked circuits can be
  stepped one tick at a time. A reading such as "A × B" is never taken from the task's name: it is offered only
  when the circuit itself agrees with it on every test input.
- **Picture and clip.** "Picture & clip" next to a block's name makes a card of that block, or of the whole
  board with a wallet's blocks lit: a caption, the numbers, what the circuit is computing, and the site's address.
  It saves as a 1920×1260 PNG or as a 6–8 second MP4 recorded in the browser; on phones it can go straight to the
  share sheet. Nothing is uploaded anywhere.
- **One map for everyone.** The chip has a single shape and tiling: a block sits in the same place on a wide monitor,
  on a phone and on the cards. The map is scaled to fit the screen, never rearranged.
- **Latest takeovers**, most recent first.
- **English and Chinese.** A switch in the top bar; a browser set to Chinese starts in Chinese. The Chinese task names
  are the protocol's own, as published by tapeout.net, and the interface terms follow tapeout.net's Chinese interface.
- **Search marks.** A corner flag on blocks where an exhaustive solver run found no cheaper circuit.
  A gold flag means proven optimal at any depth. What exactly was searched for each task is in `proofs.json`.
- **Vacant blocks**, hatched: tasks nobody holds on that processor, with what they would pay.

## Links

The address bar always describes what is on screen, so any view can be shared by copying it,
or with the Copy link button next to the block's name.

| Link | Opens |
|---|---|
| `/#061` | block 61; the camera flies to it |
| `/#behemoth/061` | the same block on the Behemoth processor |
| `/#0x…` (a full address) | every block that wallet holds, lit on the whole map |
| `/#vacant`, `/#searched` | the vacant blocks, or the ones with a search mark |
| `/#owners` | the map coloured by wallet |
| `/#061/in-110d` | block 61 held on your inputs (hex; input 0 is the lowest bit): here 13 × 17 |
| `/#zh/061`, `/#en/061` | the same in Chinese or in English, whatever the reader's browser is set to |

Parts combine with slashes in any order, for example `/#behemoth/0x…/145`.
Pasting a full address into the search field does the same as a wallet link.

## Run it

Needs Python 3, nothing else.

```
python3 -m http.server 8000
```

Then open http://127.0.0.1:8000. Locally the page reads the snapshot file `atlas-data.json`.

## Refresh the data

```
python3 build_data.py
```

This reads the board from the chain (about two seconds) and rewrites `atlas-data.json`.

## Hosting

The repository deploys on Vercel as it is: static files plus one serverless function,
`api/atlas.py`, which builds a fresh snapshot. Its response is cached at the edge for ten
minutes, so the page shows data that is at most ten minutes old without anyone rebuilding it.
On any other static host the page falls back to `atlas-data.json`.

Visits are counted with Vercel Web Analytics: no cookies, served from the site's own address, and only on the site itself.
One page view is sent per visit, labelled by what the link opened (`/block/061`, `/wallet`, `/owners`…), never with a wallet address.

## Where the data comes from

Everything is read from BNB Chain, with every call pinned to one block so a snapshot is consistent.

| What | Source |
|---|---|
| Who holds each task, cost, depth, size | `bestSlot` and `getMiner` on the mining contract |
| Circuits (netlists) | `netlist(uint256)` on the TapeOut and Behemoth circuit contracts |
| Current owners | `ownerOf(uint256)` on the same contracts |
| Counterexamples on vacant blocks | `ceCount` on the mining contract |
| Total mining weight | `totalVerifWeight` on the mining contract |
| BEM price | the PancakeSwap v3 USDT/BEM pool |
| Task list | `tasks.json`, static: the task bank is frozen on chain |

Earnings are an estimate: block weight divided by total verified weight, times 7,200 BEM mined a day.

## Files

- `index.html` — the page: layout, the circuit simulator and the canvas renderer, no dependencies.
- `atlas-data.json` — the snapshot shipped with the page.
- `build_data.py` — builds a snapshot from the chain; standard library only.
- `api/atlas.py`, `vercel.json` — the live endpoint for Vercel.
- `tasks.json` — the 267 tasks with English names; `tools/make_tasks.py` regenerates it.
- `proofs.json` — results of our exhaustive searches: for which tasks nothing cheaper exists, and in what sense.
- `og.png` — the picture shown when the link is shared.
- `fonts/` — the three typefaces (Barlow, Barlow Condensed, JetBrains Mono; SIL Open Font License), served from the site itself so the page loads nothing from other servers. They are Latin only: Chinese text uses the reader's system font.

This is an independent community project and is not affiliated with the TapeOut team.
