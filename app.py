#!/usr/bin/env python3
"""KotakStruk web UI — zero-dependency, runs on a Sprite or locally."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from agent import SAMPLE, Ledger, parse_receipt, run_once

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KotakStruk — receipt agent on a Sprite</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#0f172a;color:#e2e8f0}
main{max-width:880px;margin:0 auto;padding:32px 20px}
h1{font-size:34px;margin:0 0 6px}.sub{color:#94a3b8;margin-bottom:24px}
.card{background:#1e293b;border:1px solid #334155;border-radius:14px;padding:20px;margin-bottom:18px}
textarea{width:100%;min-height:190px;background:#0f172a;color:#e2e8f0;border:1px solid #475569;border-radius:10px;padding:12px;font:14px ui-monospace,monospace;box-sizing:border-box}
button{background:#f59e0b;color:#111827;border:0;border-radius:10px;padding:12px 20px;font-weight:700;cursor:pointer;margin-top:12px}
table{width:100%;border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid #334155;text-align:left}
.warn{background:#7f1d1d;border-radius:10px;padding:12px;margin-top:12px}
.ok{background:#14532d;border-radius:10px;padding:12px;margin-top:12px}
.big{font-size:26px;font-weight:800}
</style></head><body><main>
<h1>🧾 KotakStruk</h1>
<div class="sub">A personal receipt agent that lives on a Fly.io Sprite. Drop receipts in Box;
the agent reads them through the Sprites connector — the Box token never enters the Sprite —
validates the arithmetic, and keeps a persistent ledger on the Sprite disk.</div>
<div class="card"><form method="post" action="/parse">
<textarea name="receipt">__SAMPLE__</textarea>
<button>Validate this receipt</button></form>__RESULT__</div>
<div class="card"><div class="big">Ledger</div>__LEDGER__
<form method="post" action="/run"><button>Run agent pass (Box inbox / local inbox)</button></form></div>
</main></body></html>"""


def rp(n):
    return f"Rp{n:,}".replace(",", ".")


def render(result_html=""):
    s = Ledger().summary()
    cats = "".join(f"<tr><td>{k}</td><td>{rp(v)}</td></tr>" for k, v in s["by_category"].items())
    ledger = (f"<p>{s['receipts']} receipts · total {rp(s['total_spent'])} · "
              f"{s['flagged']} flagged</p><table>{cats}</table>") if s["receipts"] else "<p>No receipts yet.</p>"
    return PAGE.replace("__SAMPLE__", SAMPLE).replace("__RESULT__", result_html).replace("__LEDGER__", ledger)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self._send(render())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(length).decode())
        if self.path == "/parse":
            r = parse_receipt(form.get("receipt", [""])[0])
            rows = "".join(
                f"<tr><td>{i.name}</td><td>{i.qty} × {rp(i.unit_price)}</td>"
                f"<td>{rp(i.line_total)}</td><td>{i.category}</td></tr>" for i in r.items)
            problems = r.problems()
            verdict = (f'<div class="warn">⚠️ ' + "<br>".join(problems) + "</div>") if problems else \
                f'<div class="ok">✅ Arithmetic checks out. Total {rp(r.total)}.</div>'
            Ledger().add(r, source=f"web-{r.merchant}-{r.total}-{len(Ledger().rows)}")
            self._send(render(f"<h3>{r.merchant} · {r.date}</h3><table>{rows}</table>{verdict}"))
        elif self.path == "/run":
            report = run_once()
            self._send(render(f'<div class="ok">Agent pass done ({report["mode"]}): '
                              f'{report["processed_now"]} new receipt(s).</div>'))
        else:
            self.send_response(404); self.end_headers()

    def _send(self, html):
        body = html.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("KotakStruk on http://localhost:8080")
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
