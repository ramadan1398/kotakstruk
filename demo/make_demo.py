#!/usr/bin/env python3
"""Render KotakStruk demo video: PIL slides + ffmpeg flite voiceover (no ElevenLabs)."""
import os, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = "/tmp/ks-demo"; os.makedirs(WORK, exist_ok=True)
W, H = 1280, 720
BG, INK, MUT, ACC, WARN, CARD = (18,22,38),(240,244,255),(160,170,200),(94,234,212),(251,191,36),(28,34,58)
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

SCENES = [
 ("KotakStruk", "A personal receipt agent living on a Fly.io Sprite",
  "This is KotakStruk, my personal receipt agent. It lives on a Fly dot I O Sprite, built for Hack-mas."),
 ("Receipts land in Box", "kotakstruk-demo-warung.txt\nkotakstruk-demo-flagged.txt\n\nI drop receipt text files into Box.\nThe agent reads them through the Sprites Box connector.",
  "I drop receipt files into Box. The agent reads them through the Sprites Box connector."),
 ("One agent pass", "$ python3 agent.py\nmode: box-connector (live gateway)\nprocessed_now: 2\nreceipts: 2   total: Rp96.000\nfood: Rp66.000   household: Rp22.000\nflagged: 1",
  "One pass parses Indonesian receipts, categorizes spending, and validates the arithmetic. Two receipts, ninety six thousand rupiah."),
 ("It catches lying totals", "Toko Berkah\nSabun 2 x 5.000 = 10.000\nTisu  1 x 12.000 = 12.000\nPrinted total: 30.000\nItems add up to: 22.000  <-- FLAGGED",
  "This receipt claims thirty thousand, but the items add up to twenty two thousand. KotakStruk flags it instead of trusting it."),
 ("Keys stay off the box", "$ env | grep -i box\n(no output)\n\nNo Box token on the Sprite.\nThe connector gateway injects the credential.",
  "And there is no Box token on the Sprite. The connector gateway holds the key, so the agent never does."),
 ("Persistent ledger", "$ python3 agent.py   # second pass\nprocessed_now: 0\nsummary unchanged: 2 receipts,\nRp96.000, 1 flagged\n\nLedger lives on the Sprite disk.",
  "Run it again and nothing is double counted. The ledger persists on the Sprite disk, surviving sleep and restarts."),
 ("KotakStruk", "Personal agent. Real machine.\nKeys stay off the box.\n\nZero-dependency Python - Fly.io Hack-mas 2026",
  "KotakStruk. A personal agent, on a real machine, with the keys kept off the box."),
]

def slide(i, title, body):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=ACC)
    d.rounded_rectangle([70, 90, W-70, H-150], 24, fill=CARD)
    d.text((110, 130), title, font=ImageFont.truetype(FB, 54), fill=INK)
    y = 230
    mono = body.startswith("$") or "x 5.000" in body or ".txt" in body
    for line in body.split("\n"):
        col = WARN if "FLAGGED" in line else (ACC if line.startswith("$") else INK)
        d.text((110, y), line, font=ImageFont.truetype(FM if mono else FR, 34), fill=col)
        y += 48
    # caption bar
    cap = SCENES[i][2].replace("Fly dot I O", "Fly.io")
    d.rectangle([0, H-110, W, H], fill=(0,0,0))
    lines = textwrap.wrap(cap, 72)[:2]
    for j, ln in enumerate(lines):
        f = ImageFont.truetype(FR, 30); tw = d.textlength(ln, font=f)
        d.text(((W-tw)/2, H-92+j*40), ln, font=f, fill=(255,255,255))
    p = f"{WORK}/s{i}.png"; img.save(p); return p

def run(cmd): subprocess.run(cmd, check=True, capture_output=True, text=True)
def dur(p):
    out = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],
                         capture_output=True, text=True).stdout.strip()
    return float(out)

clips = []
for i, (title, body, vo) in enumerate(SCENES):
    png = slide(i, title, body)
    wav = f"{WORK}/s{i}.wav"
    run(["ffmpeg","-y","-f","lavfi","-i",f"flite=text='{vo.replace(chr(39),'')}':voice=slt", wav])
    d = dur(wav) + 0.7
    clip = f"{WORK}/c{i}.mp4"
    run(["ffmpeg","-y","-loop","1","-i",png,"-i",wav,
         "-filter_complex","[1:a]apad[a]","-map","0:v","-map","[a]",
         "-t",f"{d:.2f}","-r","30","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-ar","48000", clip])
    clips.append(clip); print(i, title, round(d,1))

lst = f"{WORK}/list.txt"
open(lst,"w").write("".join(f"file '{c}'\n" for c in clips))
out = os.path.join(HERE, "kotakstruk-demo.mp4")
run(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-c","copy", out])
print(out, round(dur(out),1), "s")
