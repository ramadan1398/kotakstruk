#!/usr/bin/env python3
"""KotakStruk — a personal receipt agent for Fly.io Sprites + Box connector.

Runs anywhere with Python 3.11+ and zero dependencies. On a Sprite, set
BOX_GATEWAY_BASE_URL to the gateway_base_url returned by
`sprite-env connectors find box`; the Box token never enters the
Sprite. Without it, the agent runs in clearly-labelled local demo mode
against ./inbox and ./outbox folders.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import subprocess
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
INBOX = ROOT / "inbox"
OUTBOX = ROOT / "outbox"

CATEGORIES = {
    "food": ["kopi", "nasi", "ayam", "roti", "mie", "teh", "susu", "gula", "beras", "telur", "makan", "warung", "snack", "pisang"],
    "transport": ["bensin", "pertalite", "pertamax", "parkir", "ojek", "grab", "gojek", "tol", "bus", "kereta"],
    "household": ["sabun", "deterjen", "tisu", "shampoo", "pasta gigi", "gas", "listrik", "pulsa", "token"],
    "health": ["obat", "vitamin", "masker", "apotek", "paracetamol"],
}


def money(raw: str) -> int:
    """Parse Indonesian money: 15.000 / 15,000 / Rp15rb / 15000 -> int rupiah."""
    s = raw.strip().lower().replace("rp", "").strip()
    mult = 1
    if s.endswith("rb") or s.endswith("ribu"):
        mult = 1_000
        s = re.sub(r"(rb|ribu)$", "", s).strip()
    elif s.endswith("jt") or s.endswith("juta"):
        mult = 1_000_000
        s = re.sub(r"(jt|juta)$", "", s).strip()
    if mult > 1 and "," in s and "." not in s:
        s = s.replace(",", ".")  # 1,5jt = 1.5 million
    else:
        s = s.replace(".", "").replace(",", "")
    return int(float(s) * mult) if s else 0


@dataclass
class Item:
    name: str
    qty: int
    unit_price: int
    line_total: int
    category: str


@dataclass
class Receipt:
    merchant: str
    date: str
    items: list[Item] = field(default_factory=list)
    printed_total: int | None = None
    cash: int | None = None
    change: int | None = None

    @property
    def computed_total(self) -> int:
        return sum(i.line_total for i in self.items)

    @property
    def total(self) -> int:
        return self.printed_total if self.printed_total is not None else self.computed_total

    def problems(self) -> list[str]:
        out = []
        if self.printed_total is not None and self.items and self.printed_total != self.computed_total:
            out.append(
                f"Printed total Rp{self.printed_total:,} != sum of items Rp{self.computed_total:,} "
                f"(difference Rp{abs(self.printed_total - self.computed_total):,})"
            )
        if self.cash is not None and self.change is not None:
            expected = self.cash - self.total
            if expected != self.change:
                out.append(f"Change should be Rp{expected:,}, receipt says Rp{self.change:,}")
        for i in self.items:
            if i.qty * i.unit_price != i.line_total:
                out.append(f"{i.name}: {i.qty} x Rp{i.unit_price:,} != Rp{i.line_total:,}")
        return out


def categorize(name: str) -> str:
    low = name.lower()
    for cat, words in CATEGORIES.items():
        if any(w in low for w in words):
            return cat
    return "other"


ITEM_RE = re.compile(
    r"^(?P<name>[A-Za-z][A-Za-z0-9 /&'()-]*?)\s+"
    r"(?:(?P<qty>\d+)\s*[xX]\s*)?"
    r"(?P<unit>[\d.,]+(?:rb|ribu|jt|juta)?)"
    r"(?:\s*=\s*(?P<line>[\d.,]+(?:rb|ribu|jt|juta)?))?\s*$"
)
KV_RE = re.compile(r"^(?P<key>total|bayar|tunai|cash|kembali|change|tanggal|date)\b[:\s]*(?P<val>.+)$", re.I)


def parse_receipt(text: str) -> Receipt:
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    merchant = lines[0] if lines else "Unknown"
    receipt = Receipt(merchant=merchant, date=date.today().isoformat())
    for ln in lines[1:]:
        kv = KV_RE.match(ln)
        if kv:
            key, val = kv.group("key").lower(), kv.group("val")
            if key == "total":
                receipt.printed_total = money(val)
            elif key in ("bayar", "tunai", "cash"):
                receipt.cash = money(val)
            elif key in ("kembali", "change"):
                receipt.change = money(val)
            elif key in ("tanggal", "date"):
                receipt.date = val.strip()
            continue
        m = ITEM_RE.match(ln)
        if m and any(ch.isdigit() for ch in ln):
            qty = int(m.group("qty") or 1)
            unit = money(m.group("unit"))
            line = money(m.group("line")) if m.group("line") else qty * unit
            name = m.group("name").strip(" -")
            receipt.items.append(Item(name, qty, unit, line, categorize(name)))
    return receipt


class Ledger:
    """Persistent personal ledger on the Sprite disk (survives sleep)."""

    def __init__(self, path: Path = DATA / "ledger.json"):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.rows: list[dict] = json.loads(path.read_text()) if path.exists() else []

    def add(self, receipt: Receipt, source: str) -> dict:
        row = {
            "source": source,
            "merchant": receipt.merchant,
            "date": receipt.date,
            "total": receipt.total,
            "computed_total": receipt.computed_total,
            "problems": receipt.problems(),
            "items": [asdict(i) for i in receipt.items],
        }
        self.rows.append(row)
        self.path.write_text(json.dumps(self.rows, indent=2))
        return row

    def summary(self) -> dict:
        by_cat: dict[str, int] = {}
        for r in self.rows:
            for i in r["items"]:
                by_cat[i["category"]] = by_cat.get(i["category"], 0) + i["line_total"]
        return {
            "receipts": len(self.rows),
            "total_spent": sum(r["total"] for r in self.rows),
            "by_category": dict(sorted(by_cat.items(), key=lambda kv: -kv[1])),
            "flagged": sum(1 for r in self.rows if r["problems"]),
        }

    def to_csv(self) -> str:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["date", "merchant", "item", "qty", "unit_price", "line_total", "category", "receipt_total", "problems"])
        for r in self.rows:
            for i in r["items"]:
                w.writerow([r["date"], r["merchant"], i["name"], i["qty"], i["unit_price"],
                            i["line_total"], i["category"], r["total"], "; ".join(r["problems"])])
        return buf.getvalue()


class BoxConnector:
    """Box access through the Sprites connector gateway — no token on disk.

    On the Sprite: `sprite-env connectors find box` returns
    connector.gateway_base_url. Export it as BOX_GATEWAY_BASE_URL.
    Requests carry NO Authorization header; the gateway injects the
    credential and enforces the access policy. Verify exact Box paths in
    the Gateway Playground after connecting (see SUBMISSION.md).
    """

    def __init__(self, gateway_base_url: str | None = None):
        self.base = (gateway_base_url or os.environ.get("BOX_GATEWAY_BASE_URL", "")).rstrip("/")
        if not self.base:
            self.base = self._discover_on_sprite()

    @staticmethod
    def _discover_on_sprite() -> str:
        """On a Sprite, ask sprite-env for the connected Box gateway.

        Returns "" anywhere else (local demo mode). The gateway URL is an
        internal sprite.internal address, not a credential: the Box token
        stays in Fly's control plane and never enters the Sprite.
        """
        try:
            out = subprocess.run(
                ["sprite-env", "connectors", "find", "box"],
                capture_output=True, text=True, timeout=15, check=True,
            ).stdout
            data = json.loads(out)
            if data.get("match") == "connected":
                return (data.get("connector", {}).get("gateway_base_url") or "").rstrip("/")
        except Exception:
            pass
        return ""

    @property
    def live(self) -> bool:
        return bool(self.base)

    def _get(self, path: str) -> bytes:
        req = urllib.request.Request(f"{self.base}{path}", headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - gateway URL from owner setup
            return resp.read()

    def list_folder(self, folder_id: str = "0") -> list[dict]:
        data = json.loads(self._get(f"/2.0/folders/{folder_id}/items?fields=id,name,type"))
        return data.get("entries", [])

    def download_text(self, file_id: str) -> str:
        return self._get(f"/2.0/files/{file_id}/content").decode("utf-8", "replace")


def run_once(box_folder_id: str = "0") -> dict:
    """One agent pass: read new receipts, validate, persist, write report."""
    ledger = Ledger()
    box = BoxConnector()
    seen = {r["source"] for r in ledger.rows}
    processed = []

    if box.live:
        for entry in box.list_folder(box_folder_id):
            if entry.get("type") != "file" or entry["id"] in seen:
                continue
            receipt = parse_receipt(box.download_text(entry["id"]))
            processed.append(ledger.add(receipt, source=entry["id"]))
        mode = "box-connector (live gateway)"
    else:
        INBOX.mkdir(exist_ok=True)
        for path in sorted(INBOX.glob("*.txt")):
            if path.name in seen:
                continue
            receipt = parse_receipt(path.read_text())
            processed.append(ledger.add(receipt, source=path.name))
        mode = "local demo (inbox/ folder; set BOX_GATEWAY_BASE_URL on the Sprite for live Box)"

    OUTBOX.mkdir(exist_ok=True)
    (OUTBOX / "ledger.csv").write_text(ledger.to_csv())
    report = {"mode": mode, "processed_now": len(processed), "summary": ledger.summary(),
              "new_receipts": processed}
    (OUTBOX / "report.json").write_text(json.dumps(report, indent=2))
    return report


SAMPLE = """Warung Bu Sari
Tanggal 2026-12-26
Nasi Ayam 2 x 15000 = 30000
Kopi 1 x 8000 = 8000
Telur 1 x 28000 = 28000
Total 66000
Tunai 100000
Kembali 34000"""


if __name__ == "__main__":
    import sys

    if "--sample" in sys.argv:
        INBOX.mkdir(exist_ok=True)
        (INBOX / "sample-warung.txt").write_text(SAMPLE)
    print(json.dumps(run_once(), indent=2))
