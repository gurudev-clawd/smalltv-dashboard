#!/usr/bin/env python3
"""
Example SmallTV slide generator — 240×240 JPEG dashboard.

Generates a sample system status slide. Customize the data-gathering
functions and layout for your use case.

Usage:
    python3 example_slide.py [--upload <device-ip>]
"""

import argparse, datetime, os, subprocess
from PIL import Image, ImageDraw, ImageFont

# ── Display config ────────────────────────────────────────────────────────────
W, H = 240, 240
OUTPUT = '/tmp/smalltv_slide.jpg'

# Color-blind safe dark palette
BG       = '#07080f'
HDR_BG   = '#0d0e1e'
ROW_EVEN = '#0b0c1a'
ROW_ODD  = '#090a14'
DIV      = '#1a1a30'
YELLOW   = '#FFD700'
ORANGE   = '#FF8C00'
RED      = '#FF3333'
WHITE    = '#EEEEEE'
SILVER   = '#AAAAAA'
DIM      = '#445566'

# Fonts — DejaVu Sans Mono is available on most Linux systems
FONT      = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'


def run(cmd, timeout=5):
    """Run a shell command, return stdout or empty string."""
    try:
        return subprocess.check_output(
            cmd, shell=True, text=True,
            timeout=timeout, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return ''


def get_uptime():
    out = run("uptime -p")
    return out.replace('up ', '') if out else '?'


def get_load():
    out = run("cat /proc/loadavg")
    return ' '.join(out.split()[:3]) if out else '?'


def get_memory():
    out = run("free -m | awk '/Mem:/{printf \"%d/%dMB\", $3, $2}'")
    return out or '?'


def get_disk():
    out = run("df -h / | awk 'NR==2{printf \"%s/%s\", $3, $2}'")
    return out or '?'


def get_temp():
    out = run("cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null")
    if out and out.isdigit():
        return f"{int(out) / 1000:.1f}°C"
    return '?'


def get_ip():
    out = run("hostname -I | awk '{print $1}'")
    return out or '?'


def draw_slide():
    img = Image.new('RGB', (W, H), BG)
    draw = ImageDraw.Draw(img)

    try:
        f10  = ImageFont.truetype(FONT, 10)
        f12  = ImageFont.truetype(FONT, 12)
        fB12 = ImageFont.truetype(FONT_BOLD, 12)
        fB14 = ImageFont.truetype(FONT_BOLD, 14)
    except OSError:
        f10 = f12 = fB12 = fB14 = ImageFont.load_default()

    now = datetime.datetime.now()

    # ── Header ────────────────────────────────────────
    draw.rectangle([0, 0, W, 22], fill=HDR_BG)
    draw.text((6, 4), 'SYSTEM', fill=ORANGE, font=fB12)
    draw.text((130, 4), now.strftime('%H:%M'), fill='#7788bb', font=fB12)
    draw.text((174, 4), now.strftime('%d %b'), fill=DIM, font=f10)

    # ── Data rows ─────────────────────────────────────
    Y = 26
    ROW_H = 22

    def row(label, value, val_color=WHITE, idx=0):
        nonlocal Y
        bg = ROW_EVEN if idx % 2 == 0 else ROW_ODD
        draw.rectangle([0, Y, W, Y + ROW_H - 1], fill=bg)
        draw.text((4, Y + 4), label, fill=SILVER, font=f10)
        draw.text((80, Y + 4), str(value), fill=val_color, font=fB12)
        draw.line([4, Y + ROW_H - 1, W - 4, Y + ROW_H - 1], fill=DIV)
        Y += ROW_H

    row('UPTIME',  get_uptime(),  ORANGE, 0)
    row('LOAD',    get_load(),    WHITE,  1)
    row('MEMORY',  get_memory(),  YELLOW, 2)
    row('DISK',    get_disk(),    WHITE,  3)
    row('TEMP',    get_temp(),    ORANGE, 4)
    row('IP',      get_ip(),      SILVER, 5)

    # ── Page indicator ────────────────────────────────
    draw.text((W - 28, H - 10), '1/1', fill=DIM, font=f10)

    img.save(OUTPUT, 'JPEG', quality=90)
    print(f"Saved: {OUTPUT}")
    return OUTPUT


def upload(ip, path):
    """Upload slide to SmallTV device."""
    import requests
    filename = os.path.basename(path)
    print(f"Uploading {filename} to {ip}...")
    with open(path, 'rb') as f:
        r = requests.post(
            f'http://{ip}/doUpload?dir=/image',
            files={'file': (filename, f, 'image/jpeg')},
            timeout=(4, 20))
    print(f"Upload: HTTP {r.status_code}")
    # Ensure picture mode + autoplay
    requests.get(f'http://{ip}/set?theme=4', timeout=4)
    requests.get(f'http://{ip}/set?i_i=10&gif_loop=5&autoplay=1', timeout=4)
    print("Device set to Picture mode with 10s autoplay")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate SmallTV dashboard slide')
    parser.add_argument('--upload', metavar='IP', help='Upload to SmallTV at this IP')
    args = parser.parse_args()

    path = draw_slide()

    if args.upload:
        upload(args.upload, path)
