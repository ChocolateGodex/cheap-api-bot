<div align="center">

# ⚡ Deployment Guide

**Cheap API Bot — every platform, copy-paste ready.**

[Pella](#-pella) · [WispByte](#-wispbyte) · [JustRunMy](#-justrunmyapp) · [Render](#-render) · [Railway](#-railway) · [VPS](#-vps-systemd)

</div>

---

## ⚠️ Read this first — the SQLite trap

This bot stores **users, wallets, orders and deposits** in `cheapapi_bot.db` (SQLite).
That file lives next to `bot.py`. **If the host wipes its filesystem on restart,
every user's balance is gone.**

| Platform | Disk survives restart? | Verdict |
|---|---|---|
| **Pella** | ✅ yes (5 GB) | Safe |
| **WispByte** | ✅ yes | Safe |
| **JustRunMy** | ⚠️ container restart may reset | Backup daily |
| **Render** | ❌ **wiped on every deploy + sleeps** | ☠️ **Not recommended** |
| **Railway** | ✅ with a **volume** attached | Safe *with volume* |
| **VPS** | ✅ yes | Best |

> **Render free tier:** the service sleeps after ~15 min of no traffic, so a
> polling bot goes offline. On every redeploy the container starts empty — your
> `cheapapi_bot.db` disappears. Use Render only if you attach a **paid disk** (see
> [Render → persistent disk](#step-4--persistent-disk-critical)).

### The 30-second config

Every platform needs the same five values. Fill them **either** in `bot.py`'s
`SETTINGS` dict **or** as environment variables — you never need both.

```ini
BOT_TOKEN=123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxx
CHEAP_API_KEY=sk_live_xxxxxxxxxxxx
ADMIN_IDS=5551234567
UPI_ID=myshop@upi
SUPPORT_USERNAME=@mysupport
```

That's it. Everything else has a working default.

---

## 🟢 Pella

**Free tier:** 0.1 CPU · 100 MB RAM · 5 GB disk · no card needed.
100 MB is tight but this bot idles around **40–60 MB**, so it fits.

### Steps

1. Sign up at **[pella.app](https://www.pella.app)** → **Create Server**
2. Runtime: **Python** · Plan: **Free** (or Nano, $3/year, worth it)
3. Open the **File Manager** (or use SFTP credentials from the panel)
4. Upload these files into the app folder:

```
bot.py
requirements.txt
.env          ← optional, or use the panel's env vars
```

5. Open the **Console** and run:

```bash
pip install --no-cache-dir -r requirements.txt
python bot.py
```

6. If Pella asks for a **startup command**, set:

```bash
python bot.py
```

### Notes

- Pella runs Python 3.11+ — `python-telegram-bot 20+` works out of the box.
- If `pip install` is slow, use `[speed]` extras: `pip install "python-telegram-bot[rate-limiter,socks]"`.
- Set `DB_PATH=/home/container/cheapapi_bot.db` only if the panel uses a
  separate working directory — otherwise leave the default.

---

## 🟣 WispByte

**Pterodactyl-style panel** (same as many game hosts). Python 3.12 available.

### Steps

1. Sign up at **[wispbyte.com](https://wispbyte.com)** → **Create Server**
2. Choose **Python** as the egg/runtime
3. In the **Startup** tab set:

| Field | Value |
|---|---|
| **Startup Command** | `python bot.py` |
| **Additional Python Packages** | `python-telegram-bot pyrogram tgcrypto httpx qrcode pillow python-dotenv` |

> Leave `requirements.txt` in the folder too — WispByte auto-installs it in most
> eggs, but the "Additional Python Packages" field is the reliable path.

4. Open the **File Manager** → upload `bot.py`, `requirements.txt`, and optionally `.env`
5. **Environment Variables** tab → add `BOT_TOKEN`, `CHEAP_API_KEY`, `ADMIN_IDS`, `UPI_ID`, `SUPPORT_USERNAME`
6. Press **Start**

### Notes

- WispByte keeps your files — the SQLite DB survives restarts. ✅
- Free tier is **256 MB RAM / 1 GB disk** — plenty.
- If the console shows `No module named telegram`, the packages field didn't apply —
  run once from the console: `pip install -r requirements.txt`
- Console me `✅ Bot is running!` dikhna chahiye. Na dikhe to logs padho.

---

## 🔵 JustRunMy.app

**Free tier:** 0.15 vCPU · 0.25 GB RAM · 0.3 GB disk · 1 app · **always-on, no sleep.**

Deploy three ways — pick one.

### Option A — Zip upload (easiest)

1. Zip **only** these files (no `.git`, no `__pycache__`, no `.db`):

```
bot.py
requirements.txt
```

2. **[justrunmy.app](https://justrunmy.app)** → **Create Application**
3. Deployment method: **Zip** · Base image: **Python**
4. Upload the zip, set env vars, deploy

### Option B — Git

```bash
git clone https://github.com/ChocolateGodex/cheap-api-bot.git
cd cheap-api-bot
# connect the repo in the dashboard, then set the start command:
python bot.py
```

### Option C — Docker (full control)

`justrunmy.app` runs containers, so a tiny Dockerfile removes all guesswork:

```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py .

ENV PYTHONUNBUFFERED=1
CMD ["python", "-u", "bot.py"]
```

### Start command

```bash
python bot.py
```

If dependencies don't auto-install:

```bash
sh -c "pip install -r requirements.txt && python bot.py"
```

> ⚠️ 0.3 GB disk is small. If you see `No space left on device`, delete
> `__pycache__` and any `.db-journal` files, and keep only `bot.py` + `requirements.txt`
> in the repo you upload.

---

## 🔴 Render

> **Honest warning:** Render's free web services **sleep after 15 minutes** and
> **lose the filesystem on every deploy**. This bot uses polling + a local SQLite
> file, so the free tier will (a) go offline and (b) lose user balances.
> **Use Render only with a paid persistent disk, or pick another platform.**

If you still want Render — here's the correct way.

### render.yaml

Drop this in the repo root. Render reads it automatically.

```yaml
services:
  - type: worker
    name: cheap-api-bot
    runtime: python
    plan: starter          # worker has no free tier
    buildCommand: pip install -r requirements.txt
    startCommand: python bot.py
    autoDeploy: true
    envVars:
      - key: BOT_TOKEN
        sync: false        # set in dashboard, never commit
      - key: CHEAP_API_KEY
        sync: false
      - key: ADMIN_IDS
        sync: false
      - key: UPI_ID
        sync: false
      - key: SUPPORT_USERNAME
        sync: false
      - key: PYTHON_VERSION
        value: "3.12.0"
      - key: PYTHONUNBUFFERED
        value: "1"
      - key: DB_PATH
        value: /var/data/cheapapi_bot.db
    disk:
      name: bot-data
      mountPath: /var/data
      sizeGB: 1
```

**Why `type: worker`?** A worker has no HTTP port, never sleeps for lack of
traffic, and is exactly what a polling bot is. `type: web` would need a dummy
HTTP server — pointless here.

### Step 4 — persistent disk (critical)

The `disk:` block above mounts 1 GB at `/var/data`. Point the bot at it:

```ini
DB_PATH=/var/data/cheapapi_bot.db
```

Without this, **every deploy wipes your users.** Paid disks start at ~$0.25/GB/month.

### Manual setup (no yaml)

1. **New** → **Worker** → connect the repo
2. Runtime: **Python 3**
3. Build: `pip install -r requirements.txt`
4. Start: `python bot.py`
5. **Environment** → add the five vars
6. **Disks** → add disk, mount `/var/data`, set `DB_PATH` accordingly

---

## 🟡 Railway

**Free tier** gives $5 of credit; a tiny bot stays well inside it. Railway's
filesystem **resets on redeploy** unless you attach a volume — so attach one.

### Option A — railway.json (in repo root)

```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "NIXPACKS",
    "buildCommand": "pip install -r requirements.txt"
  },
  "deploy": {
    "startCommand": "python bot.py",
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```

### Option B — CLI (fastest)

```bash
npm i -g @railway/cli
railway login
railway init
railway variables set BOT_TOKEN=123456789:AA...
railway variables set CHEAP_API_KEY=sk_live_...
railway variables set ADMIN_IDS=5551234567
railway variables set UPI_ID=myshop@upi
railway variables set SUPPORT_USERNAME=@mysupport
railway up
```

### Volume (otherwise you lose the DB)

Railway CLI:

```bash
railway volume add --mount-path /data
railway variables set DB_PATH=/data/cheapapi_bot.db
```

Dashboard: **Service → Settings → Volumes → New Volume** → mount at `/data`,
then set `DB_PATH=/data/cheapapi_bot.db`.

### Nixpacks notes

Railway auto-detects Python from `requirements.txt`. If it picks the wrong
version, add a `runtime.txt`:

```
python-3.12.0
```

or set `NIXPACKS_PYTHON_VERSION=3.12`.

---

## 🖥 VPS (systemd)

The most reliable option — full disk, no sleep, no surprises.

```bash
# 1. copy files
scp -r bot.py requirements.txt ubuntu@your-server:/opt/cheapapi-bot/

# 2. install
cd /opt/cheapapi-bot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 3. service
sudo tee /etc/systemd/system/cheapapi-bot.service > /dev/null <<'EOF'
[Unit]
Description=Cheap API Bot
After=network-online.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/cheapapi-bot
EnvironmentFile=/opt/cheapapi-bot/.env
ExecStart=/opt/cheapapi-bot/.venv/bin/python /opt/cheapapi-bot/bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now cheapapi-bot
sudo journalctl -u cheapapi-bot -f
```

---

## 🐳 Docker (any host)

Works on JustRunMy, Railway, a VPS, or your laptop.

```bash
docker build -t cheap-api-bot .
docker run -d --name cheap-api-bot \
  --restart unless-stopped \
  -e BOT_TOKEN=123456789:AA... \
  -e CHEAP_API_KEY=sk_live_... \
  -e ADMIN_IDS=5551234567 \
  -e UPI_ID=myshop@upi \
  -e SUPPORT_USERNAME=@mysupport \
  -v cheapapi_data:/app/data \
  cheap-api-bot
```

```yaml
# docker-compose.yml
services:
  bot:
    build: .
    restart: unless-stopped
    env_file: .env
    volumes:
      - ./data:/app/data
    environment:
      DB_PATH: /app/data/cheapapi_bot.db
```

---

## 📋 Cheat sheet

| Task | Command |
|---|---|
| Install deps | `pip install -r requirements.txt` |
| Run | `python bot.py` |
| Run unbuffered (see logs live) | `python -u bot.py` |
| Where's the DB? | same folder as `bot.py` |
| Change DB location | `DB_PATH=/path/to/bot.db` |
| Backup DB | `cp cheapapi_bot.db backup-$(date +%F).db` |
| Check it's alive | console me `✅ Bot is running!` |
| Kill it | `Ctrl+C` / `systemctl stop cheapapi-bot` |

### Env vars, once more

| Variable | Required | Default |
|---|---|---|
| `BOT_TOKEN` | ✅ | — |
| `CHEAP_API_KEY` | ✅ | — |
| `ADMIN_IDS` | ✅ | — |
| `UPI_ID` / `UPI_NAME` | recommended | empty |
| `SUPPORT_USERNAME` | recommended | `@yoursupport` |
| `CHANNEL_USERNAME` / `CHANNEL_ID` | if force-join on | `@yourchannel` / `0` |
| `DB_PATH` | on PaaS with a volume | `cheapapi_bot.db` |
| `CHEAP_MARKUP_INR` | optional | `0.0` |
| `PAYMENT_PREFIX` | optional | `CHEAPAPI` |
| `LOGS_CHAT_ID` | optional | empty |

> **Remember:** values go in `bot.py`'s `SETTINGS` dict **or** in env vars.
> Env always wins over the dict.

---

<div align="center">

**Pella · WispByte · JustRunMy · Render · Railway · VPS · Docker**

<sub>Pick the one that keeps your disk. Your users' balances will thank you.</sub>

</div>
