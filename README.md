# KotakStruk — a personal receipt agent on a Fly.io Sprite

Built for **Fly.io Hack-mas 2026** (26 Dec 2026 – 1 Jan 2027). Grand prize
$2,500; Box partner prize $1,500. Indonesia is not on the excluded-country
list. Deadline: before midnight PST, 1 Jan 2027 = **2 Jan 2027, 15:00 WIB**.

## What it does

You drop receipt text files into a Box folder. KotakStruk, living on a
Sprite, reads them through the **Sprites Box connector** — the Box token
stays in Fly's control plane and never enters the Sprite — then:

1. Parses Indonesian receipts (merchant, date, items, qty × price, total,
   cash, change; `Rp15rb` / `15.000` formats understood).
2. **Validates the arithmetic**: item lines, printed total vs item sum,
   and change. Mismatches are flagged, not silently trusted.
3. Categorizes spending (food / transport / household / health / other).
4. Keeps a **persistent ledger on the Sprite disk** (survives sleep and
   restarts) and writes `ledger.csv` + `report.json` each pass.

## Run locally (demo mode, no account needed)

```bash
python3 agent.py --sample     # seeds inbox/ and runs one agent pass
python3 app.py                # web UI on http://localhost:8080
python3 -m unittest discover -s tests -v
```

Zero dependencies, Python 3.11+.

## Run on a Sprite with the real Box connector

1. Create a Fly.io account and a Sprite (owner step).
2. In the Fly dashboard, add the **Box connector** and grant this Sprite
   access (deny-by-default policy; scope it to this Sprite only).
3. Inside the Sprite: `sprite-env connectors find box` — check
   `match: "connected"` and copy `connector.gateway_base_url`.
4. `export BOX_GATEWAY_BASE_URL=<gateway_base_url>` and run
   `python3 agent.py`. Requests carry no `Authorization` header; the
   gateway injects the credential.
5. Verify the exact Box paths (`/2.0/folders/{id}/items`,
   `/2.0/files/{id}/content`) in the Gateway Playground before the demo,
   and set the watched folder id if it is not the root (`0`).

## Honest status

- **Live on a Sprite (verified 26 Dec 2026):** Sprite `vivo-hackmas`
  (org `vivo-vivo`), code in `/home/sprite/kotakstruk`, `http` service
  running `python3 app.py` on port 8080. Sprite URL is private
  (admins only): https://vivo-hackmas-calpj.sprites.app
- **Box connector verified live:** `match: "connected"`, access policy
  allows this Sprite, gateway auto-discovered via
  `sprite-env connectors find box` (no env var, no token on the Sprite).
  Two demo receipts uploaded to Box root through the gateway were
  processed in `box-connector (live gateway)` mode: 2 receipts,
  Rp96.000 total, 1 flagged (printed total Rp30.000 vs items Rp22.000).
  A second pass processed 0 new — ledger dedupe/persistence on disk.
- Real today: parser, arithmetic validation, categorization, persistent
  ledger, CSV/JSON reports, web UI, tests (5/5 locally and on Sprite).
- Local demo mode still exists without a connector, clearly labelled in
  every report (`mode` field).
- Receipt input is text (typed/pasted/OCR output). Photo OCR is a stretch
  goal, not claimed.
- AI assistance: this project was built with AI help during Hack-mas,
  which the rules explicitly allow ("Use any AI tools you like").

## Why a Sprite

A personal agent should hold your financial paper trail on a machine that
is yours, persistent, and disposable — and it should never hold the keys
to your file storage. Sprites give the agent a real Linux computer whose
disk survives sleep; connectors give it Box access without the token.
KotakStruk is exactly that shape: small, personal, always there.
