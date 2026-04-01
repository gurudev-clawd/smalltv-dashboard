# Carousel Daemon Pattern

For continuous dashboard updates, use a persistent daemon that regenerates
slides at different intervals and syncs only when content changes.

## Architecture

```
carousel_daemon.py (persistent process)
  ├── Regenerates slide A every 30s (fast/local data)
  ├── Regenerates slide B every 90s (needs subprocess calls)
  ├── Watches slide C for external changes (updated by separate cron)
  └── Uploads to device only when file mtime changes
```

## Key Patterns

### Lock Files (Prevent Pile-Up)

Each generation script gets its own lock file. If a previous run is still
active (<60s old), skip silently.

```python
import os, time

def run_with_lock(script_name, script_path, timeout=12):
    lock = f"/tmp/smalltv_{script_name}.lock"
    if os.path.exists(lock):
        if time.time() - os.path.getmtime(lock) < 60:
            return False  # still running
        os.remove(lock)
    try:
        open(lock, 'w').write(str(os.getpid()))
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0
    finally:
        if os.path.exists(lock):
            os.remove(lock)
```

### Change Detection (Mtime Tracking)

Only upload when a slide's content actually changed:

```python
last_mtime = {}

def check_and_sync(filename, local_path):
    if not os.path.exists(local_path):
        return
    mtime = os.path.getmtime(local_path)
    if mtime != last_mtime.get(filename, 0):
        upload_slide(filename, local_path)
        last_mtime[filename] = mtime
```

### Safe Upload (Theme Swap)

Switch to a non-image theme during upload to prevent display glitches:

```python
def safe_upload(filename, local_path):
    requests.get(f'http://{IP}/set?theme=6', timeout=4)  # Clock
    time.sleep(0.3)
    requests.get(f'http://{IP}/delete?file=/image/{filename}', timeout=4)
    time.sleep(0.2)
    with open(local_path, 'rb') as f:
        requests.post(
            f'http://{IP}/doUpload?dir=/image',
            files={'file': (filename, f, 'image/jpeg')},
            timeout=(4, 20))
    time.sleep(0.3)
    requests.get(f'http://{IP}/set?theme=4', timeout=4)  # Picture
```

### Main Loop

```python
REGEN_INTERVALS = {
    'system_status.py': 30,   # local data, fast
    'app_status.py':    90,   # subprocess calls
}

last_regen = {k: 0 for k in REGEN_INTERVALS}

while True:
    now = time.time()
    for script, interval in REGEN_INTERVALS.items():
        if now - last_regen[script] >= interval:
            run_with_lock(script, f'path/to/{script}')
            last_regen[script] = now

    for name in slide_names:
        check_and_sync(name, f'slides/{name}')

    time.sleep(10)
```

## Deployment

Run as a systemd user service:

```ini
[Unit]
Description=SmallTV Carousel Daemon
After=network-online.target

[Service]
ExecStart=/usr/bin/python3 /path/to/carousel_daemon.py
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
```

```bash
systemctl --user enable --now smalltv-carousel.service
```
