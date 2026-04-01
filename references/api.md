# GeekMagic SmallTV Pro — HTTP API Reference

Firmware: V3.3.75EN (stock). Device: ESP32-WROOM-32, 240×240 ST7789 display.

## Endpoints

### Theme Control

```
GET /set?theme=<id>
```

| ID | Theme | Notes |
|----|-------|-------|
| 0 | Bitcoin | Built-in BTC price |
| 1 | CoinGecko | Crypto dashboard |
| 2 | Stocks | Stock ticker |
| 3 | Weather | Built-in weather |
| 4 | Picture | **Custom images — use this** |
| 5 | Monitor | AIDA64 protocol (proprietary, dead end on stock firmware) |
| 6 | Clock | Simple clock — useful as a "safe" theme during uploads |
| 7 | Ideas | Built-in rotating text |

Response: `OK` on success.

### Image Management

**Upload:**
```
POST /doUpload?dir=/image
Content-Type: multipart/form-data
Field name: file
```
Accepts: JPEG, GIF. Images are stored in device flash under `/image/`.
Response: HTML with upload status. May timeout on read — file still writes successfully.

**Delete:**
```
GET /delete?file=/image/<filename>
```

**List files:**
```
GET /filelist?dir=/image
```
Returns: HTML `<table>` with file names, sizes (KB), and delete buttons.
Parse with regex or HTML parser — not JSON.

**Show specific image:**
```
GET /set?img=<filename>
```
Note: This only works when already in Picture mode (theme=4).

### Autoplay / Carousel Settings

**All three parameters must be sent together:**
```
GET /set?i_i=<seconds>&gif_loop=<count>&autoplay=<0|1>
```

| Param | Type | Description |
|-------|------|-------------|
| `i_i` | int | JPEG display interval in seconds (default: 30) |
| `gif_loop` | int | GIF loop count (default: 5) |
| `autoplay` | 0/1 | Enable auto-cycling through images |

Sending any parameter alone returns `FAIL`. The web UI (`/image.html`) sends
all three via the `set_image()` JavaScript function.

**Recommended:** `i_i=10&gif_loop=5&autoplay=1` for a 10-second carousel.

### Disk Space

```
GET /free
```
Returns JSON: `{"total": <bytes>, "free": <bytes>}`

### Clear All Images

```
GET /set?clear=image
```
Deletes all files in `/image/`. Use with caution.

## Web UI Pages

| Page | Purpose |
|------|---------|
| `/` or `/index.html` | Root page (gzipped binary, not human-readable via curl) |
| `/network.html` | WiFi config |
| `/settings.html` | General settings |
| `/image.html` | Image management UI — upload, crop (240×240), autoplay settings |

## Device Characteristics

- **WiFi:** 2.4GHz only (ESP32 limitation)
- **Flash storage:** ~1.5MB usable for images
- **Image format:** 240×240 JPEG recommended; GIF supported but slower
- **JPEG size:** Typical dashboard slide is 12-20KB at quality 85-92
- **Max files:** Limited by flash (~50-80 slides depending on size)
- **Upload speed:** ~2-3 seconds per 20KB file over WiFi
- **No authentication:** All endpoints are open on the local network
- **No HTTPS:** HTTP only
- **CORS:** Not relevant — API is called server-side, not from browser JS

## Gotchas

1. **Autoplay params are all-or-nothing.** `/set?i_i=10` alone → `FAIL`. Must include `gif_loop` and `autoplay`.
2. **No `/get` endpoint.** You cannot read current settings. Infer from behavior.
3. **Upload may timeout.** `POST /doUpload` sometimes returns a read timeout after ~20s. The file was likely written. Verify via `/filelist`.
4. **Theme switch during upload.** The device may show a half-written image if you upload while it's displaying that file. Switch to theme=6 (Clock) first, upload, then back to theme=4.
5. **File naming:** Alphanumeric + underscore + hyphen. Avoid spaces or special chars.
6. **Root page is gzipped.** `curl /` returns binary — use specific endpoints instead.
