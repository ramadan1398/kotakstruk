# Fly Hack-mas submission pack — KotakStruk

## Concept scores (assumed rubric: usefulness, Sprite/connector fit, demo clarity, originality)

| Concept | Connector | Score | Note |
|---|---|---|---|
| **KotakStruk receipt agent** | Box ($1,500 partner) | **86** | Personal, persistent, arithmetic validation is a real differentiator; demo in 60s |
| Voice expense logger | Deepgram (program admission) | 74 | Fun, but partner prize is not cash |
| Memory search agent | Pinecone (AirPods) | 70 | Generic RAG, crowded shape |
| Ugly-sweater chaos agent | any | 65 | $1,000 tacky prize; keep as fallback styling, not the core |

Target: Box partner prize + Grand Prize with the same build.

## Status / remaining gates

Done 26 Dec 2026: Fly account, Sprite `vivo-hackmas` running, Box
connector connected + allowed for this Sprite, KotakStruk deployed to
`/home/sprite/kotakstruk`, `http` service running on 8080, live Box pass
verified (2 demo receipts, Rp96.000, 1 flagged; rerun = 0 new).

Done 26 Dec 2026 (cont.): public repo
https://github.com/ramadan1398/kotakstruk pushed; demo video
`demo/kotakstruk-demo.mp4` rendered (51s, 1280x720, local flite
voiceover + burned captions, no ElevenLabs, -14 LUFS, frame-checked);
X post draft ready in `demo/X-POST-DRAFT.md` (not posted).

Remaining (Vivo decisions):
1. Demo link visibility: Sprite URL is currently private (admins).
   Making it public exposes the parse/run endpoints (run reads Box), so
   only flip `--url-auth public` deliberately, ideally right before
   submitting, or rely on the demo video instead.
2. Post the demo on X tagging @flydotio (only when Vivo approves that exact post).
3. Submit code link + demo link + 1–2 sentences before **2 Jan 2027 15:00 WIB** (midnight PST 1 Jan). Submit a day early.

## Demo script (<90 seconds, no ElevenLabs)

1. (0:00) "This is KotakStruk, my receipt agent. It lives on a Sprite."
2. Show Box folder with the 2 demo receipt files
   (`kotakstruk-demo-warung.txt`, `kotakstruk-demo-flagged.txt`); in the
   Sprite run `cd ~/kotakstruk && python3 agent.py`.
   Note: the current ledger already contains both, so a rerun shows
   `processed_now: 0` — for a fresh on-camera pass, first delete
   `data/ledger.json` in the Sprite (or upload a new receipt to Box).
3. Show report: Rp96.000 total, food Rp66.000 / household Rp22.000, and
   the flagged Toko Berkah receipt (printed Rp30.000 vs items Rp22.000).
4. Show `env | grep -i box` — no token on the Sprite; access goes through the connector gateway.
5. Rerun `python3 agent.py`: `processed_now: 0`, same summary — ledger persisted on the Sprite disk.
6. Open the web UI (private Sprite URL, logged in as Vivo): ledger card
   shows "2 receipts · total Rp96.000 · 1 flagged".
7. Close: "Personal agent, real machine, keys stay off the box."

Voice: Vivo records short lines on his phone, or captions + screen recording.
Check the submission form for voice rules before using any TTS.

## Submission text (paste-ready)

KotakStruk is a personal receipt agent that lives on a Fly.io Sprite. I drop
receipts into Box; through the Sprites Box connector (token never enters the
Sprite) it parses Indonesian receipts, validates the arithmetic — item lines,
printed total, and change — categorizes spending, and keeps a persistent
ledger on the Sprite disk that survives sleep. Zero-dependency Python.

## Evidence map

- Box connector adapter: `agent.py` → `BoxConnector` (gateway URL, no Authorization header).
- Persistence: `agent.py` → `Ledger` (JSON on disk), proven by restart in demo.
- Validation: `Receipt.problems()` + `tests/test_agent.py`.
- Demo mode honesty: every report carries a `mode` field; local inbox is labelled simulated.
