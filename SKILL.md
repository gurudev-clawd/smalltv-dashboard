---
name: smalltv-dashboard
description: >
  Set up a GeekMagic SmallTV Pro (ESP32 + 240×240 ST7789 display) as a rotating
  dashboard showing custom PIL-generated slides. Use when the user wants to display
  live data (system stats, portfolio, weather, alerts, home automation, etc.) on a
  SmallTV Pro device. Covers: device discovery, HTTP API, image upload, autoplay
  carousel, slide generation with Pillow, cron-based refresh, and a carousel daemon
  for continuous updates. NOT for: ESPHome reflash (needs USB-to-serial adapter),
  AIDA64 Monitor mode, or non-GeekMagic devices.
---

# SmallTV Dashboard

Turn a GeekMagic SmallTV Pro into a rotating dashboard that shows custom
PIL-generated 240×240 slides — refreshed on a schedule via its HTTP API.

## About the Device

The **GeekMagic SmallTV Pro** is a small (~3" screen) desktop display device
shaped like a miniature retro TV. It costs ~$20-25 USD on AliExpress and is
popular in the maker/home automation community.

**Hardware:**
- **MCU:** ESP32-WROOM-32 (dual-core, WiFi 2.4GHz, Bluetooth)
- **Display:** 1.54" 240×240 IPS LCD (ST7789 driver)
- **Touch:** Capacitive touch sensor on top of the case
- **Storage:** ~1.5MB flash for user images
- **Power:** USB-C (5V)
- **Size:** ~65×55×30mm — fits on a desk, shelf, or mounted

**Stock firmware features (V3.3.75EN):**
- Built-in themes: Bitcoin price, CoinGecko, stocks, weather, clock, ideas
- **Picture mode** (theme 4): displays user-uploaded JPEGs in a carousel
- **Monitor mode** (theme 5): AIDA64 protocol (proprietary — not useful without AIDA64)
- Web UI for WiFi config, image upload/crop, and settings
- HTTP API for programmatic control

**Where to buy:**
- AliExpress — search "GeekMagic SmallTV Pro" (~$20-25 USD)
- The "Pro" version has ESP32 + touch. The non-Pro has ESP-12F and no touch.

**Alternative firmware (advanced):**
- [ESPHome](https://github.com/clowrey/esphome-geekmagic-small-TV-pro) — full Home Assistant integration
- [Tasmota](https://github.com/arendst/Tasmota/discussions/21791) — lightweight automation firmware
- Both require a USB-to-serial adapter (CH340G/CP2102) for initial flash

This skill uses the **stock firmware** HTTP API — no reflashing needed.

## Architecture

```
[Cron / Daemon]
   │  generates 240×240 JPEG slides via Pillow
   ▼
[POST /doUpload?dir=/image]
   │  uploads to device flash
   ▼
[SmallTV Pro]  ← theme=4 (Picture mode) + autoplay=1
   cycles through /image/*.jpg every N seconds
```

The device handles its own image cycling natively. Your job is to generate
and upload fresh slide images on a schedule.

## Quick Start

### 1. Connect the device
- Power via USB-C. On first boot it creates a WiFi AP for config.
- Connect to your 2.4GHz WiFi via the web UI (device only supports 2.4GHz).
- Find its IP via your router's DHCP table or: `nmap -sn 192.168.1.0/24`

### 2. Verify connectivity
```bash
curl http://<DEVICE_IP>/set?theme=4
# Should return: OK
```

### 3. Install Pillow
```bash
# Ubuntu/Debian
sudo apt install -y python3-pil
# Or via pip
pip install Pillow
```

### 4. Generate a test slide
Run `scripts/example_slide.py`:
```bash
python3 scripts/example_slide.py --upload <DEVICE_IP>
```
This generates a system-status slide and uploads it to the device.

### 5. Enable the carousel
```bash
# All 3 params MUST be sent together (sending individually returns FAIL)
curl 'http://<DEVICE_IP>/set?i_i=10&gif_loop=5&autoplay=1'
```
The device will now cycle through all images in `/image/` every 10 seconds.

## Device HTTP API

Full API reference: [references/api.md](references/api.md)

Key endpoints:

| Action | Request |
|--------|---------|
| Set theme | `GET /set?theme=4` (4=Picture) |
| Upload image | `POST /doUpload?dir=/image` field=`file` |
| Delete image | `GET /delete?file=/image/<name>` |
| List files | `GET /filelist?dir=/image` (HTML table) |
| Enable autoplay | `GET /set?i_i=<sec>&gif_loop=5&autoplay=1` |
| Check disk | `GET /free` → JSON `{total, free}` |
| Clear all images | `GET /set?clear=image` |

**Critical:** Autoplay parameters (`i_i`, `gif_loop`, `autoplay`) must all be
sent together in one request — individual params return `FAIL`.

## Slide Generation

- **Resolution:** 240×240 pixels, JPEG, quality 85-92
- **Fonts:** DejaVu Sans Mono works well at 10-14pt on this display
- **Colors:** Dark background with bright text — the IPS display renders these well
- **Layout:** Header row + data rows fits 8-10 rows comfortably at 22px row height

See `scripts/example_slide.py` for a complete working template.

### Design Tips for 240×240

- Use bold fonts for values, regular for labels
- Limit to 8-10 rows per slide (22px row height)
- Add a page indicator (e.g., "1/3") in bottom-right corner
- Use alternating row backgrounds for readability
- High-contrast colors: white/yellow/orange on near-black backgrounds
- Color-blind safe palette recommended (avoid relying on red/green distinction)

## Carousel Setup

Two approaches depending on needs:

### Simple: Cron-Based Refresh
Generate + upload slides on a schedule. Device handles cycling.

```crontab
*/5 * * * * cd /path/to/project && python3 generate_slides.py
```

### Advanced: Carousel Daemon
A persistent process that regenerates slides at different intervals and
uploads only when content changes. See [references/carousel-pattern.md](references/carousel-pattern.md).

Key patterns:
- Track file mtimes — only upload when content actually changed
- Use lock files to prevent subprocess pile-up
- Brief theme switch during upload (theme=6/Clock → upload → theme=4/Picture)
  prevents display glitches
- 10-12s hard timeout on generation scripts

## Upload Pattern

```python
import requests, time

DEVICE_IP = "192.168.1.xxx"  # your device IP

def upload_slide(filename, local_path):
    """Upload a slide, replacing if exists."""
    requests.get(f'http://{DEVICE_IP}/set?theme=6', timeout=4)  # Clock
    time.sleep(0.3)
    requests.get(f'http://{DEVICE_IP}/delete?file=/image/{filename}', timeout=4)
    time.sleep(0.2)
    with open(local_path, 'rb') as f:
        requests.post(
            f'http://{DEVICE_IP}/doUpload?dir=/image',
            files={'file': (filename, f, 'image/jpeg')},
            timeout=(4, 20))
    time.sleep(0.3)
    requests.get(f'http://{DEVICE_IP}/set?theme=4', timeout=4)  # Picture
```

**Note:** The upload endpoint sometimes returns a read timeout even on success.
Treat `ReadTimeout` as success — the file was written.

## Use Case Ideas

- **System monitoring** — CPU, RAM, disk, uptime, temperature
- **Home automation** — sensor readings, device states (via Home Assistant API)
- **Trading dashboard** — portfolio values, positions, signals
- **Weather** — current conditions + forecast
- **Calendar** — next 3-5 events for the day
- **CI/CD status** — build status for your repos
- **Network monitor** — connected devices, bandwidth, Pi-hole stats
- **Baby/pet cam alert** — motion detection status
- **Pomodoro timer** — work/break status display

## Troubleshooting

- **`FAIL` on autoplay:** Send `i_i`, `gif_loop`, and `autoplay` together in one GET
- **Image not showing:** Confirm theme=4, check `/filelist?dir=/image`
- **Device not found:** Only connects to 2.4GHz WiFi (ESP32 limitation)
- **Upload hangs:** Keep images under 25KB (240×240 JPEG at quality 90 ≈ 15-20KB)
- **Garbled root page:** Web UI is gzip-compressed — use specific API endpoints
- **No `/get` endpoint:** Device has no way to read current settings; infer from behavior
- **Display glitches during upload:** Switch to theme=6 (Clock) before uploading, then back to theme=4
