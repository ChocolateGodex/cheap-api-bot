<div align="center">

# ⚡ Deployment Guide

**Cheap API Bot — 11 platforms, click-by-click.**

[Best pick](#-best-pick) · [Compare](#-compare-all) · [Platforms](#-platform-guides) · [Troubleshooting](#-troubleshooting)

</div>

---

## ⚠️ Read this first — the SQLite trap

This bot keeps **users, wallets, orders and deposits** in `cheapapi_bot.db`
(SQLite). That file sits next to `bot.py`. **If a host wipes its filesystem on
restart, every user's balance is gone.**

Also: this bot uses **polling** (`getUpdates`), not webhooks. It needs a process
that runs forever — not a request-triggered function.

| Platform type | Works? |
|---|---|
| Always-on container / panel / VPS | ✅ yes |
| Serverless (Vercel, Cloudflare, Deno Deploy, Cloud Run) | ❌ polling needs a permanent process |
| Free web service that sleeps (Render, Koyeb) | ❌ goes offline |

---

## 🏆 Best pick

| Rank | Platform | Why |
|---|---|---|
| 🥇 | **[Bot-Hosting.net](https://bot-hosting.net)** | Free 256 MB / 512 MB disk, built for Telegram bots, **disk persists**, no card. Renew in panel every 4 days. |
| 🥈 | **[WispByte](https://wispbyte.com)** | Free 256 MB / 1 GB, panel host, **disk persists**, dead simple. |
| 🥉 | **[Oracle Cloud Always Free](https://www.oracle.com/cloud/free/)** | **Free forever VPS** — 4 ARM cores, 24 GB RAM. No sleep, no wipe. Best if you can survive signup. |
| 💎 | **[Pella](https://www.pella.app)** | Free 100 MB / 5 GB. Tight RAM but this bot idles ~50 MB. |
| 💎 | **[Railway](https://railway.com)** | $5 credit, add a volume → bulletproof. |

> **Avoid for free:** Render (sleeps + wipes disk), Koyeb (no free tier for new
> accounts), Heroku (no free dynos), Fly.io (no free tier).
> See [dead free tiers](#-dead-free-tiers-honest-list).

---

## 📊 Compare all

| Platform | Link | Free tier | Sleep? | Disk safe? | Card? | Verdict |
|---|---|---|---|---|---|---|
| **Bot-Hosting.net** | [bot-hosting.net](https://bot-hosting.net) | 256 MB RAM · 512 MB disk | ❌ always on | ✅ | No | ⭐ Best free |
| **WispByte** | [wispbyte.com](https://wispbyte.com) | 256 MB · 1 GB | ❌ | ✅ | No | ⭐ Best free |
| **Pella** | [pella.app](https://www.pella.app) | 100 MB · 5 GB | ❌ | ✅ | No | ✅ Good |
| **JustRunMy** | [justrunmy.app](https://justrunmy.app) | 0.25 GB · 0.3 GB disk | ❌ | ⚠️ backup | No | ✅ Good |
| **Leapcell** | [leapcell.io](https://leapcell.io) | 3 vCPU · 4 GB | ❌ | ⚠️ check | No | ✅ Generous |
| **Serv00** | [serv00.com](https://serv00.com) | 512 MB · 3 GB (FreeBSD) | ❌ | ✅ | No | ⚠️ FreeBSD quirks |
| **Railway** | [railway.com](https://railway.com) | $5 credit | ❌ | ✅ w/ volume | Yes | ✅ Great |
| **Render** | [render.com](https://render.com) | worker only (paid) | ⚠️ web sleeps 15m | ❌ without disk | Yes | ⚠️ paid disk needed |
| **Fly.io** | [fly.io](https://fly.io) | ❌ none | ❌ | ✅ w/ volume | Yes | 💰 ~$3/mo |
| **Heroku** | [heroku.com](https://heroku.com) | ❌ none | ❌ Eco sleeps | ✅ | Yes | 💰 ~$5/mo |
| **Oracle Cloud** | [oracle.com/cloud/free](https://www.oracle.com/cloud/free/) | 4 ARM · 24 GB **forever** | ❌ | ✅ | Yes (verify) | 🏆 Best overall |
| **Hetzner** | [hetzner.com](https://www.hetzner.com) | ❌ | ❌ | ✅ | Yes | 💰 €4/mo, excellent |
| **Any VPS** | DigitalOcean, Contabo… | ❌ | ❌ | ✅ | Yes | ✅ Full control |

---

## 🔑 The config — same for every platform

Five values. Put them in `bot.py`'s `SETTINGS` dict **or** in env vars — never both.

```ini
BOT_TOKEN=123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxx
CHEAP_API_KEY=sk_live_xxxxxxxxxxxx
ADMIN_IDS=5551234567
UPI_ID=myshop@upi
SUPPORT_USERNAME=@mysupport
```

Where to get them:

| Value | Source |
|---|---|
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather) → `/newbot` |
| `CHEAP_API_KEY` | [cheap-api.godhosting.online](https://cheap-api.godhosting.online) → Console → API Keys |
| `ADMIN_IDS` | [@userinfobot](https://t.me/userinfobot) → your numeric id |
| `UPI_ID` / `UPI_NAME` | your UPI |
| `SUPPORT_USERNAME` | `@yoursupport` |

**Start command everywhere:** `python bot.py`
**Install command everywhere:** `pip install -r requirements.txt`

---

# 🧭 Platform guides

---

## 🥇 Bot-Hosting.net

🔗 **<https://bot-hosting.net>** · Free 256 MB RAM · 0.2 vCPU · 512 MB disk · no card

> Free plan needs a **manual renewal every 4 days** in the panel. Set a reminder.

### Steps

**1.** Sign up at <https://bot-hosting.net> → verify email

**2.** Dashboard → **New Deployment** (or **Create Bot**)

**3.** Choose:
- Runtime → **Python**
- Source → **GitHub** (connect your GitHub) **or** **Archive** (upload zip)
- If GitHub: pick `ChocolateGodex/cheap-api-bot`, branch `main`
- Main file / start file → **`bot.py`**

**4.** **Startup / Command** field → set exactly:

```bash
python bot.py
```

**5.** **Environment Variables** tab → add:

```
BOT_TOKEN         = 123456789:AA...
CHEAP_API_KEY     = sk_live_...
ADMIN_IDS         = 5551234567
UPI_ID            = myshop@upi
SUPPORT_USERNAME  = @mysupport
PYTHONUNBUFFERED  = 1
```

**6.** Press **Start** / **Deploy**

**7.** Open **Console** → you should see:

```
✅ Bot is running! 100% premium button UI.
```

If you see `No module named telegram`, the dependencies didn't install. Console me run:

```bash
pip install -r requirements.txt
```

then restart.

### Tips

- **Disk persists** here — `cheapapi_bot.db` survives restarts. Good.
- Free plan expiry: panel me **Renew** button dabao har 4 din me.
- Zip upload kar rahe ho to sirf `bot.py` + `requirements.txt` + `assets/` bhejo (no `.git`, no `.db`).

---

## 🥈 WispByte

🔗 **<https://wispbyte.com>** · Free 256 MB RAM · 1 GB disk · Pterodactyl-style panel

### Steps

**1.** Sign up at <https://wispbyte.com>

**2.** **Create Server** → category: **Bots** → choose **Python** egg/runtime

**3.** Plan: **Free**

**4.** Server create hone ke baad open karo → **Startup** tab

Fill in:

| Field | Value |
|---|---|
| **Startup Command** | `python bot.py` |
| **Additional Python Packages** | `python-telegram-bot pyrogram tgcrypto httpx qrcode pillow python-dotenv` |

> "Additional Python Packages" is the reliable path — WispByte's egg may or may
> not auto-read `requirements.txt`.

**5.** **Files** tab → upload:
- `bot.py`
- `requirements.txt`
- `assets/logo.png` (optional)

**6.** **Startup → Variables** tab → add:

```
BOT_TOKEN         = 123456789:AA...
CHEAP_API_KEY     = sk_live_...
ADMIN_IDS         = 5551234567
UPI_ID            = myshop@upi
SUPPORT_USERNAME  = @mysupport
```

**7.** **Console** tab → **Start**

### Tips

- Disk persists ✅ — DB safe.
- Console me `✅ Bot is running!` dikhna chahiye.
- If `pip` fails: Console me `pip install -r requirements.txt` manually chalao.
- Egg Python 3.12 deta hai — `python-telegram-bot 20+` fine.

---

## 💎 Pella

🔗 **<https://www.pella.app>** · Free 0.1 CPU · 100 MB RAM · 5 GB disk · no card

> 100 MB RAM is tight. This bot idles at ~50 MB, so it fits — but don't run
> anything else on the same server. The **Nano plan ($3/year)** gives 256 MB and
> is genuinely worth it.

### Steps

**1.** Sign up at <https://www.pella.app>

**2.** **Create Server** → Runtime: **Python** → Plan: **Free** (or Nano)

**3.** Region: closest to your users (India → EU/US both fine)

**4.** Server ready hone pe → **File Manager** kholo

**5.** Upload: `bot.py`, `requirements.txt`

**6.** **Console** tab → run:

```bash
pip install --no-cache-dir -r requirements.txt
python bot.py
```

**7.** Agar panel **Startup Command** maange:

```bash
python bot.py
```

### Tips

- Disk persists ✅ (5 GB — sabse zyada free me).
- Pella ka console SSH/SFTP deta hai — bade uploads ke liye wahi use karo.
- RAM 100 MB hai, so `Pillow` + `pyrogram` + `httpx` sab load honge but barely.
  Agar OOM mile → Nano plan lo.

---

## 💎 JustRunMy.app

🔗 **<https://justrunmy.app>** · Free 0.15 vCPU · 0.25 GB RAM · 0.3 GB disk · 1 app · **always-on**

### Steps (Zip upload — easiest)

**1.** Zip banao — **sirf** ye files:

```
bot.py
requirements.txt
```

> No `.git`, no `__pycache__`, no `.db`.

**2.** Sign up at <https://justrunmy.app>

**3.** **Create Application** → Deployment method: **Zip**

**4.** Base image / Runtime: **Python**

**5.** Upload zip

**6.** **Environment Variables** → add the five values

**7.** **Start command**:

```bash
python bot.py
```

Agar auto-install na ho:

```bash
sh -c "pip install -r requirements.txt && python bot.py"
```

**8.** **Deploy**

### Steps (Git)

Repo connect karo → same start command → deploy.

### Steps (Docker)

Repo me pehle se `Dockerfile` hai — deployment method **Docker** chuno, kuch aur nahi karna.

### Tips

- ⚠️ Container restart pe disk reset ho sakta hai → **`cheapapi_bot.db` ka backup lo**.
- 0.3 GB disk chhota hai. `No space left on device` aaye to `__pycache__` delete karo.

---

## 🆓 Leapcell

🔗 **<https://leapcell.io>** · Free 3 vCPU · 4 GB RAM · no card

> Sabse generous free resources. Python native, Git deploy.

### Steps

**1.** Sign up at <https://leapcell.io> (GitHub se login)

**2.** **Create Service** / **New Project**

**3.** Connect GitHub → select `cheap-api-bot`

**4.** Runtime: **Python**

**5.** **Build command**:

```bash
pip install -r requirements.txt
```

**6.** **Start command**:

```bash
python bot.py
```

**7.** **Environment Variables** → add the five values

**8.** **Deploy**

### Tips

- 4 GB RAM = zero memory worries.
- Disk persistence platform ke plan pe depend karta hai — deploy ke baad check
  karo ki `cheapapi_bot.db` restart ke baad bacha hai. Backup script chalao.
- Bot ko HTTP port ki zarurat nahi — agar panel "port" maange, koi bhi value
  (like `8080`) daal do, bot use nahi karta.

---

## 🆓 Serv00

🔗 **<https://serv00.com>** · Free FreeBSD shell · 512 MB RAM · 3 GB SSD · SSH access

> Real shell access, free forever. But it's **FreeBSD**, so a couple of packages
> need care.

### Steps

**1.** Sign up at <https://serv00.com> — approval me time lag sakta hai

**2.** SSH karo:

```bash
ssh youruser@s1.serv00.com
```

**3.** Python setup:

```bash
mkdir -p ~/cheapapi && cd ~/cheapapi
python3.11 -m venv .venv
.venv/bin/pip install --upgrade pip
```

**4.** Upload files (local se):

```bash
scp bot.py requirements.txt youruser@s1.serv00.com:~/cheapapi/
```

**5.** Install:

```bash
cd ~/cheapapi
.venv/bin/pip install -r requirements.txt
```

**6.** `.env` banao:

```bash
nano .env
```

```
BOT_TOKEN=...
CHEAP_API_KEY=...
ADMIN_IDS=...
UPI_ID=...
SUPPORT_USERNAME=@mysupport
```

**7.** Test run:

```bash
.venv/bin/python bot.py
```

**8.** Background me chalao (SSH band hone pe bhi chale):

```bash
pkg install tmux    # ya: use `screen`
tmux new -s bot
.venv/bin/python bot.py
# Ctrl+B, D  → detach
```

Ya `cron` se `@reboot` pe start karo.

### Tips

- `tgcrypto` FreeBSD pe compile nahi hota → `requirements.txt` se hata do,
  bot bina uske bhi chalta hai (bas thoda slow encrypt/decrypt).
- Disk persists ✅ — 3 GB.
- Serv00 idle processes ko kill karta hai — tmux/screen use karna zaruri hai.

---

## 🟡 Railway

🔗 **<https://railway.com>** · $5 free credit · volume support

### Steps (CLI — fastest)

**1.** Install CLI:

```bash
npm i -g @railway/cli
```

**2.** Login + init:

```bash
railway login
railway init
```

**3.** Env vars:

```bash
railway variables set BOT_TOKEN=123456789:AA...
railway variables set CHEAP_API_KEY=sk_live_...
railway variables set ADMIN_IDS=5551234567
railway variables set UPI_ID=myshop@upi
railway variables set SUPPORT_USERNAME=@mysupport
```

**4.** Volume (warna DB wipe hoga):

```bash
railway volume add --mount-path /data
railway variables set DB_PATH=/data/cheapapi_bot.db
```

**5.** Deploy:

```bash
railway up
```

### Steps (Dashboard)

**1.** <https://railway.com> → **New Project** → **Deploy from GitHub repo**

**2.** Repo select karo — `railway.json` auto-read hoga

**3.** **Variables** tab → five values + `DB_PATH=/data/cheapapi_bot.db`

**4.** **Settings → Volumes → New Volume** → mount at **`/data`**

**5.** Deploy

### Tips

- `railway.json` already repo me hai (`startCommand: python bot.py`)
- `runtime.txt` Python 3.12 pin karta hai
- Volume ke bina **har deploy pe users gayab** — mat bhoolna

---

## 🟠 Render

🔗 **<https://render.com>** · worker = paid · free web service **sleeps + wipes**

> **Honest warning:** Render's free *web service* sleeps after 15 minutes and
> loses the filesystem on every deploy. A polling bot on it will be offline half
> the time and lose all balances. **Use a paid worker + disk, or pick another
> platform.**

### Steps (Blueprint — recommended)

**1.** <https://render.com> → **New** → **Blueprint**

**2.** Connect repo — `render.yaml` auto-detect ho jayega

**3.** **Apply** → Render creates the worker + 1 GB disk

**4.** **Environment** → five values bharo (`sync: false` wali)

**5.** Deploy

### Steps (Manual)

**1.** **New** → **Worker** (not Web Service)

**2.** Repo connect → Runtime **Python 3**

**3.** Build: `pip install -r requirements.txt`
   Start: `python bot.py`

**4.** **Environment** → five values + `DB_PATH=/var/data/cheapapi_bot.db`

**5.** **Disks** → **Add Disk** → mount `/var/data`, size 1 GB

**6.** Deploy

### Why worker?

A worker has no HTTP port, never idles for lack of traffic, and is exactly what a
polling bot is. A Web Service would need a dummy HTTP server — pointless.

### Cost

Worker `starter` ≈ $7/mo + disk ~$0.25/GB. If that's too much, use Bot-Hosting
or a VPS.

---

## 🔵 Fly.io

🔗 **<https://fly.io>** · no free tier (~$3/mo for 512 MB)

### Steps

**1.** Install `flyctl`:

```bash
curl -L https://fly.io/install.sh | sh
```

**2.** Login (card required now):

```bash
fly auth signup
```

**3.** Repo folder me:

```bash
fly launch --no-deploy
```

Prompts:
- App name → `cheapapi-bot`
- Region → `bom` (Mumbai) or `sin` (Singapore)
- Postgres/Redis → **No**
- Deploy now → **No**

**4.** Volume banao (DB ke liye):

```bash
fly volumes create bot_data --size 1 --region bom
```

**5.** `fly.toml` me add karo:

```toml
[mounts]
  source = "bot_data"
  destination = "/app/data"

[env]
  DB_PATH = "/app/data/cheapapi_bot.db"
```

**6.** Secrets:

```bash
fly secrets set BOT_TOKEN=123456789:AA... \
  CHEAP_API_KEY=sk_live_... \
  ADMIN_IDS=5551234567 \
  UPI_ID=myshop@upi \
  SUPPORT_USERNAME=@mysupport
```

**7.** Deploy:

```bash
fly deploy
fly logs
```

### Tips

- `fly launch` repo ka `Dockerfile` use karega ✅
- No HTTP service chahiye → `fly.toml` me `[http_service]` block **hata do**
- `auto_stop_machines` ko `false` karo warna bot so jayega:

```toml
auto_stop_machines = false
min_machines_running = 1
```

---

## 🟣 Heroku

🔗 **<https://heroku.com>** · no free dynos (~$5/mo Eco)

### Steps

**1.** Install CLI:

```bash
brew install heroku/brew/heroku     # mac
# or: https://devcenter.heroku.com/articles/heroku-cli
```

**2.** Login:

```bash
heroku login
```

**3.** Create app:

```bash
heroku create cheapapi-bot
```

**4.** Add a database-safe stack + buildpack:

```bash
heroku buildpacks:set heroku/python
```

**5.** Config vars:

```bash
heroku config:set BOT_TOKEN=123456789:AA...
heroku config:set CHEAP_API_KEY=sk_live_...
heroku config:set ADMIN_IDS=5551234567
heroku config:set UPI_ID=myshop@upi
heroku config:set SUPPORT_USERNAME=@mysupport
```

**6.** `Procfile` already hai (`worker: python bot.py`) — deploy:

```bash
git push heroku main
```

**7.** Scale the worker (not web):

```bash
heroku ps:scale web=0 worker=1
```

**8.** Logs:

```bash
heroku logs --tail
```

### Tips

- Heroku dynos ka filesystem **ephemeral** hai — restart pe DB khatam.
  Heroku Postgres use karna padega (bot SQLite-only hai). **Isliye Heroku avoid
  karo** unless you don't mind losing balances.
- Eco dynos sleep after 30 min inactivity.

---

## 🏆 Oracle Cloud — Always Free VPS

🔗 **<https://www.oracle.com/cloud/free/>** · 4 ARM cores · 24 GB RAM · **free forever**

> The best genuinely-free option. Real VM, no sleep, no wipe, full root.
> Signup is strict (card for verification, never charged on Always Free).

### Steps

**1.** Sign up at <https://www.oracle.com/cloud/free/>

**2.** Region chuno: **Mumbai (ap-mumbai-1)** for lowest latency from India

**3.** **Create Instance**:
- Shape: **VM.Standard.A1.Flex** (Ampere ARM)
- OCPU: 1 · RAM: 6 GB (up to 4 cores / 24 GB allowed)
- Image: **Ubuntu 22.04**
- Boot volume: 50 GB
- SSH key upload karo

**4.** Instance ready → note the **public IP**

**5.** SSH:

```bash
ssh ubuntu@YOUR_IP
```

**6.** Setup:

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip
mkdir -p /opt/cheapapi-bot && cd /opt/cheapapi-bot
```

**7.** Transfer files from your laptop:

```bash
scp bot.py requirements.txt ubuntu@YOUR_IP:/opt/cheapapi-bot/
```

**8.** Install:

```bash
cd /opt/cheapapi-bot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**9.** `.env`:

```bash
nano .env
```

```
BOT_TOKEN=123456789:AA...
CHEAP_API_KEY=sk_live_...
ADMIN_IDS=5551234567
UPI_ID=myshop@upi
SUPPORT_USERNAME=@mysupport
```

**10.** systemd service:

```bash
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
```

**11.** Logs:

```bash
sudo journalctl -u cheapapi-bot -f
```

### Tips

- Oracle free instances **reclaim** kar sakta hai if idle — bot chal raha hai so fine.
- Security list me port 22 open rakho; bot ke liye koi inbound port nahi chahiye.
- Nightly backup:

```bash
crontab -e
# add:
0 3 * * * cp /opt/cheapapi-bot/cheapapi_bot.db /opt/cheapapi-bot/backup-$(date +\%F).db
```

---

## 🐳 Any VPS (Hetzner, DigitalOcean, Contabo…)

Same as Oracle steps — bas SSH user `root` ya `debian` hoga.

| Provider | Link | Cheapest |
|---|---|---|
| **Hetzner** | [hetzner.com](https://www.hetzner.com/cloud) | €4.35/mo (2 GB) — best value |
| **DigitalOcean** | [digitalocean.com](https://www.digitalocean.com) | $4/mo |
| **Contabo** | [contabo.com](https://contabo.com) | €4.50/mo (8 GB!) |
| **LightNode** | [lightnode.com](https://www.lightnode.com) | $7/mo |
| **RackNerd** | [racknerd.com](https://www.racknerd.com) | $11/year |

Docker wala shortcut:

```bash
docker run -d --name cheap-api-bot --restart unless-stopped \
  -e BOT_TOKEN=... -e CHEAP_API_KEY=... -e ADMIN_IDS=... \
  -e UPI_ID=... -e SUPPORT_USERNAME=@mysupport \
  -v cheapapi_data:/app/data \
  $(docker build -q .)
```

Ya compose:

```bash
docker compose up -d
docker compose logs -f
```

---

## ☠️ Dead free tiers (honest list)

Roz "free hosting" articles purane ho jate hain. Ye **2026 me free nahi hain**:

| Platform | Status |
|---|---|
| **Heroku** | Free dynos killed Nov 2022. Eco = $5/mo |
| **Fly.io** | No free tier for new accounts. $1 trial, 7 days |
| **Koyeb** | Free instance sleeps after 1h; new accounts not accepted on free plan |
| **PythonAnywhere** | Free tier cut Jan 2026 (no always-on tasks) |
| **Render** | Free = web service only → sleeps 15 min + wipes disk |
| **Glitch / Cyclic / Deta** | Shut down |
| **Replit** | Free repls sleep; Deployments are paid |
| **Serverless (Vercel, Cloudflare Workers, Deno Deploy, Cloud Run)** | Mechanically impossible — this bot polls, it doesn't serve HTTP |

> If a blog says "free forever", assume it's outdated until you check the
> provider's own pricing page.

---

## 🔧 Troubleshooting

| Symptom | Fix |
|---|---|
| `No module named telegram` | `pip install -r requirements.txt` |
| `BOT_TOKEN missing` | Env var set karo, ya `bot.py` ke `SETTINGS` dict me bharo |
| Bot online but silent | Token galat, ya same token do jagah chal raha hai (polling conflict) |
| `Conflict: terminated by other getUpdates` | Purana process band karo — ek token, ek process |
| `No space left on device` | `__pycache__`, `*.db-journal` delete karo |
| Users' balance reset after deploy | Disk wipe hua — volume/disk attach karo (Railway `/data`, Render `/var/data`) |
| OOM / killed at startup | RAM kam hai — `Pillow`/`pyrogram` heavy hain; Pella Nano ya WispByte lo |
| `database is locked` | WAL mode on hai, phir bhi aaye to `DB_PATH` network drive pe na rakho |
| Bot dies every few days | Free plan renewal (Bot-Hosting: har 4 din) |

### Health check

```bash
# console me ye line aaye to bot up hai
✅ Bot is running! 100% premium button UI.
```

Telegram pe `/start` bhejo — reply aaya to sab theek.

### Backup (kabhi bhi, kahin bhi)

```bash
cp cheapapi_bot.db backup-$(date +%F).db
```

Ya bot ke andar: **Admin panel → Backup** button → Telegram pe file aa jayegi.

---

## 📁 Config files in this repo

| File | Kiske liye |
|---|---|
| `render.yaml` | Render blueprint (worker + 1 GB disk) |
| `railway.json` | Railway build/deploy |
| `Dockerfile` | Any Docker host + Fly.io |
| `docker-compose.yml` | Local / VPS with volume |
| `runtime.txt` | Python 3.12 pin (Nixpacks, Render) |
| `Procfile` | Heroku / buildpack hosts (`worker: python bot.py`) |
| `app.json` | One-click deploy metadata |
| `.dockerignore` | Secrets + DB image me na jaye |

---

<div align="center">

### 🏆 TL;DR

**Free & reliable** → [Bot-Hosting.net](https://bot-hosting.net) or [WispByte](https://wispbyte.com)
<br>
**Free & powerful** → [Oracle Cloud Always Free](https://www.oracle.com/cloud/free/)
<br>
**Paid & bulletproof** → [Railway](https://railway.com) or [Hetzner](https://www.hetzner.com/cloud)

<sub>Pick a host that keeps your disk. Your users' balances will thank you.</sub>

</div>
