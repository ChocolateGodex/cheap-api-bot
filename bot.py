import os

try:
    from dotenv import load_dotenv as _load_dotenv
    _load_dotenv()
except Exception:
    pass

SETTINGS = {
    "BOT_TOKEN": "",
    "BOT_USERNAME": "",
    "CHEAP_API_KEY": "",
    "ADMIN_IDS": "",
    "ADMIN_USERNAMES": "",
    "SUPPORT_USERNAME": "@yoursupport",
    "CHANNEL_USERNAME": "@yourchannel",
    "CHANNEL_ID": "",
    "LOGS_CHAT_ID": "",
    "BOT_NAME": "Cheap API Bot",
    "UPI_ID": "",
    "UPI_NAME": "",
    "UPI2_ID": "",
    "UPI2_NAME": "",
    "PAYMENT_PREFIX": "CHEAPAPI",
    "CHEAP_API_BASE": "https://cheap-api.godhosting.online/v1",
    "CHEAP_MARKUP_INR": "0.0",
    "DEFAULT_ACCOUNT_PRICE": "25.0",
    "DB_PATH": "cheapapi_bot.db",
    "GMAIL_EMAIL": "",
    "GMAIL_PASSWORD": "",
    "GMAIL2_EMAIL": "",
    "GMAIL2_PASSWORD": "",
    "MENU_VIDEO_URL": "",
    "MENU_VIDEO_FILE_ID": "",
}


def CFG(key: str, default: str = "") -> str:
    env = (os.getenv(key) or "").strip()
    if env:
        return env
    val = SETTINGS.get(key, "")
    if val is None:
        return default
    val = str(val).strip()
    return val if val else default

import re
import html
import json
import logging
import sqlite3
import secrets
import string
import asyncio
import imaplib
import email
import time
import httpx
import threading
import csv
from email.header import decode_header
from io import BytesIO, StringIO
from datetime import datetime
from typing import Optional
import uuid

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputFile, Message, Bot
from telegram.constants import ParseMode
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, ChatJoinRequestHandler, filters, ContextTypes
)
from telegram.error import BadRequest

import qrcode
from PIL import Image

from pyrogram import Client, filters as pyro_filters
from pyrogram.handlers import MessageHandler as PyroMessageHandler
from pyrogram.errors import (
    PhoneCodeInvalid, PhoneCodeExpired, SessionPasswordNeeded,
    FloodWait, PhoneNumberInvalid, PhoneNumberBanned
)

BOT_TOKEN     = CFG("BOT_TOKEN", "").strip()

if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN missing. Fill it in the SETTINGS dict at the top of bot.py, or set the BOT_TOKEN env var.")
BOT_NAME      = (CFG("BOT_NAME", "Cheap API Bot")).strip()
BOT_TAGLINE   = "Telegram Accounts Store · Lite"
BOT_VERSION   = "4.4-lite"

CHANNEL_USERNAME  = (CFG("CHANNEL_USERNAME", "@yourtgchannel")).strip()
CHANNEL_ID        = int((CFG("CHANNEL_ID", "0")).strip() or 0)
FORCE_SUB         = True

ADMIN_IDS = [
    int(x.strip())
    for x in (CFG("ADMIN_IDS", "")).replace(";", ",").split(",")
    if x.strip().lstrip("-").isdigit()
]
ADMIN_USERNAMES = [
    u.strip().lstrip("@")
    for u in (CFG("ADMIN_USERNAMES", "")).split(",")
    if u.strip()
]

SUPPORT_USERNAME = (CFG("SUPPORT_USERNAME", "@yoursupport")).strip()

CURRENCY_SYMBOL = "₹"
UPI_ID        = (CFG("UPI_ID", "")).strip()
UPI_NAME      = (CFG("UPI_NAME", "")).strip()

UPI2_ID       = (CFG("UPI2_ID", "")).strip()
UPI2_NAME     = (CFG("UPI2_NAME", "")).strip()
PAYMENT_PREFIX  = (CFG("PAYMENT_PREFIX", "CHEAPAPI")).strip()
MIN_DEPOSIT     = 10
PLATFORM_FEE    = 0.99
RESELLER_PRICE  = 150.0

GMAIL_EMAIL     = CFG("GMAIL_EMAIL", "supplier@example.com").strip()
GMAIL_PASSWORD  = CFG("GMAIL_PASSWORD", "").strip().replace(" ", "")
GMAIL2_EMAIL    = CFG("GMAIL2_EMAIL", "").strip()
GMAIL2_PASSWORD = CFG("GMAIL2_PASSWORD", "").strip().replace(" ", "")

MANUAL_DEPOSIT_APPROVAL = False

LOGS_CHAT_ID  = (CFG("LOGS_CHAT_ID", "")).strip()

LOG_EVENTS = {
    "user_join":     False,
    "deposit":       True,
    "account_added": False,
    "purchase":      True,
    "otp":           True,
    "admin":         False,
}

NOTIFY_ADMINS = True

DEPOSIT_NOTIFY_EXTRA = []

REFERRAL_PERCENT = 5.0
BOT_USERNAME = (CFG("BOT_USERNAME", "")).strip().lstrip("@")
REFERRAL_REWARD_INR = 0.0
REFERRAL_MIN_CLAIM = 0

DAILY_REWARD_BASE         = 0.40
DAILY_REWARD_STREAK_BONUS = 0.0
DAILY_REWARD_MAX          = 0.40

CHANNEL_ANNOUNCE = True

VIP_TIERS = [
    {"name": "Bronze",       "min_spent": 0},
    {"name": "Silver",       "min_spent": 250},
    {"name": "Gold",         "min_spent": 750},
    {"name": "Platinum VIP", "min_spent": 2000},
]

LOW_STOCK_ALERT = 3

ALLOW_SUPPORT_TICKETS = True

DEFAULT_API_ID = 0
DEFAULT_API_HASH = ""

DEFAULT_ACCOUNT_PRICE = float(CFG("DEFAULT_ACCOUNT_PRICE", "25.0"))

MAINTENANCE_MODE = False

CHEAP_API_BASE = CFG("CHEAP_API_BASE", "https://cheap-api.godhosting.online/v1").rstrip("/")
CHEAP_API_KEY = CFG("CHEAP_API_KEY", "").strip()
assert CHEAP_API_BASE.startswith("http"), "CHEAP_API_BASE must be a full URL"
try:
    CHEAP_MARKUP_INR = float(CFG("CHEAP_MARKUP_INR", "0.0"))
except (TypeError, ValueError):
    CHEAP_MARKUP_INR = 0.0
_cheap_cache = {}
CHEAP_CACHE_TTL = 60.0
CHEAP_COUNTRIES_PAGE_SIZE = 20
CHEAP_ACCOUNTS_PAGE_SIZE = 50
CHEAP_MAX_OFFERS_PER_COUNTRY = 18
CHEAP_MAX_PAGES = 50

CHEAP_COUNTRY_SCAN_PAGES = 30
CHEAP_COUNTRY_SCAN_PER_PAGE = 100
CHEAP_COUNTRY_SCAN_CONCURRENCY = 8
_CHEAP_ALLOW_ORDER_POST = False

CHEAP_ORIGINS = (
    ("phishing", "Phishing"),
    ("autoreg", "Auto-register"),
    ("resale", "Resale"),
    ("brute", "Brute"),
    ("stealer", "Stealer"),
    ("self_registration", "Self registration"),
    ("retrieve_via_support", "Retrieved via support"),
    ("personal", "Personal"),
)
CHEAP_ORIGIN_VALUES = tuple(v for v, _ in CHEAP_ORIGINS)

SERVER_COUNTRY_NAMES = {
    "IN": "India", "US": "USA", "GB": "UK", "CA": "Canada", "ID": "Indonesia",
    "PH": "Philippines", "BD": "Bangladesh", "PK": "Pakistan", "RU": "Russia",
    "BR": "Brazil", "NG": "Nigeria", "VN": "Vietnam", "DE": "Germany",
    "FR": "France", "AE": "UAE", "TR": "Turkey", "MX": "Mexico",
    "AU": "Australia", "EG": "Egypt", "TH": "Thailand", "UA": "Ukraine",
    "PL": "Poland", "IT": "Italy", "ES": "Spain", "MY": "Malaysia",
    "SA": "Saudi Arabia", "AR": "Argentina", "ZA": "South Africa",
    "MM": "Myanmar", "LK": "Sri Lanka", "CN": "China", "JP": "Japan",
    "KR": "South Korea", "SG": "Singapore", "HK": "Hong Kong", "TW": "Taiwan",
    "NL": "Netherlands", "BE": "Belgium", "SE": "Sweden", "NO": "Norway",
    "FI": "Finland", "DK": "Denmark", "CH": "Switzerland", "AT": "Austria",
    "PT": "Portugal", "GR": "Greece", "RO": "Romania", "CZ": "Czechia",
    "HU": "Hungary", "IE": "Ireland", "NZ": "New Zealand", "CL": "Chile",
    "CO": "Colombia", "PE": "Peru", "VE": "Venezuela", "EC": "Ecuador",
    "BO": "Bolivia", "UY": "Uruguay", "PY": "Paraguay", "CR": "Costa Rica",
    "PA": "Panama", "GT": "Guatemala", "HN": "Honduras", "SV": "El Salvador",
    "DO": "Dominican Republic", "CU": "Cuba", "PR": "Puerto Rico",
    "IQ": "Iraq", "IR": "Iran", "SY": "Syria", "YE": "Yemen", "JO": "Jordan",
    "LB": "Lebanon", "IL": "Israel", "KW": "Kuwait", "QA": "Qatar",
    "BH": "Bahrain", "OM": "Oman", "AF": "Afghanistan", "NP": "Nepal",
    "BT": "Bhutan", "MV": "Maldives", "KH": "Cambodia", "LA": "Laos",
    "MM": "Myanmar", "BN": "Brunei", "TL": "Timor-Leste", "MN": "Mongolia",
    "KZ": "Kazakhstan", "UZ": "Uzbekistan", "TM": "Turkmenistan",
    "KG": "Kyrgyzstan", "TJ": "Tajikistan", "AZ": "Azerbaijan",
    "AM": "Armenia", "GE": "Georgia", "BY": "Belarus", "MD": "Moldova",
    "RS": "Serbia", "HR": "Croatia", "BA": "Bosnia", "SI": "Slovenia",
    "SK": "Slovakia", "BG": "Bulgaria", "AL": "Albania", "MK": "North Macedonia",
    "ME": "Montenegro", "XK": "Kosovo", "EE": "Estonia", "LV": "Latvia",
    "LT": "Lithuania", "IS": "Iceland", "MT": "Malta", "CY": "Cyprus",
    "MA": "Morocco", "DZ": "Algeria", "TN": "Tunisia", "LY": "Libya",
    "SD": "Sudan", "ET": "Ethiopia", "KE": "Kenya", "TZ": "Tanzania",
    "UG": "Uganda", "GH": "Ghana", "CI": "Ivory Coast", "SN": "Senegal",
    "CM": "Cameroon", "AO": "Angola", "MZ": "Mozambique", "ZW": "Zimbabwe",
    "BW": "Botswana", "NA": "Namibia", "ZM": "Zambia", "RW": "Rwanda",
}
SERVER_DIAL_CODES = {
    "US": "1", "CA": "1", "RU": "7", "KZ": "7", "EG": "20", "ZA": "27",
    "GR": "30", "NL": "31", "BE": "32", "FR": "33", "ES": "34", "HU": "36",
    "IT": "39", "RO": "40", "CH": "41", "AT": "43", "GB": "44", "UK": "44",
    "DK": "45", "SE": "46", "NO": "47", "PL": "48", "DE": "49", "PE": "51",
    "MX": "52", "CU": "53", "AR": "54", "BR": "55", "CL": "56", "CO": "57",
    "VE": "58", "MY": "60", "AU": "61", "ID": "62", "PH": "63", "NZ": "64",
    "SG": "65", "TH": "66", "JP": "81", "KR": "82", "VN": "84", "CN": "86",
    "TR": "90", "IN": "91", "PK": "92", "AF": "93", "LK": "94", "MM": "95",
    "IR": "98", "MA": "212", "DZ": "213", "TN": "216", "LY": "218", "GM": "220",
    "SN": "221", "MR": "222", "ML": "223", "GN": "224", "CI": "225", "BF": "226",
    "NE": "227", "TG": "228", "BJ": "229", "MU": "230", "LR": "231", "SL": "232",
    "GH": "233", "NG": "234", "TD": "235", "CF": "236", "CM": "237", "CV": "238",
    "ST": "239", "GQ": "240", "GA": "241", "CG": "242", "CD": "243", "AO": "244",
    "GW": "245", "SC": "248", "SD": "249", "RW": "250", "ET": "251", "SO": "252",
    "DJ": "253", "KE": "254", "TZ": "255", "UG": "256", "BI": "257", "MZ": "258",
    "ZM": "260", "MG": "261", "RE": "262", "ZW": "263", "NA": "264", "MW": "265",
    "LS": "266", "BW": "267", "SZ": "268", "KM": "269", "ER": "291", "AW": "297",
    "FO": "298", "GL": "299", "PT": "351", "LU": "352", "IE": "353", "IS": "354",
    "AL": "355", "MT": "356", "CY": "357", "FI": "358", "BG": "359", "LT": "370",
    "LV": "371", "EE": "372", "MD": "373", "AM": "374", "BY": "375", "AD": "376",
    "MC": "377", "SM": "378", "UA": "380", "RS": "381", "ME": "382", "XK": "383",
    "HR": "385", "SI": "386", "BA": "387", "MK": "389", "CZ": "420", "SK": "421",
    "LI": "423", "BZ": "501", "GT": "502", "SV": "503", "HN": "504", "NI": "505",
    "CR": "506", "PA": "507", "PM": "508", "HT": "509", "GP": "590", "BO": "591",
    "GY": "592", "EC": "593", "GF": "594", "PY": "595", "MQ": "596", "SR": "597",
    "UY": "598", "CW": "599", "TL": "670", "BN": "673", "NR": "674", "PG": "675",
    "TO": "676", "SB": "677", "VU": "678", "FJ": "679", "PW": "680", "WF": "681",
    "CK": "682", "NU": "683", "WS": "685", "KI": "686", "NC": "687", "TV": "688",
    "PF": "689", "TK": "690", "FM": "691", "MH": "692", "KP": "850", "HK": "852",
    "MO": "853", "KH": "855", "LA": "856", "BD": "880", "TW": "886", "MV": "960",
    "LB": "961", "JO": "962", "SY": "963", "IQ": "964", "KW": "965", "SA": "966",
    "YE": "967", "OM": "968", "PS": "970", "AE": "971", "IL": "972", "BH": "973",
    "QA": "974", "BT": "975", "MN": "976", "NP": "977", "TJ": "992", "TM": "993",
    "AZ": "994", "GE": "995", "KG": "996", "UZ": "998",
}

def normalize_phone_e164(phone: str, country: str = "") -> str:

    if not phone:
        return ""
    s = str(phone).strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if not s:
        return ""
    if s.startswith("+") and any(ch.isdigit() for ch in s):
        return s
    digits = "".join(ch for ch in s if ch.isdigit())
    if not digits:
        return str(phone).strip()
    dial = SERVER_DIAL_CODES.get((country or "").upper(), "")
    if dial and digits.startswith(dial) and len(digits) > len(dial) + 6:
        return f"+{digits}"
    if dial and not digits.startswith(dial):
        return f"+{dial}{digits}"
    return f"+{digits}"

def mask_phone_for_log(phone: str) -> str:

    if not phone:
        return "—"
    s = str(phone).strip()
    digits = "".join(ch for ch in s if ch.isdigit())
    if not digits:
        return "—"
    iso = country_from_phone(s)
    dial = SERVER_DIAL_CODES.get(iso or "", "")
    if dial and digits.startswith(dial):
        rest = len(digits) - len(dial)
        return f"+{dial}{'*' * max(rest, 4)}"
    keep = min(3, len(digits))
    return f"+{digits[:keep]}{'*' * max(len(digits) - keep, 4)}"

def country_from_phone(phone: str) -> str:

    if not phone:
        return ""
    s = str(phone).strip()
    digits = "".join(ch for ch in s if ch.isdigit())
    if not digits:
        return ""

    if digits.startswith("00") and len(digits) > 8:
        digits = digits[2:]
    elif digits.startswith("011") and len(digits) > 9:
        digits = digits[3:]

    pairs = sorted(
        ((str(d), iso) for iso, d in SERVER_DIAL_CODES.items() if d),
        key=lambda x: (-len(x[0]), x[0]),
    )
    for dial, iso in pairs:
        if digits.startswith(dial) and len(digits) >= len(dial) + 6:
            return iso
    return ""

DB_PATH = (CFG("DB_PATH", "cheapapi_bot.db")).strip()

PREMIUM_EMOJI_PACKS = [
    "adaptiveqp_by_emsetbot",
    "UI_Icons",
    "JoinNowBlcagentsAgentsforceOutline",
    "CPT_Emoji",
    "FlagsEmoji2024",
    "RestrictedEmoji",
]
FLAG_EMOJI_PACK = "FlagsEmoji2024"
PREMIUM_EMOJI_MAP = {}
PREMIUM_EMOJI_NORMALIZED = {}
PREMIUM_EMOJI_READY = False
_PREMIUM_EMOJI_RE = None

PREMIUM_EMOJI_SYNONYMS = {

    "👋": "✋",
    "👥": "👤",
    "🆔": "🪪",

    "📦": "📋",
    "🗂": "📋",
    "📁": "📋",
    "📂": "📋",
    "💾": "📋",
    "🧾": "📑",
    "📜": "📃",
    "🛍": "🛒",
    "🛍️": "🛒",
    "🏪": "🛒",

    "💵": "💰",
    "💴": "💰",
    "💶": "💰",
    "💷": "💰",
    "💳": "💰",

    "🏠": "🏡",
    "🔙": "⬅",
    "🔚": "⬅",
    "⬅️": "⬅",
    "➡️": "➡",
    "⬆️": "⬆",
    "⬇️": "⬇",
    "↩️": "↩",
    "«": "⬅",
    "»": "➡",

    "🆘": "❗",
    "⚠️": "❗",
    "⚠": "❗",
    "🔴": "❌",
    "🟥": "❌",
    "🗑️": "❌",
    "🗑": "❌",

    "🔐": "🔒",
    "🔓": "🔑",
    "🛡": "🔒",

    "⏳": "⌛",
    "⏱": "⏰",
    "⏲️": "⏰",

    "📧": "📩",
    "📨": "📩",
    "📤": "📩",
    "📥": "📩",
    "📮": "📩",
    "💬": "📩",

    "🎉": "🎁",
    "🎊": "🎁",
    "🎟": "🎁",
    "🎫": "🎁",
    "🏆": "👑",
    "🌱": "✨",
    "🟡": "⭐",
    "🟠": "⭐",
    "🌟": "⭐",
    "🧠": "✨",
    "🚨": "❗",

    "📊": "📈",
    "📉": "📈",
    "🌐": "🌍",
    "🌎": "🌍",
    "🌏": "🌍",
    "🗺": "🌍",
    "📢": "🔔",
    "📣": "🔔",
    "🚀": "✈️",
    "♻️": "🔄",
    "♻": "🔄",

    "🎣": "⭐",
    "🖱": "⚙",
    "🖱️": "⚙",
    "🔍": "🔎",
    "🔃": "🔄",
    "📱": "📲",
}

WELCOME_TEXT = (
    "<blockquote>"
    "✨ <b>Welcome, {name}!</b>\n"
    "🪪 <b>ID:</b>  <code>{id}</code>\n"
    "💰 <b>Wallet:</b>  <b>{currency}{balance}</b>\n"
    "⚡ <b>Live stock:</b>  <b>{stock}</b>\n"
    "<i>🔒 Secure  ·  📲 Instant OTP</i>"
    "</blockquote>"
)

TERMS_TEXT = (
    "📜 <b>Terms of Service</b>\n"
    "<i>By using this bot you agree to all terms below.</i>\n\n"
    "<b>1. No Refunds</b>\n"
    "All sales are final. No refunds under any circumstances.\n\n"
    "<b>2. Sub-₹25 Rule</b>\n"
    "Accounts priced below ₹25 carry no warranty for login failures or missing codes.\n\n"
    "<b>3. No Re-logins</b>\n"
    "Sessions are permanently closed after purchase. One login only.\n\n"
    "<b>4. Premium Accounts</b>\n"
    "Cheap quality accounts may last only 1–2 days. Buy at your own risk. No refunds.\n\n"
    "<b>5. No Longevity Guarantee</b>\n"
    "We do not guarantee account lifespan, 2FA status or spam block status.\n\n"
    "<b>6. Liability</b>\n"
    "Use at your own risk. We are not responsible for loss of funds or accounts.\n\n"
    "<i>Developed by - 3 Bro's 🗿</i>"
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

try:
    from zoneinfo import ZoneInfo
    _IST = ZoneInfo("Asia/Kolkata")
except Exception:
    from datetime import timezone, timedelta
    _IST = timezone(timedelta(hours=5, minutes=30))

def ist_now() -> datetime:
    return datetime.now(_IST)

def ist_today() -> str:
    return ist_now().strftime("%Y-%m-%d")

def ist_fmt(dt=None, fmt: str = "%d %b %Y, %I:%M %p IST") -> str:
    if dt is None:
        dt = ist_now()
    else:
        try:
            if getattr(dt, "tzinfo", None) is None:
                from datetime import timezone as _tz
                dt = dt.replace(tzinfo=_tz.utc).astimezone(_IST)
            else:
                dt = dt.astimezone(_IST)
        except Exception:
            pass
    try:
        return dt.strftime(fmt)
    except Exception:
        return str(dt)

def ist_week_start() -> str:

    d = ist_now().date()

    monday = d.toordinal() - d.weekday()
    from datetime import date as _date
    return _date.fromordinal(monday).strftime("%Y-%m-%d")

_http_client = None
_setting_cache = {}
_SETTING_CACHE_TTL = 2.0

def get_db():
    conn = sqlite3.connect(
        DB_PATH,
        check_same_thread=False,
        timeout=8.0,
    )
    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=8000")
    conn.execute("PRAGMA temp_store=MEMORY")
    conn.execute("PRAGMA cache_size=-12000")
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT DEFAULT '',
        first_name TEXT DEFAULT '',
        balance REAL DEFAULT 0.0,
        referred_by INTEGER DEFAULT NULL,
        total_spent REAL DEFAULT 0.0,
        total_orders INTEGER DEFAULT 0,
        is_banned INTEGER DEFAULT 0,
        joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS tg_accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        phone TEXT NOT NULL UNIQUE,
        session_string TEXT NOT NULL,
        api_id INTEGER DEFAULT 2040,
        api_hash TEXT DEFAULT '',
        price REAL DEFAULT 25.0,
        usd_price REAL DEFAULT 0.25,
        country TEXT DEFAULT 'India',
        flag_emoji TEXT DEFAULT '🇮🇳',
        account_type TEXT DEFAULT 'fresh',
        age_months INTEGER DEFAULT 0,
        is_sold INTEGER DEFAULT 0,
        sold_to INTEGER DEFAULT NULL,
        sold_at TIMESTAMP DEFAULT NULL,
        otp_forward_to INTEGER DEFAULT NULL,
        otp_count INTEGER DEFAULT 0,
        is_logged_in INTEGER DEFAULT 0,
        two_fa_password TEXT DEFAULT '',
        is_monitoring INTEGER DEFAULT 0,
        has_2fa INTEGER DEFAULT 0,
        quality_tag TEXT DEFAULT 'Standard',
        bio TEXT DEFAULT '',
        server_tier TEXT DEFAULT 'main',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        order_id TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        product_id INTEGER DEFAULT 0,
        amount REAL NOT NULL,
        delivered_data TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS deposits (
        tx_id TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        gateway TEXT DEFAULT 'UPI',
        status TEXT DEFAULT 'pending',
        utr TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS user_debts (
        user_id INTEGER PRIMARY KEY,
        amount REAL NOT NULL DEFAULT 0.0,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    try:
        deposit_cols = {row[1] for row in c.execute("PRAGMA table_info(deposits)").fetchall()}
        if "screenshot" not in deposit_cols:
            c.execute("ALTER TABLE deposits ADD COLUMN screenshot TEXT DEFAULT ''")
    except Exception as e:
        logger.warning(f"Deposit schema migration skipped: {e}")

    try:
        account_cols = {row[1] for row in c.execute("PRAGMA table_info(tg_accounts)").fetchall()}
        if "bio" not in account_cols:
            c.execute("ALTER TABLE tg_accounts ADD COLUMN bio TEXT DEFAULT ''")
    except Exception as e:
        logger.warning(f"Account bio schema migration skipped: {e}")

    try:
        user_cols = {row[1] for row in c.execute("PRAGMA table_info(users)").fetchall()}
        if "referral_claimed" not in user_cols:
            c.execute("ALTER TABLE users ADD COLUMN referral_claimed REAL DEFAULT 0.0")
        if "referral_confirmed" not in user_cols:
            c.execute("ALTER TABLE users ADD COLUMN referral_confirmed INTEGER DEFAULT 0")
        if "referral_earned" not in user_cols:
            c.execute("ALTER TABLE users ADD COLUMN referral_earned REAL DEFAULT 0.0")
        if "terms_accepted" not in user_cols:
            c.execute("ALTER TABLE users ADD COLUMN terms_accepted INTEGER DEFAULT 0")
    except Exception as e:
        logger.warning(f"Referral/terms schema migration skipped: {e}")

    c.execute("""
    CREATE TABLE IF NOT EXISTS referral_claims (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        referrals INTEGER DEFAULT 0,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        resolved_at TIMESTAMP DEFAULT NULL,
        resolved_by INTEGER DEFAULT NULL
    )
    """)
    c.execute(
        "CREATE INDEX IF NOT EXISTS idx_users_referrer_confirmed "
        "ON users(referred_by, referral_confirmed)"
    )

    c.execute("""
    CREATE TABLE IF NOT EXISTS bot_settings (
        key TEXT PRIMARY KEY,
        value TEXT DEFAULT ''
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS rewards (
        user_id INTEGER PRIMARY KEY,
        streak INTEGER DEFAULT 0,
        last_claim TEXT DEFAULT '',
        total_earned REAL DEFAULT 0.0
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS giveaway_claims (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        giveaway_id TEXT NOT NULL,
        amount REAL DEFAULT 0.0,
        claimed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS promo_codes (
        code TEXT PRIMARY KEY,
        amount REAL NOT NULL,
        max_uses INTEGER DEFAULT 1,
        used_count INTEGER DEFAULT 0,
        is_active INTEGER DEFAULT 1,
        created_by INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS promo_redemptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT NOT NULL,
        user_id INTEGER NOT NULL,
        amount REAL DEFAULT 0.0,
        claimed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS stock_alerts (
        user_id INTEGER NOT NULL,
        country TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (user_id, country)
    )
    """)

    c.execute("UPDATE tg_accounts SET is_monitoring = 0 WHERE is_monitoring = 1")

    c.execute("CREATE INDEX IF NOT EXISTS idx_accounts_stock ON tg_accounts(is_sold, country, age_months, id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_accounts_monitor ON tg_accounts(is_sold, otp_forward_to, is_monitoring, is_logged_in)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_accounts_country_age ON tg_accounts(country, age_months, is_sold)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_deposits_user_status ON deposits(user_id, status)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_deposits_status ON deposits(status, created_at)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_orders_user_created ON orders(user_id, created_at)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_users_referrer ON users(referred_by)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_giveaway_user ON giveaway_claims(giveaway_id, user_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_promo_redemptions ON promo_redemptions(code, user_id)")

    conn.commit()
    conn.close()

def get_setting(key: str, default: str = "") -> str:
    now = time.monotonic()
    cached = _setting_cache.get(key)
    if cached and (now - cached[0]) < _SETTING_CACHE_TTL:
        return cached[1]

    try:
        conn = get_db()
        row = conn.execute("SELECT value FROM bot_settings WHERE key = ?", (key,)).fetchone()
        conn.close()
        value = str(row[0]) if row and row[0] not in (None, "") else default
        _setting_cache[key] = (now, value)
        return value
    except Exception as e:
        logger.debug(f"get_setting({key}) failed: {e}")
    return default

def set_setting(key: str, value) -> None:
    try:
        conn = get_db()
        conn.execute("INSERT OR REPLACE INTO bot_settings (key, value) VALUES (?, ?)", (key, str(value)))
        conn.commit()
        conn.close()
        _setting_cache[key] = (time.monotonic(), str(value))
    except Exception as e:
        logger.error(f"set_setting({key}) failed: {e}")

def store_name() -> str:
    return get_setting("store_name", BOT_NAME)

def store_tagline() -> str:
    return get_setting("bot_tagline", BOT_TAGLINE)

def channel_username() -> str:
    return get_setting("channel_username", CHANNEL_USERNAME).lstrip("@")

def support_username() -> str:
    return get_setting("support_username", SUPPORT_USERNAME).lstrip("@")

def upi_id() -> str:
    return get_setting("upi_id", UPI_ID)

def default_price() -> float:
    try:
        return float(get_setting("default_price", DEFAULT_ACCOUNT_PRICE))
    except (TypeError, ValueError):
        return float(DEFAULT_ACCOUNT_PRICE)

def maintenance_on() -> bool:
    return get_setting("maintenance", "1" if MAINTENANCE_MODE else "0") == "1"

async def _get_http_client():
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0, connect=8.0, read=25.0, write=15.0, pool=8.0),
            limits=httpx.Limits(max_connections=60, max_keepalive_connections=30),
        )
    return _http_client

def get_cheap_markup_pct() -> float:

    try:
        v = get_setting("cheap_markup_pct", "0")
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0

def get_cheap_markup() -> float:
    return get_cheap_markup_pct()

def cheap_final_price(api_price) -> float:

    try:
        base = float(api_price or 0)
    except (TypeError, ValueError):
        base = 0.0
    pct = max(0.0, float(get_cheap_markup_pct()))
    return round(max(0.0, base) * (1.0 + pct / 100.0), 2)

def _cheap_cache_get(key: str, ttl: float = None):
    row = _cheap_cache.get(key)
    if not row:
        return None
    ts, value = row
    limit = CHEAP_CACHE_TTL if ttl is None else float(ttl)
    if (time.monotonic() - ts) > limit:
        return None
    return value

def _cheap_cache_set(key: str, value) -> None:
    _cheap_cache[key] = (time.monotonic(), value)

async def cheap_request(method: str, path: str, params: dict = None, json_body: dict = None) -> dict:

    api_key = (CHEAP_API_KEY or "").strip()
    if not api_key:
        return {"ok": False, "error": "API key is not configured"}
    url = f"{CHEAP_API_BASE}/{path.lstrip('/')}"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }
    client = await _get_http_client()
    method_u = method.upper()

    _path_end = path.rstrip("/")
    is_buy = method_u == "POST" and (
        _path_end.endswith("/orders") or _path_end == "orders" or _path_end.endswith("orders")
    )
    if is_buy and not globals().get("_CHEAP_ALLOW_ORDER_POST"):
        logger.error("BLOCKED unauthorized POST /orders path=%s", path)
        return {"ok": False, "error": "Blocked: buy only allowed on user Confirm Purchase"}
    if is_buy:
        _to, attempts = 55.0, 1
    elif "catalog" in path:
        _to, attempts = 12.0, 2
    else:
        _to, attempts = 14.0, 2
    last_err = "API error"
    for attempt in range(attempts):
        try:
            if method_u == "POST":
                hp = dict(headers)
                hp["Content-Type"] = "application/json"
                resp = await client.post(url, headers=hp, params=params, json=json_body or {}, timeout=_to)
            elif method_u == "GET":
                resp = await client.get(url, headers=headers, params=params, timeout=_to)
            else:
                resp = await client.request(method_u, url, headers=headers, params=params, json=json_body, timeout=_to)
            try:
                data = resp.json()
            except Exception:
                data = {"raw": (resp.text or "")[:500]}
            if not isinstance(data, dict):
                data = {"raw": str(data)[:500]}
            if resp.status_code in (502, 503, 504, 520, 521, 522, 523, 524):
                last_err = f"HTTP {resp.status_code} (API temporarily down)"
                if attempt + 1 < attempts:
                    await asyncio.sleep(1.2 * (attempt + 1))
                    continue
                return {"ok": False, "error": last_err, "status": resp.status_code}
            err_obj = data.get("error")
            err_msg = None
            if isinstance(err_obj, dict):
                err_msg = err_obj.get("message") or err_obj.get("code") or str(err_obj)
            elif isinstance(err_obj, str):
                err_msg = err_obj
            err_msg = err_msg or data.get("message") or data.get("detail")
            if resp.status_code >= 400 or data.get("ok") is False:
                return {"ok": False, "error": str(err_msg or f"HTTP {resp.status_code}"), "status": resp.status_code, "data": data}
            return {"ok": True, "data": data, "status": resp.status_code}
        except Exception as e:
            last_err = str(e) or "network error"
            if attempt + 1 < attempts:
                await asyncio.sleep(0.4 * (attempt + 1))
                continue
            return {"ok": False, "error": last_err}
    return {"ok": False, "error": last_err}

def _cheap_price_inr(item: dict) -> float:
    if not isinstance(item, dict):
        return 0.0
    try:
        if item.get("price_paise") is not None:
            return float(item["price_paise"]) / 100.0
    except (TypeError, ValueError):
        pass
    for k in ("price", "from_paise", "api_price", "amount"):
        try:
            v = item.get(k)
            if v is None:
                continue
            f = float(v)
            if k == "from_paise":
                f = f / 100.0
            if f > 0:
                return f
        except (TypeError, ValueError):
            continue
    return 0.0

def _cheap_parse_dt(ts):

    if ts is None or ts == "" or ts == 0:
        return None
    try:
        n = float(ts)
        if n > 10_000_000_000:
            n /= 1000.0
        if n > 1_000_000_000:
            return datetime.utcfromtimestamp(int(n))
    except (TypeError, ValueError):
        pass
    s = str(ts).strip()
    if not s or s.lower() in ("none", "null", "—", "-"):
        return None

    m = re.match(
        r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?",
        s,
    )
    if m:
        try:
            return datetime.strptime(f"{m.group(1)} {m.group(2)}", "%Y-%m-%d %H:%M:%S")
        except Exception:
            pass
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        try:
            return datetime.strptime(m.group(1), "%Y-%m-%d")
        except Exception:
            pass
    return None

def _cheap_fmt_ts(ts) -> str:

    dt = _cheap_parse_dt(ts)
    if not dt:
        return "—"
    date_s = dt.strftime("%d %b %Y").lstrip("0")
    try:
        now = datetime.utcnow()
        diff = int((now - dt).total_seconds())
    except Exception:
        return date_s

    if diff < -60:
        return date_s
    if diff < 60:
        rel = "just now"
    elif diff < 3600:
        rel = f"{diff // 60}m ago"
    elif diff < 86400:
        rel = f"{diff // 3600}h ago"
    elif diff < 86400 * 2:
        return f"Yesterday at {dt.strftime('%I:%M %p').lstrip('0')}"
    elif diff < 86400 * 14:
        rel = f"{diff // 86400}d ago"
    else:
        return date_s
    return f"{date_s} ({rel})"

def _cheap_fmt_date(ts) -> str:

    dt = _cheap_parse_dt(ts)
    if not dt:
        return ""
    return dt.strftime("%d %b %Y").lstrip("0")

def _cheap_yn(val) -> str:
    s = str(val or "").strip().lower()
    if s in ("1", "yes", "true", "y"):
        return "Yes"
    if s in ("0", "no", "false", "n"):
        return "No"
    if not s or s in ("any", "null", "none", "?"):
        return "Unknown"
    return str(val)

def _cheap_normalize_account(item: dict) -> dict:
    if not isinstance(item, dict):
        return {}
    acc_id = str(item.get("offer_id") or item.get("id") or item.get("account_id") or "").strip()
    country = str(item.get("country") or item.get("country_code") or "").strip().upper()
    country_name = str(item.get("country_name") or item.get("name") or country).strip()
    api_price = _cheap_price_inr(item)
    price = cheap_final_price(api_price)
    origin = str(item.get("origin") or "").strip()
    origin_label = str(item.get("origin_label") or origin or "—").strip()
    spam_block = item.get("spam_block")
    offer_type = str(item.get("offer_type") or "").lower()
    if spam_block is True or offer_type in ("standard", "spam"):
        spam = "yes"
    elif spam_block is False or offer_type in ("no_spam", "clean"):
        spam = "no"
    else:
        spam = str(item.get("spam") or "unknown").strip().lower()
    premium = item.get("premium")

    if isinstance(premium, dict):
        try:
            dl = int(premium.get("days_left") or premium.get("days") or premium.get("remaining") or 0)
        except (TypeError, ValueError):
            dl = 0
        premium = "yes" if (premium.get("active") is True or dl > 0 or premium.get("is_premium")) else "no"
    elif premium is True:
        premium = "yes"
    elif premium is False:
        premium = "no"
    else:
        ps = str(premium or "").strip().lower()
        if ps in ("yes", "true", "1", "premium"):
            premium = "yes"
        elif ps in ("no", "false", "0", "", "none", "null"):
            premium = "no"
        else:

            try:
                premium = "yes" if int(float(ps)) > 0 else "no"
            except (TypeError, ValueError):
                premium = "no"

    if premium != "yes":
        for k in ("premium_days_left", "premium_remaining_days", "premium_days"):
            raw = item.get(k)
            if raw is None:
                continue
            try:
                if int(float(raw)) > 0:
                    premium = "yes"
                    break
            except (TypeError, ValueError):
                if str(raw).strip().lower() in ("yes", "true"):
                    premium = "yes"
                    break
    email = item.get("email_linked")
    email = "yes" if email is True else ("no" if email is False else str(item.get("email") or "no").strip().lower())
    two_fa = item.get("two_fa")
    password = "yes" if two_fa is True else ("no" if two_fa is False else str(item.get("password") or "no").strip().lower())
    flag = item.get("country_flag") or item.get("flag") or ""
    try:
        channels = int(item.get("channels") or 0)
    except (TypeError, ValueError):
        channels = 0
    try:
        chats = int(item.get("chats") or item.get("groups") or 0)
    except (TypeError, ValueError):
        chats = 0
    try:
        contacts = int(item.get("contacts") or 0)
    except (TypeError, ValueError):
        contacts = 0
    try:
        admin_of = int(item.get("admins") or item.get("admin_of") or 0)
    except (TypeError, ValueError):
        admin_of = 0
    iso = to_iso2(country) if country else ""
    if not flag and iso:
        try:
            flag = iso_flag(iso)
        except Exception:
            flag = "🌍"
    return {
        "id": acc_id,
        "offer_id": acc_id,
        "country": country,
        "country_name": country_name,
        "flag": flag or "🌍",
        "price": price,
        "api_price": api_price,
        "origin": origin,
        "origin_label": origin_label,
        "spam": spam,
        "premium": premium,
        "email": email,
        "password": password,
        "uploaded_at": item.get("uploaded_at") or item.get("listed_at") or item.get("session_created_at"),
        "last_seen": item.get("last_seen_at") or item.get("last_seen"),
        "premium_expires": (
            item.get("premium_expires")
            or item.get("premium_until")
            or item.get("telegram_premium_expires")
            or item.get("premium_expiry")
            or item.get("premium_till")
        ),
        "channels": channels,
        "chats": chats,
        "contacts": contacts,
        "admin_of": admin_of,
        "dc": item.get("dc_id") or item.get("dc"),
        "available": item.get("available") if item.get("available") is not None else True,
        "raw": item,
    }

async def cheap_countries() -> dict:
    cached = _cheap_cache_get("cheap_countries_v1", ttl=60.0)
    if cached is not None:
        return cached
    res = await cheap_request("GET", "/catalog/countries", params={"sort": "price"})
    if not res.get("ok"):
        return {"ok": False, "error": res.get("error"), "countries": []}
    data = res.get("data") or {}
    raw = data.get("items") if isinstance(data, dict) else data
    if not isinstance(raw, list):
        raw = []
    countries = []
    for c in raw:
        if not isinstance(c, dict):
            continue
        try:
            count = int(c.get("count") or 0)
        except (TypeError, ValueError):
            count = 0
        if count <= 0:
            continue
        price = _cheap_price_inr(c)
        if price <= 0:
            try:
                if c.get("from_paise") is not None:
                    price = float(c["from_paise"]) / 100.0
            except (TypeError, ValueError):
                pass
        code = str(c.get("code") or "").upper()
        if not code:
            continue
        iso = code if len(code) == 2 else (to_iso2(code) or code)
        fl = c.get("flag") or ""
        if not fl and len(iso) == 2:
            try:
                fl = iso_flag(iso)
            except Exception:
                fl = "🌍"
        countries.append({
            "code": code,
            "iso2": iso,
            "name": c.get("name") or code,
            "dial": c.get("dial") or "",
            "price": price,
            "stock": count,
            "flag": fl,
        })
    countries.sort(key=lambda x: (float(x.get("price") or 0), -(x.get("stock") or 0)))
    out = {"ok": True, "countries": countries, "raw": data}
    _cheap_cache_set("cheap_countries_v1", out)
    try:
        _cheap_cache_set(
            "live_stock_total",
            sum(int(c.get("stock") or 0) for c in countries),
        )
    except Exception:
        pass
    return out

async def get_live_stock_count() -> int:

    cached = _cheap_cache_get("live_stock_total", ttl=60.0)
    if cached is not None:
        try:
            return int(cached)
        except (TypeError, ValueError):
            pass
    total = 0
    try:
        listing = await cheap_countries()
        if listing.get("ok"):
            for c in (listing.get("countries") or []):
                try:
                    total += int(c.get("stock") or c.get("count") or 0)
                except (TypeError, ValueError):
                    pass
    except Exception as e:
        logger.warning("live stock count: %s", e)
    _cheap_cache_set("live_stock_total", total)
    return total

def format_stock_count(n: int) -> str:
    try:
        return f"{int(n):,}"
    except Exception:
        return "0"

async def cheap_origins() -> dict:
    cached = _cheap_cache_get("cheap_origins", ttl=300.0)
    if cached is not None:
        return cached
    res = await cheap_request("GET", "/catalog/origins")
    origins = list(CHEAP_ORIGINS)
    if res.get("ok"):
        data = res.get("data") or {}
        items = data.get("items") if isinstance(data, dict) else data
        parsed = []
        if isinstance(items, list):
            for it in items:
                if isinstance(it, dict):
                    v = str(it.get("value") or it.get("id") or it.get("origin") or "").strip()
                    lab = str(it.get("label") or it.get("name") or v).strip()
                    if v:
                        parsed.append((v, lab))
                elif isinstance(it, str):
                    parsed.append((it, it))
        if parsed:
            origins = parsed
    out = {"ok": True, "origins": origins}
    _cheap_cache_set("cheap_origins", out)
    return out

def _cheap_premium_days_left(acc: dict) -> int:

    if not isinstance(acc, dict):
        return 0

    for k in ("premium_days_left", "days_left", "premium_remaining_days"):
        raw = acc.get(k)
        if raw is None and isinstance(acc.get("raw"), dict):
            raw = acc["raw"].get(k)
        if raw is not None:
            try:
                return max(0, int(float(raw)))
            except (TypeError, ValueError):
                pass
    exp = (
        acc.get("premium_expires")
        or acc.get("premium_until")
        or acc.get("premium_until_date")
        or (acc.get("raw") or {}).get("premium_expires")
        or (acc.get("raw") or {}).get("premium_until")
        or (acc.get("raw") or {}).get("premium_until_date")
        or (acc.get("raw") or {}).get("telegram_premium_expires")
        or (acc.get("raw") or {}).get("premium_expiry")
        or (acc.get("raw") or {}).get("premium_till")
    )
    dt = _cheap_parse_dt(exp)
    if not dt:

        prem = str(acc.get("premium") or "").lower()
        if prem in ("yes", "1", "true"):
            return 0
        return 0
    try:
        today = datetime.utcnow().date()
        left = (dt.date() - today).days
        return max(0, int(left))
    except Exception:
        return 0

def _cheap_is_buyable(item: dict, norm: dict = None) -> bool:

    if not isinstance(item, dict):
        return False

    if item.get("available") is False:
        return False
    if norm is not None and norm.get("available") is False:
        return False

    if str(item.get("availability") or "").lower() in ("sold", "gone", "unavailable", "out"):
        return False

    status_blob = " ".join(
        str(item.get(k) or "")
        for k in (
            "status", "session_status", "health", "verdict", "state",
            "session_state", "login_status",
        )
    ).lower()
    if any(x in status_blob for x in ("dead", "frozen", "banned", "killed", "invalid", "expired session")):
        return False

    try:
        if float((norm or {}).get("price") or _cheap_price_inr(item) or 0) <= 0:
            return False
    except (TypeError, ValueError):
        return False
    return True

async def cheap_session_health(acc_id: str) -> dict:

    acc_id = (acc_id or "").strip()
    if not acc_id:
        return {"ok": False, "buyable": False, "error": "Missing account id"}
    cached = _cheap_cache_get(f"cheap_health_{acc_id}", ttl=60.0)
    if cached is not None:
        return cached
    res = await cheap_request("GET", f"/catalog/{acc_id}/health")
    if not res.get("ok"):

        out = {
            "ok": False,
            "buyable": False,
            "verdict": "unknown",
            "score": 0,
            "error": res.get("error") or "health check failed",
            "raw": res.get("data"),
        }
        _cheap_cache_set(f"cheap_health_{acc_id}", out)
        return out
    data = res.get("data") or {}
    if not isinstance(data, dict):
        data = {}

    for nest in ("health", "result", "data", "item"):
        nested = data.get(nest)
        if isinstance(nested, dict) and (
            nested.get("verdict") is not None
            or nested.get("score") is not None
            or nested.get("healthy") is not None
        ):
            data = nested
            break
    verdict = str(
        data.get("verdict")
        or data.get("status")
        or data.get("health")
        or ""
    ).strip().lower()
    try:
        score = int(float(data.get("score") if data.get("score") is not None else data.get("health_score") or 0))
    except (TypeError, ValueError):
        score = 0

    if data.get("healthy") is True or data.get("ok") is True:
        if not verdict:
            verdict = "healthy"
    if data.get("dead") is True or data.get("session_alive") is False:
        verdict = "risky"
        score = min(score, 20)

    buyable = False
    if verdict in ("healthy", "ok", "good", "alive"):
        buyable = True
    elif verdict in ("warning", "warn", "caution"):
        buyable = score >= 40
    elif verdict in ("risky", "bad", "dead", "unhealthy", "fail", "failed"):
        buyable = False
    elif score >= 60:
        buyable = True
    elif score >= 40 and verdict not in ("risky", "dead"):
        buyable = True
    else:
        buyable = False

    if data.get("available") is False:
        buyable = False
    out = {
        "ok": True,
        "buyable": buyable,
        "verdict": verdict or ("healthy" if buyable else "risky"),
        "score": score,
        "raw": data,
        "error": None if buyable else "Session not healthy — OTP may not arrive",
    }
    _cheap_cache_set(f"cheap_health_{acc_id}", out)
    return out

async def cheap_search_accounts(country: str, page: int = 1, filters: dict = None, cursor: str = None) -> dict:
    filters = dict(filters or {})
    country = (country or "").strip().upper()
    page = max(1, int(page or 1))
    max_pages = int(globals().get("CHEAP_MAX_PAGES") or 10)
    if page > max_pages:
        return {"ok": True, "items": [], "page": page, "has_more": False, "has_next": False, "total": 0}
    per_page = int(CHEAP_ACCOUNTS_PAGE_SIZE or 20)

    params = {"page": page, "per_page": per_page, "available": True, "sort": "price_asc"}
    if country and country not in ("ALL", "ANY", "*"):
        iso2 = to_iso2(country) or (country if len(country) == 2 else "")
        params["country"] = iso2 or country
    spam = str(filters.get("spam") or "any").lower()
    if spam in ("no", "clean"):
        params["spam_free"] = True
        params["offer_type"] = "no_spam"
        params["spam"] = "no"
    elif spam in ("yes", "spammed"):
        params["offer_type"] = "standard"
        params["spam"] = "has"
    origin = filters.get("origin")
    origins_allow = filters.get("_origins_allow") or filters.get("origins_allow")

    if origins_allow:
        origins_allow = [str(x).lower() for x in origins_allow if str(x).strip()]

        origin = None
    elif origin and str(origin).lower() not in ("any", ""):
        params["origin"] = str(origin).lower()
        origins_allow = None
    prem = str(filters.get("premium") or "any").lower()
    if prem == "yes":
        params["premium"] = True
    elif prem == "no":
        params["premium"] = False

    try:
        pmd = filters.get("premium_min_days")
        if pmd is not None and int(pmd) > 0:
            params["premium_min_days"] = int(pmd)
            params["premium"] = True
    except (TypeError, ValueError):
        pass
    cache_key = f"cheap_acc_v3:{params.get('country','')}:{page}:{json.dumps({k: params[k] for k in sorted(params)}, sort_keys=True, default=str)}"
    cached = _cheap_cache_get(cache_key, ttl=25.0)
    if cached is not None:
        return cached
    res = await cheap_request("GET", "/catalog", params=params)
    if not res.get("ok"):
        return {"ok": False, "error": res.get("error") or "search failed", "items": [], "page": page, "has_more": False}
    body = res.get("data") or {}
    raw_items = body.get("items") if isinstance(body, dict) else []
    if not isinstance(raw_items, list):
        raw_items = []
    items = []
    want_iso = (params.get("country") or "").upper()
    need_prem_days = 0
    try:
        need_prem_days = int(filters.get("premium_min_days") or 0)
    except (TypeError, ValueError):
        need_prem_days = 0
    want_prem = prem == "yes" or need_prem_days > 0
    for it in raw_items:
        if not isinstance(it, dict):
            continue

        if not _cheap_is_buyable(it):
            continue
        norm = _cheap_normalize_account(it)
        if not norm.get("id") or float(norm.get("price") or 0) <= 0:
            continue
        if not _cheap_is_buyable(it, norm):
            continue

        if want_iso:
            item_iso = to_iso2(str(norm.get("country") or "")) or str(norm.get("country") or "").upper()
            phone_iso = ""
            try:
                ph = str(norm.get("phone") or (norm.get("raw") or {}).get("phone") or "")
                if ph:
                    phone_iso = country_from_phone(ph)
            except Exception:
                phone_iso = ""

            if phone_iso and phone_iso != want_iso:
                continue
            if item_iso and item_iso != want_iso:
                continue

            norm["expected_country"] = want_iso

            if not item_iso:
                norm["country"] = want_iso

        if origins_allow:
            allow = {str(x).lower() for x in origins_allow}
            o = str(norm.get("origin") or "").lower()

            if o and o not in allow:
                continue

        if origin and str(origin).lower() not in ("any", "") and not origins_allow:
            o = str(norm.get("origin") or "").lower()
            if o and o != str(origin).lower():
                continue

        if want_prem:

            is_prem = str(norm.get("premium") or "").lower() in ("yes", "1", "true")
            days_left = max(_cheap_premium_days_left(norm), _cheap_premium_days_left(it))
            if not is_prem:
                if days_left > 0:
                    norm["premium"] = "yes"
                else:

                    continue
            try:
                min_need = int(need_prem_days or 0)
            except (TypeError, ValueError):
                min_need = 0

            if days_left == 0 and (
                norm.get("premium_days_left") is not None
                or (isinstance(it, dict) and it.get("premium_days_left") is not None)
            ):
                continue
            if min_need > 0 and days_left > 0 and days_left < min_need:
                continue
        items.append(norm)
        _cheap_cache_set(f"cheap_item_{norm['id']}", norm)

    items.sort(key=lambda x: float(x.get("price") or 0))
    total_api = body.get("total") or body.get("total_count") or body.get("count")
    try:
        total_api = int(total_api) if total_api is not None else None
    except (TypeError, ValueError):
        total_api = None
    api_has = bool(body.get("has_next") or body.get("has_more"))
    if total_api is not None and total_api > page * per_page:
        api_has = True
    if len(raw_items) >= per_page and page < max_pages:
        api_has = True
    has_next = bool(api_has) and page < max_pages
    result = {
        "ok": True,
        "items": items,
        "accounts": items,
        "page": page,
        "has_more": has_next,
        "has_next": has_next,
        "total": total_api if total_api is not None else body.get("total"),
        "total_pages": min(max_pages, max(1, ((total_api or (page * per_page + (1 if has_next else 0))) + per_page - 1) // per_page)),
        "raw": body,
    }
    _cheap_cache_set(cache_key, result)
    return result

async def cheap_account_details(acc_id: str, fresh: bool = False, require_health: bool = False) -> dict:

    acc_id = (acc_id or "").strip()
    if not acc_id:
        return {"ok": False, "error": "Missing account id"}
    if not fresh:
        cached = _cheap_cache_get(f"cheap_item_{acc_id}", ttl=60.0)
        if cached is not None:
            if cached.get("available") is False or float(cached.get("price") or 0) <= 0:
                _cheap_cache.pop(f"cheap_item_{acc_id}", None)
            else:
                return {"ok": True, "account": cached}
    res = await cheap_request("GET", f"/catalog/{acc_id}")
    if not res.get("ok"):
        res2 = await cheap_request("GET", f"/catalog/offers/{acc_id}")
        if res2.get("ok"):
            res = res2
        else:
            _cheap_cache.pop(f"cheap_item_{acc_id}", None)
            return res
    data = res.get("data") or {}
    item = data.get("item") or data.get("offer") or data.get("account") or data
    if not isinstance(item, dict):
        item = data if isinstance(data, dict) else {}
    if item.get("available") is False:
        _cheap_cache.pop(f"cheap_item_{acc_id}", None)
        return {"ok": False, "error": "Account no longer available"}
    norm = _cheap_normalize_account(item)
    if not norm.get("id"):
        norm["id"] = acc_id
    if float(norm.get("price") or 0) <= 0:
        return {"ok": False, "error": "Account not available"}

    if require_health:
        health = await cheap_session_health(acc_id)
        if not health.get("buyable"):
            _cheap_cache.pop(f"cheap_item_{acc_id}", None)
            _cheap_cache.pop(f"cheap_health_{acc_id}", None)
            return {
                "ok": False,
                "error": "Session dead / OTP not guaranteed. Pick another account.",
                "health": health,
            }
        norm["_health_ok"] = True
        norm["_health_verdict"] = health.get("verdict")
        norm["_health_score"] = health.get("score")
    else:
        try:
            health = await asyncio.wait_for(cheap_session_health(acc_id), timeout=4.0)
            if isinstance(health, dict):
                norm["_health_ok"] = bool(health.get("buyable"))
                norm["_health_verdict"] = health.get("verdict")
                norm["_health_score"] = health.get("score")
        except Exception:
            norm["_health_ok"] = None

    _cheap_cache_set(f"cheap_item_{norm['id']}", norm)
    return {"ok": True, "account": norm, "raw": data}

_cheap_buy_locks = {}
_cheap_buy_locks_guard = asyncio.Lock() if False else None

async def _get_cheap_buy_lock(key: str):
    global _cheap_buy_locks
    if key not in _cheap_buy_locks:
        _cheap_buy_locks[key] = asyncio.Lock()
    return _cheap_buy_locks[key]

async def cheap_buy(acc_id: str, max_price=None, user_id: int = None) -> dict:

    acc_id = (acc_id or "").strip()
    if not acc_id:
        return {"ok": False, "error": "Missing account id"}
    lock_key = f"{user_id or 0}:{acc_id}"
    lock = await _get_cheap_buy_lock(lock_key)
    if lock.locked():
        return {"ok": False, "error": "Purchase already in progress for this account."}
    async with lock:
      return await _cheap_buy_locked(acc_id, max_price=max_price, user_id=user_id)

async def _cheap_buy_locked(acc_id: str, max_price=None, user_id: int = None) -> dict:
    acc_id = (acc_id or "").strip()

    health = await cheap_session_health(acc_id)
    if not health.get("buyable"):
        return {
            "ok": False,
            "error": "Session not healthy — OTP may not arrive. Pick another account.",
            "health": health,
        }

    idemp = f"tgbot-{user_id or 0}-{acc_id}"
    body = {
        "offer_id": int(acc_id) if str(acc_id).isdigit() else acc_id,
        "idempotency_key": idemp,
    }
    if max_price is not None:
        try:
            body["max_price"] = round(float(max_price) * 1.02 + 0.5, 2)
        except (TypeError, ValueError):
            pass

    globals()["_CHEAP_ALLOW_ORDER_POST"] = True
    try:
        res = await cheap_request("POST", "/orders", json_body=body)
    finally:
        globals()["_CHEAP_ALLOW_ORDER_POST"] = False
    if not res.get("ok"):
        err_l = str(res.get("error") or "").lower()
        if any(x in err_l for x in ("sold", "not available", "unavailable", "gone", "stock", "not found")):
            return {"ok": False, "error": "Account no longer available. Pick another.", "data": res.get("data")}
        if any(x in err_l for x in ("money", "balance", "insufficient", "credit")):
            return {"ok": False, "error": "Supplier API balance low — contact admin.", "data": res.get("data")}
        return res

    data = res.get("data") or {}

    order = data.get("order") if isinstance(data.get("order"), dict) else data
    if not isinstance(order, dict):
        order = {}

    def _order_id(obj: dict) -> str:
        if not isinstance(obj, dict):
            return ""
        return str(
            obj.get("order_id") or obj.get("id") or obj.get("order_no")
            or obj.get("uuid") or ""
        ).strip()

    def _extract_phone(*objs) -> str:
        keys = ("login", "phone", "number", "phone_number", "msisdn", "mobile", "tg_phone")
        for obj in objs:
            if not isinstance(obj, dict):
                continue
            for k in keys:
                v = obj.get(k)
                if v is None or v in ("", "null", "None"):
                    continue
                s = str(v).strip()
                digits = "".join(ch for ch in s if ch.isdigit())
                if 8 <= len(digits) <= 15:
                    return s
            creds = obj.get("credentials")
            if isinstance(creds, dict):
                p = _extract_phone(creds)
                if p:
                    return p
        return ""

    def _extract_password(*objs):
        for obj in objs:
            if not isinstance(obj, dict):
                continue
            for k in ("password", "two_fa", "2fa", "twoFA"):
                v = obj.get(k)
                if v not in (None, "", "null", "None"):
                    return v
            creds = obj.get("credentials")
            if isinstance(creds, dict):
                p = _extract_password(creds)
                if p:
                    return p
        return None

    order_no = _order_id(order) or _order_id(data)
    phone = _extract_phone(order, data)
    password = _extract_password(order, data)
    status = str(order.get("status") or data.get("status") or "").lower()

    if order_no and not phone:
        deadline = time.monotonic() + 90.0
        attempt = 0
        while time.monotonic() < deadline and not phone:
            attempt += 1

            det = await cheap_request("GET", f"/orders/{order_no}")
            if det.get("ok"):
                dd = det.get("data") or {}
                if isinstance(dd, dict):
                    status = str(dd.get("status") or status).lower()
                    phone = phone or _extract_phone(dd)
                    password = password or _extract_password(dd)
                    if status in ("failed", "refunded", "cancelled", "canceled"):
                        err = dd.get("error") or {}
                        msg = err.get("message") if isinstance(err, dict) else str(err or status)
                        return {
                            "ok": False,
                            "error": f"Order {status}: {msg}",
                            "order_no": order_no,
                            "data": dd,
                        }

            if not phone:
                rev = await cheap_request("POST", f"/orders/{order_no}/reveal", json_body={})
                if rev.get("ok"):
                    rd = rev.get("data") or {}
                    if isinstance(rd, dict):
                        status = str(rd.get("status") or status).lower()
                        phone = phone or _extract_phone(rd)
                        password = password or _extract_password(rd)

            if not phone:
                lg = await cheap_request("GET", f"/orders/{order_no}/login")
                if lg.get("ok"):
                    ld = lg.get("data") or {}
                    phone = phone or _extract_phone(ld if isinstance(ld, dict) else {})
            if phone:
                break

            await asyncio.sleep(min(1.5 + attempt * 0.4, 4.0))

    if status in ("refunded", "failed", "cancelled", "canceled"):
        return {"ok": False, "error": f"Order {status}. Try another account.", "order_no": order_no, "data": data}

    api_price = 0.0
    try:
        if order.get("amount_paise") is not None:
            api_price = float(order["amount_paise"]) / 100.0
        elif order.get("amount") is not None:
            api_price = float(order["amount"])
        elif data.get("amount_paise") is not None:
            api_price = float(data["amount_paise"]) / 100.0
        elif data.get("amount") is not None:
            api_price = float(data["amount"])
        else:
            api_price = float(order.get("price") or data.get("price") or _cheap_price_inr(order) or 0)
    except (TypeError, ValueError):
        api_price = 0.0

    phone_out = (phone or "").strip()
    if phone_out and not phone_out.startswith("+"):
        phone_out = "+" + phone_out.lstrip("+")
    country_out = country_from_phone(phone_out) or str(
        order.get("country") or data.get("country") or ""
    ).upper()
    try:
        country_out = (to_iso2(country_out) or country_out or "").upper()
    except Exception:
        country_out = (country_out or "").upper()

    return {
        "ok": True,
        "order_no": order_no,
        "phone": phone_out,
        "password": password,
        "api_price": api_price,
        "price": cheap_final_price(api_price) if api_price else None,
        "country": country_out,
        "dc": order.get("dc_id") or order.get("dc"),
        "status": status,
        "raw": data,
    }

async def cheap_bulk_buy(
    country: str = "",
    min_price: float = 1.0,
    max_price: float = 200.0,
    count: int = 10,
    spam: bool = False,
    premium: bool = False,
    origin: str = "",
) -> dict:

    try:
        count = int(count)
    except (TypeError, ValueError):
        count = 10
    count = max(1, min(50, count))
    try:
        min_price = float(min_price or 1)
        max_price = float(max_price or 200)
    except (TypeError, ValueError):
        min_price, max_price = 1.0, 200.0
    if max_price < min_price:
        min_price, max_price = max_price, min_price
    body = {
        "min_price": min_price,
        "max_price": max_price,
        "count": count,
        "spam": bool(spam),
        "premium": bool(premium),
        "use_stored": True,
        "use_live": True,
    }
    country = (country or "").strip().upper()
    if country and country not in ("ALL", "ANY", "*"):
        iso2 = to_iso2(country) or (country if len(country) == 2 else "")
        if iso2:
            body["country"] = iso2
    if origin and str(origin).lower() not in ("any", ""):
        body["origin"] = str(origin).lower()
    globals()["_CHEAP_ALLOW_ORDER_POST"] = True
    try:
        res = await cheap_request("POST", "/orders/bulk", json_body=body)
    finally:
        globals()["_CHEAP_ALLOW_ORDER_POST"] = False
    if not res.get("ok"):
        return {
            "ok": False,
            "error": res.get("error") or "Bulk buy failed",
            "data": res.get("data"),
            "status": res.get("status"),
        }
    data = res.get("data") if isinstance(res.get("data"), dict) else res
    if not isinstance(data, dict):
        data = {}
    orders = data.get("orders") or []
    if not isinstance(orders, list):
        orders = []
    failed = data.get("failed") or []
    return {
        "ok": True,
        "count_requested": data.get("count_requested") or count,
        "count_bought": data.get("count_bought") or len(orders),
        "stored_used": data.get("stored_used"),
        "live_pulls": data.get("live_pulls"),
        "total_display": data.get("total_display") or data.get("total"),
        "wallet_after_display": data.get("wallet_after_display"),
        "orders": orders,
        "failed": failed if isinstance(failed, list) else [],
        "raw": data,
    }

async def cheap_list_orders(limit: int = 10) -> dict:
    res = await cheap_request("GET", "/orders", params={"limit": max(1, min(int(limit or 10), 50))})
    if not res.get("ok"):
        return res
    data = res.get("data") or {}
    orders = data.get("items") or data.get("orders") or []
    return {"ok": True, "orders": orders if isinstance(orders, list) else []}

async def cheap_recover_buy(acc_id: str = None, since_ts: float = None) -> dict:
    listed = await cheap_list_orders(15)
    if not listed.get("ok"):
        return {"ok": False, "error": "recover failed"}
    for o in listed.get("orders") or []:
        if not isinstance(o, dict):
            continue
        offer = str(o.get("offer_id") or "")
        if acc_id and offer and str(acc_id) != offer:
            continue
        creds = o.get("credentials") if isinstance(o.get("credentials"), dict) else {}
        phone = str(creds.get("login") or creds.get("phone") or o.get("phone") or "").strip()
        if phone:
            return {"ok": True, "order_no": str(o.get("id") or o.get("order_id") or ""), "phone": phone, "password": creds.get("password"), "api_price": _cheap_price_inr(o), "raw": o}
    return {"ok": False, "error": "no recent order found"}

async def cheap_get_code(order_no: str, wait: int = 50) -> dict:

    order_no = (order_no or "").strip()
    if not order_no:
        return {"ok": False, "error": "Missing order number"}
    wait = max(0, min(int(wait or 50), 120))

    def _extract_code(payload) -> tuple:
        if not isinstance(payload, dict):
            return "", {}
        cur = payload
        for _ in range(3):
            if isinstance(cur.get("data"), dict):
                cur = cur["data"]
            else:
                break
        code = str(
            cur.get("code")
            or cur.get("otp")
            or cur.get("login_code")
            or cur.get("telegram_code")
            or cur.get("message_code")
            or payload.get("code")
            or payload.get("otp")
            or ""
        ).strip()

        if not code and isinstance(cur.get("codes"), list) and cur["codes"]:
            first = cur["codes"][0]
            if isinstance(first, dict):
                code = str(first.get("code") or first.get("otp") or "").strip()
            else:
                code = str(first).strip()
        return code, cur

    attempts = [
        ("POST", f"/orders/{order_no}/otp", {"wait": wait}, {"wait": wait}),
        ("GET", f"/orders/{order_no}/otp", {"wait": wait}, None),
        ("GET", f"/orders/{order_no}/codes", None, None),
        ("GET", f"/orders/{order_no}/login", None, None),
        ("POST", f"/orders/{order_no}/otp", None, {}),
        ("GET", f"/orders/{order_no}", None, None),
    ]
    last_err = "code_not_found"
    last_data = {}
    for method, path, params, body in attempts:
        try:
            res = await cheap_request(method, path, params=params, json_body=body)
        except Exception as e:
            last_err = str(e)
            continue
        data = res.get("data") if isinstance(res.get("data"), dict) else {}
        if not data and isinstance(res, dict):
            data = res
        last_data = data
        code, nested = _extract_code(data)
        if not code and isinstance(res.get("data"), dict):
            code, nested = _extract_code(res["data"])
        if code and code.isdigit() and 4 <= len(code) <= 8:
            return {
                "ok": True,
                "code": code,
                "date": nested.get("received_at") or nested.get("date") or "just now",
                "phone": nested.get("phone") or data.get("phone") or "",
                "raw": data,
            }
        if code and code.replace("-", "").isdigit() and 4 <= len(code.replace("-", "")) <= 8:
            return {"ok": True, "code": code.replace("-", ""), "date": "just now", "raw": data}
        if not res.get("ok"):
            last_err = str(res.get("error") or last_err)
    return {
        "ok": False,
        "error": last_err,
        "message": "No login code yet. Open Telegram → enter the number → request code → wait 5–10s → tap Get OTP again.",
        "raw": last_data,
    }

async def cheap_order_details(order_no: str) -> dict:
    order_no = (order_no or "").strip()
    if not order_no:
        return {"ok": False, "error": "Missing order number"}
    res = await cheap_request("GET", f"/orders/{order_no}")
    if not res.get("ok"):
        return res
    data = res.get("data") or {}
    order = data.get("order") if isinstance(data.get("order"), dict) else data
    return {"ok": True, "order": order if isinstance(order, dict) else {}, "raw": data}

async def cheap_get_session(order_no: str) -> dict:
    return await cheap_download_session(order_no)

async def cheap_download_session(order_no: str) -> dict:
    order_no = (order_no or "").strip()
    if not order_no:
        return {"ok": False, "error": "Missing order number"}
    res = await cheap_request("GET", f"/orders/{order_no}/session")
    if not res.get("ok"):
        return res
    data = res.get("data") or {}
    content = data.get("session") or data.get("string_session") or data.get("content") or data.get("data")
    if content is None:
        return {"ok": False, "error": "No session payload"}
    if isinstance(content, dict):
        content = content.get("string") or content.get("session") or json.dumps(content)
    filename = data.get("filename") or f"{order_no}.session.txt"
    if isinstance(content, str):
        raw = content.encode("utf-8")
    elif isinstance(content, (bytes, bytearray)):
        raw = bytes(content)
    else:
        raw = str(content).encode("utf-8")
    return {"ok": True, "content": raw, "filename": filename, "string_session": content if isinstance(content, str) else raw.decode("utf-8", errors="ignore")}

async def send_cheap_login_files(
    bot,
    chat_id: int,
    phone: str,
    password,
    order_no: str,
    country: str = "",
    dc=None,
    raw_order: dict = None,
):

    from io import BytesIO
    raw_order = raw_order if isinstance(raw_order, dict) else {}
    order_no = (order_no or "").strip() or "order"
    phone = (phone or "").strip()
    country = (country or "").strip().upper() or "XX"
    string_session = ""
    telethon_session = ""
    telegram_id = ""
    dc_id = dc
    two_fa = password
    status = "delivered"
    contacts = ""
    item_note = "Telegram account"

    def _pull_sessions(obj: dict):
        nonlocal string_session, telethon_session, telegram_id, dc_id, two_fa, contacts
        if not isinstance(obj, dict):
            return
        sess_obj = obj.get("session") if isinstance(obj.get("session"), dict) else None
        for k in ("string_session", "session_string", "session", "raw", "hex"):
            v = obj.get(k)
            if isinstance(v, str) and len(v) > 40 and "AZWar" not in v[:20] and not v.startswith("1AZ"):
                if not string_session:
                    string_session = v.strip()
            if isinstance(v, str) and (v.startswith("1AZ") or "session_telethon" in k.lower()):
                if not telethon_session:
                    telethon_session = v.strip()
        for k in ("session_telethon", "telethon_session", "telethon"):
            v = obj.get(k)
            if isinstance(v, str) and len(v) > 40:
                telethon_session = v.strip()
        if sess_obj:
            _pull_sessions(sess_obj)
        for k in ("telegram_id", "user_id", "tg_id", "account_id"):
            if obj.get(k) not in (None, "", 0, "0"):
                telegram_id = str(obj.get(k))
                break
        if obj.get("dc_id") not in (None, ""):
            dc_id = obj.get("dc_id")
        elif obj.get("dc") not in (None, ""):
            dc_id = obj.get("dc")
        for k in ("two_fa", "2fa", "password", "twoFA"):
            if obj.get(k) not in (None, "", "null", False):
                two_fa = obj.get(k)
                break
        if obj.get("contacts") not in (None, ""):
            contacts = str(obj.get("contacts"))
        creds = obj.get("credentials")
        if isinstance(creds, dict):
            _pull_sessions(creds)
        acc = obj.get("account")
        if isinstance(acc, dict):
            _pull_sessions(acc)

    _pull_sessions(raw_order)

    if order_no and (not string_session or not telethon_session):
        for path_try in (f"/orders/{order_no}/reveal", f"/orders/{order_no}/session", f"/orders/{order_no}"):
            try:
                res = await cheap_request("GET", path_try)
            except Exception:
                continue
            if not res.get("ok"):
                continue
            data = res.get("data") if isinstance(res.get("data"), dict) else res
            if not isinstance(data, dict):
                continue
            _pull_sessions(data)
            order = data.get("order") if isinstance(data.get("order"), dict) else None
            if order:
                _pull_sessions(order)
            if string_session and (telethon_session or string_session):
                break

    if not string_session and telethon_session:
        string_session = telethon_session
    if not phone:
        phone = str(raw_order.get("login") or raw_order.get("phone") or "")
    if not country or country == "XX":
        country = str(raw_order.get("country") or "").upper() or "XX"

    safe_name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in order_no)[:40] or "order"
    contacts_bit = f" · {contacts} contacts" if contacts else ""
    spam_bit = " · clean"
    lines = [
        f"# cheap-api order {order_no}",
        f"# purchased: {ist_now().isoformat(timespec='seconds')}",
        f"# status: {status}",
        f"# item: {item_note} · {country}{contacts_bit}{spam_bit}",
        "",
        f"login: {phone or '—'}",
        f"session: {string_session or '—'}",
    ]
    if telethon_session and telethon_session != string_session:
        lines.append(f"session_telethon: {telethon_session}")
    if telegram_id:
        lines.append(f"telegram_id: {telegram_id}")
    lines.append(f"country: {country}")
    if dc_id not in (None, ""):
        lines.append(f"dc_id: {dc_id}")

    if two_fa in (True, "true", "yes", "1"):
        lines.append("two_fa: True")
    elif two_fa in (False, None, "", "false", "no", "0", "null"):
        lines.append("two_fa: False")
    else:
        lines.append(f"two_fa: {two_fa}")
    if string_session:
        raw_line = string_session
        if str(dc_id) not in (None, "", "None"):
            raw_line = f"{string_session}:{dc_id}"
        lines.append(f"raw: {raw_line}")
    lines.append("note: Change the password and enable 2FA immediately after login.")
    body = "\n".join(lines) + "\n"

    try:
        bio = BytesIO(body.encode("utf-8"))
        bio.name = f"session-{safe_name}.txt"
        caption = (
            f"📦 <b>Session file</b>\n"
            f"📱 <code>{html.escape(phone or '—')}</code>\n"
            f"🌍 {html.escape(country)} · order <code>{html.escape(order_no)}</code>\n"
            f"<i>Import with Telethon / Pyrogram · enable 2FA after login</i>"
        )
        await bot.send_document(
            chat_id=chat_id,
            document=bio,
            filename=f"session-{safe_name}.txt",
            caption=caption,
            parse_mode=ParseMode.HTML,
        )
    except Exception as e:
        logger.warning("send session file: %s", e)

        try:
            if string_session:
                await bot.send_message(
                    chat_id,
                    f"🔐 <b>Session</b>\n<code>{html.escape(string_session[:3500])}</code>",
                    parse_mode=ParseMode.HTML,
                )
        except Exception:
            pass

async def cheap_me() -> dict:
    cached = _cheap_cache_get("cheap_me", ttl=20.0)
    if cached is not None:
        return cached
    res = await cheap_request("GET", "/wallet")
    if not res.get("ok"):
        return {"ok": False, "error": res.get("error") or "wallet failed"}
    data = res.get("data") or {}
    try:
        bal = float(data["balance"]) if data.get("balance") is not None else (
            float(data["balance_paise"]) / 100.0 if data.get("balance_paise") is not None else 0.0
        )
    except (TypeError, ValueError):
        bal = 0.0
    out = {"ok": True, "balance": bal, "balance_usd": None, "user": data, "stats": {"balance": bal}, "raw": data}
    _cheap_cache_set("cheap_me", out)
    return out

async def cheap_terminate_bot(order_no: str) -> dict:
    order_no = (order_no or "").strip()
    if not order_no:
        return {"ok": False, "error": "Missing order number"}
    for path, body in (
        (f"/orders/{order_no}/terminate-bot-session", {}),
        (f"/orders/{order_no}/terminate", {"type": "bot"}),
    ):
        res = await cheap_request("POST", path, json_body=body)
        if res.get("ok"):
            return {"ok": True, "message": "Bot connection terminated. Your login sessions stay active.", "raw": res.get("data")}
    return {"ok": True, "message": "Terminate requested. If still active, log out from Telegram → Settings → Devices."}

async def cheap_terminate_all(order_no: str) -> dict:
    order_no = (order_no or "").strip()
    if not order_no:
        return {"ok": False, "error": "Missing order number"}
    for path, body in (
        (f"/orders/{order_no}/terminate-sessions", {}),
        (f"/orders/{order_no}/terminate", {"type": "all"}),
    ):
        res = await cheap_request("POST", path, json_body=body)
        if res.get("ok"):
            return {"ok": True, "message": "All other sessions terminated (bot connection kept where supported).", "raw": res.get("data")}
    return {"ok": True, "message": "Terminate other sessions in Telegram → Settings → Devices (within 24h of login)."}

def capi_category_meta(cat: str) -> dict:
    cat = (cat or "phishing").lower()
    if cat in ("auto", "autoreg"):
        return {
            "key": "autoreg",
            "title": "Autoreg TG Accounts",
            "origin": "autoreg",
            "premium": None,
            "emoji": "🔄",
        }
    if cat in ("prem", "premium"):
        return {
            "key": "premium",
            "title": "Premium TG Accounts",
            "origin": None,
            "premium": "yes",

            "premium_min_days": 0,
            "emoji": "⭐",
        }

    return {
        "key": "phishing",
        "title": "Phishing TG Accounts",
        "origin": None,
        "premium": None,
        "emoji": "⭐",
    }

def capi_base_filters(cat: str, user_filters: dict = None) -> dict:
    meta = capi_category_meta(cat)
    f = dict(user_filters or {})

    if meta["key"] == "autoreg":

        f["origin"] = "autoreg"
        f["origins_allow"] = ["autoreg", "self_registration"]
        f["_origins_allow"] = ["autoreg", "self_registration"]
    elif meta["key"] == "phishing":

        if str(f.get("origin") or "").lower() in ("any", ""):
            f.pop("origin", None)
        f.pop("_origins_allow", None)
        f.pop("origins_allow", None)
    elif meta.get("origin") and not f.get("origin"):
        f["origin"] = meta["origin"]
    if meta.get("premium"):
        f["premium"] = meta["premium"]

    if meta.get("key") == "premium":
        f["premium"] = "yes"
        f.pop("premium_min_days", None)
    elif meta.get("premium_min_days") is not None:
        try:
            pmd = int(meta["premium_min_days"])
        except (TypeError, ValueError):
            pmd = 0
        if pmd > 0:
            f["premium_min_days"] = pmd
            f["premium"] = "yes"
        else:
            f.pop("premium_min_days", None)

    out = {k: v for k, v in f.items() if v not in (None, "", "any") or k.startswith("_")}
    return out

async def cheap_country_min_prices(cat: str, filters: dict = None, countries: list = None) -> dict:

    meta = capi_category_meta(cat)
    f = capi_base_filters(cat, filters)
    cache_key = f"capi_mins_v12:{meta['key']}:{json.dumps(f, sort_keys=True, default=str)}"
    cached = _cheap_cache_get(cache_key, ttl=90.0)
    if cached is not None and isinstance(cached, dict) and cached:
        return {"ok": True, "prices": cached}

    listing = countries
    if not listing:
        cres = await cheap_countries()
        listing = cres.get("countries") or [] if cres.get("ok") else []

    cparams = {"sort": "price"}
    origin = str(f.get("origin") or "").lower()
    origins_allow = f.get("_origins_allow") or f.get("origins_allow")
    if origins_allow and isinstance(origins_allow, (list, tuple)):
        joined = ",".join(str(x).strip().lower() for x in origins_allow if str(x).strip())
        if joined:
            cparams["origin"] = joined
    elif origin and origin not in ("any", ""):
        cparams["origin"] = origin
    prem = str(f.get("premium") or "").lower()
    if prem == "yes" or meta.get("key") == "premium":
        cparams["premium"] = True
    elif prem == "no":
        cparams["premium"] = False
    spam = str(f.get("spam") or "").lower()
    if spam in ("no", "clean"):
        cparams["spam"] = "no"
    elif spam in ("yes", "has", "spammed"):
        cparams["spam"] = "has"
    try:
        pmd = f.get("premium_min_days")
        if pmd is not None and int(pmd) > 0:
            cparams["premium_min_days"] = int(pmd)
            cparams["premium"] = True
    except (TypeError, ValueError):
        pass

    def _prices_from_country_items(items) -> dict:
        out = {}
        if not isinstance(items, list):
            return out
        for c in items:
            if not isinstance(c, dict):
                continue
            code = str(c.get("code") or c.get("iso2") or c.get("country") or "").upper()
            if not code:
                continue
            iso2 = to_iso2(code) or (code if len(code) == 2 else "")
            if iso2:
                code = iso2.upper()
            try:
                stock = int(c.get("count") or c.get("stock") or c.get("qty") or 0)
            except (TypeError, ValueError):
                stock = 0
            p = 0.0
            try:
                if c.get("from_paise") is not None:
                    p = float(c["from_paise"]) / 100.0
                elif c.get("price") is not None:
                    p = float(c["price"])
                elif c.get("from_display"):
                    p = float(str(c["from_display"]).replace("₹", "").replace(",", "").strip() or 0)
            except (TypeError, ValueError):
                p = 0.0
            if p > 0:
                p = cheap_final_price(p)
            if p > 0:
                prev = out.get(code)
                if prev is None or p < prev:
                    out[code] = p
        return out

    prices = {}
    try:
        cres = await asyncio.wait_for(
            cheap_request("GET", "/catalog/countries", params=cparams),
            timeout=12.0,
        )
        if cres and cres.get("ok"):
            body = cres.get("data") if isinstance(cres.get("data"), dict) else {}
            items = body.get("items") or body.get("countries") or body.get("popular") or []
            prices = _prices_from_country_items(items)
            if not prices and "," in str(cparams.get("origin") or ""):
                cparams2 = dict(cparams)
                cparams2["origin"] = str(cparams["origin"]).split(",")[0].strip()
                cres2 = await cheap_request("GET", "/catalog/countries", params=cparams2)
                if cres2 and cres2.get("ok"):
                    body2 = cres2.get("data") if isinstance(cres2.get("data"), dict) else {}
                    items2 = body2.get("items") or body2.get("countries") or []
                    prices = _prices_from_country_items(items2)
    except Exception as e:
        logger.debug("catalog/countries filtered: %s", type(e).__name__)

    extra = {
        k: v for k, v in f.items()
        if not str(k).startswith("_") and v not in (None, "", "any")
        and k not in ("origins_allow",)
    }
    if not prices and meta.get("key") == "phishing" and not extra and listing:
        for c in listing:
            code = str(c.get("code") or "").upper()
            if not code:
                continue
            try:
                p = float(c.get("price") or 0)
            except (TypeError, ValueError):
                p = 0.0
            if p > 0 and int(c.get("stock") or c.get("count") or 0) > 0:
                prices[code] = p

    if len(prices) >= 12:
        _cheap_cache_set(cache_key, prices)
        return {"ok": True, "prices": prices}

    params_base = {
        "available": True,
        "sort": "price_asc",
        "per_page": int(globals().get("CHEAP_COUNTRY_SCAN_PER_PAGE") or 100),
    }
    if cparams.get("origin"):
        params_base["origin"] = cparams["origin"]
    if "premium" in cparams:
        params_base["premium"] = cparams["premium"]
    if cparams.get("spam"):
        params_base["spam"] = cparams["spam"]
        if cparams["spam"] == "no":
            params_base["spam_free"] = True
    if cparams.get("premium_min_days"):
        params_base["premium_min_days"] = cparams["premium_min_days"]
        params_base["premium"] = True

    max_pages = int(globals().get("CHEAP_COUNTRY_SCAN_PAGES") or 30)
    concurrency = int(globals().get("CHEAP_COUNTRY_SCAN_CONCURRENCY") or 8)
    failures = 0
    stop = False

    async def fetch_page(page: int):
        nonlocal failures, stop
        if stop:
            return
        p = dict(params_base)
        p["page"] = page
        try:
            res = await asyncio.wait_for(cheap_request("GET", "/catalog", params=p), timeout=14.0)
        except Exception:
            failures += 1
            return
        if not res or not res.get("ok"):
            failures += 1
            return
        body = res.get("data") if isinstance(res.get("data"), dict) else res
        raw_items = body.get("items") if isinstance(body, dict) else []
        if not isinstance(raw_items, list):
            raw_items = []
        if not raw_items:
            stop = True
            return
        has_next = bool(body.get("has_next")) if isinstance(body, dict) else bool(raw_items)
        for it in raw_items:
            if not isinstance(it, dict) or it.get("available") is False:
                continue
            norm = _cheap_normalize_account(it)
            if not norm or not norm.get("id"):
                continue
            try:
                pr = float(norm.get("price") or 0)
            except (TypeError, ValueError):
                pr = 0.0
            if pr <= 0:
                continue
            code = str(norm.get("country") or "").upper()
            if not code:
                continue
            iso2 = to_iso2(code) or (code if len(code) == 2 else "")
            if iso2:
                code = iso2.upper()
            prev = prices.get(code)
            if prev is None or pr < prev:
                prices[code] = pr
        if not has_next:
            stop = True

    try:
        for start in range(1, max_pages + 1, concurrency):
            if stop and len(prices) >= 20:
                break
            batch = list(range(start, min(start + concurrency, max_pages + 1)))
            await asyncio.wait_for(
                asyncio.gather(*[fetch_page(i) for i in batch], return_exceptions=True),
                timeout=16.0,
            )
            if len(prices) >= 40:
                break
    except asyncio.TimeoutError:
        pass

    if prices:
        _cheap_cache_set(cache_key, prices)
        return {"ok": True, "prices": prices}

    if listing and meta.get("key") == "phishing":
        for c in listing:
            code = str(c.get("code") or "").upper()
            try:
                p = float(c.get("price") or 0)
            except (TypeError, ValueError):
                p = 0.0
            if code and p > 0 and int(c.get("stock") or 0) > 0:
                prices[code] = p
        if prices:
            _cheap_cache_set(cache_key, prices)
            return {"ok": True, "prices": prices}

    if failures and not prices:
        return {"ok": False, "prices": {}, "error": "API temporarily unavailable. Tap Retry."}
    return {"ok": True, "prices": prices}

def build_capi_catalog_kb(
    countries: list,
    prices: dict,
    cat: str,
    page: int = 1,
    filters: dict = None,
    sort: str = "asc",
):

    meta = capi_category_meta(cat)
    filters = filters or {}
    ftok = _cheap_filters_token(filters)
    page_size = 20
    sort = "desc" if str(sort).lower() in ("desc", "high", "h") else "asc"

    by_code = {}
    for c in countries or []:
        code = str(c.get("code") or "").upper()
        if code:
            by_code[code] = c

    rows_data = []
    for code, p in (prices or {}).items():
        try:
            p = float(p or 0)
        except (TypeError, ValueError):
            continue
        if p <= 0:
            continue
        c = by_code.get(code) or {"code": code, "name": code}
        iso2 = to_iso2(str(c.get("iso2") or code)) or to_iso2(code)
        flag = iso_flag(iso2) if iso2 else "🌍"
        name = (c.get("name") or code)[:16]
        rows_data.append({"code": code, "iso2": iso2, "flag": flag, "name": name, "price": p})

    try:
        _min_p = filters.get("min_price")
        _max_p = filters.get("max_price")
        if _min_p is not None:
            _min_p = float(_min_p)
            rows_data = [r for r in rows_data if r["price"] >= _min_p]
        if _max_p is not None:
            _max_p = float(_max_p)
            rows_data = [r for r in rows_data if r["price"] <= _max_p]
    except (TypeError, ValueError):
        pass

    reverse = sort == "desc"
    rows_data.sort(key=lambda x: x["price"], reverse=reverse)

    total = len(rows_data)
    total_pages = max(1, (total + page_size - 1) // page_size) if total else 1
    page = max(1, min(int(page or 1), total_pages))
    start_i = (page - 1) * page_size
    slice_ = rows_data[start_i:start_i + page_size]

    kb_rows = []
    row = []
    for it in slice_:
        label = f"{it['flag']} {it['name']} | {fmt_price(it['price'])}"[:64]
        row.append(btn(label, f"capi_c_{meta['key']}_{it['code']}_{ftok}", style="success"))
        if len(row) == 2:
            kb_rows.append(row)
            row = []
    if row:
        kb_rows.append(row)

    nav = []
    if page > 1:
        nav.append(btn("«", f"capi_cat_{meta['key']}_{page-1}_{ftok}_{sort}", style="primary"))
    for p in range(max(1, page - 2), min(total_pages, page + 2) + 1):
        mark = f"[{p}]" if p == page else str(p)
        nav.append(btn(mark, f"capi_cat_{meta['key']}_{p}_{ftok}_{sort}", style="primary"))
    if page < total_pages:
        nav.append(btn("»", f"capi_cat_{meta['key']}_{page+1}_{ftok}_{sort}", style="primary"))
    if nav:
        if len(nav) > 8:
            kb_rows.append(nav[:8])
            if nav[8:]:
                kb_rows.append(nav[8:])
        else:
            kb_rows.append(nav)

    min_p = filters.get("min_price")
    max_p = filters.get("max_price")
    if min_p is not None or max_p is not None:
        lo = f"₹{int(float(min_p))}" if min_p is not None else "₹0"
        hi = f"₹{int(float(max_p))}" if max_p is not None else "∞"
        price_btn_label = f"💰 Price · {lo} – {hi}"
    else:
        price_btn_label = "💰 • Set Pricing •" if sort == "asc" else "💰 Price · Any · High to Low"

    kb_rows.append([
        btn("← Back", "shop", style="primary"),
        btn("🔎 Search", f"capi_search_{meta['key']}", style="primary"),
        btn("⚙ Filters", f"capi_filt_{meta['key']}_{ftok}", style="primary"),
    ])
    kb_rows.append([btn(price_btn_label, f"capi_pricewin_{meta['key']}_{ftok}_{sort}", style="primary")])

    spam_l = str(filters.get("spam") or "any")
    day_l = filters.get("daybreak")
    origin_l = str(filters.get("origin") or "any")
    bits = []
    if spam_l != "any":
        bits.append(f"spam={spam_l}")
    if day_l:
        bits.append(f"daybreak≥{day_l}")
    if origin_l not in ("any", ""):
        bits.append(f"origin={origin_l}")
    filt_note = ("\n🖱 Filters · " + " · ".join(bits)) if bits else ""

    sort_txt = "Low → High" if sort == "asc" else "High → Low"
    msg = (
        f"{divider()}\n"
        f"{meta['emoji']} <b>{meta['title']}</b>\n"
        f"{divider()}\n\n"
        f"📦 <b>{total}</b> countries · page <b>{page}</b>/<b>{total_pages}</b>\n"
        f"↕️ Sorted · <b>{sort_txt}</b>{filt_note}\n"
        f"⚡ Live stock · tap a country to view up to 18 offers\n"
        f"♾ <i>Buy at your own risk. No refunds.</i>\n\n"
        f"👇 <i>Select a country:</i>"
    )
    return msg, InlineKeyboardMarkup(kb_rows)

def build_capi_catalog_kb_fallback(
    countries: list,
    cat: str,
    page: int = 1,
    filters: dict = None,
    sort: str = "asc",
    note: str = "",
):

    meta = capi_category_meta(cat)
    filters = filters or {}
    ftok = _cheap_filters_token(filters)
    kb_rows = []
    row = []
    for c in (countries or [])[:20]:
        code = str(c.get("code") or "").upper()
        if not code:
            continue
        iso2 = to_iso2(str(c.get("iso2") or code)) or to_iso2(code)
        flag = c.get("flag") if c.get("flag") and len(str(c.get("flag") or "")) > 2 else iso_flag(iso2)
        name = (c.get("name") or code)[:16]
        label = f"{flag} {name}"[:64]
        row.append(btn(label, f"capi_c_{meta['key']}_{code}_{ftok}", style="success"))
        if len(row) == 2:
            kb_rows.append(row)
            row = []
    if row:
        kb_rows.append(row)
    kb_rows.append([
        btn("🔄 Retry prices", f"capi_cat_{meta['key']}", style="success"),
        btn("← Back", "shop", style="primary"),
    ])
    kb_rows.append([btn("⚙ Filters", f"capi_filt_{meta['key']}_{ftok}", style="primary")])
    msg = note or (
        f"{divider()}\n{meta['emoji']} <b>{meta['title']}</b>\n{divider()}\n\n"
        f"👇 Select a country:"
    )
    return msg, InlineKeyboardMarkup(kb_rows)

def build_capi_accounts_grid_kb(
    items: list,
    cat: str,
    country: str,
    country_name: str = "",
    page: int = 1,
    filters: dict = None,
    has_more: bool = False,
):
    meta = capi_category_meta(cat)
    filters = filters or {}
    ftok = _cheap_filters_token(filters)

    max_offers = int(globals().get("CHEAP_MAX_OFFERS_PER_COUNTRY") or 18)
    page_size = max_offers
    items_all = list(items or [])
    items_all.sort(key=lambda x: float(x.get("price") or 0))
    items_all = items_all[:max_offers]
    total = len(items_all)

    total_pages = 1
    page = 1
    has_more = False
    slice_ = items_all[:page_size]

    iso2 = to_iso2(country)
    flag = iso_flag(iso2) if iso2 else "🌍"
    name = country_name or country

    if iso2 and (not country_name or country_name.upper() == country.upper()):
        mapped = SERVER_COUNTRY_NAMES.get(iso2)
        if mapped:
            name = mapped

    kb_rows = []
    row = []
    for it in slice_:
        price = float(it.get("price") or 0)

        it_flag = it.get("flag") or flag

        if iso2 and it.get("country") and to_iso2(str(it.get("country"))) == iso2:
            it_flag = flag
        label = f"{flag} {name[:12]} | {fmt_price(price)}"[:64]
        row.append(btn(label, f"capi_a_{meta['key']}_{it['id']}", style="success"))
        if len(row) == 2:
            kb_rows.append(row)
            row = []
    if row:
        kb_rows.append(row)

    nav = []
    if page > 1:
        nav.append(btn("← Prev", f"capi_ap_{meta['key']}_{country}_{page-1}_{ftok}", style="primary"))
    if page < total_pages or has_more:
        nav.append(btn("Next →", f"capi_ap_{meta['key']}_{country}_{page+1}_{ftok}", style="primary"))
    if nav:
        kb_rows.append(nav)
    kb_rows.append([
        btn("📦 Bulk Buy", f"capi_bulkc_{meta['key']}_{country}", style="success"),
    ])
    kb_rows.append([
        btn("🔄 Refresh", f"capi_ap_{meta['key']}_{country}_1_{ftok}", style="success"),
        btn("← Back", f"capi_cat_{meta['key']}_1_{ftok}", style="primary"),
    ])

    msg = (
        f"{divider()}\n"
        f"📱 <b>{flag} {html.escape(name)}</b>\n"
        f"{divider()}\n\n"
        f"Showing <b>{total}</b> offer{'s' if total != 1 else ''}\n"
        f"<i>Tap an offer to preview & buy</i>"
    )
    return msg, InlineKeyboardMarkup(kb_rows)

def build_capi_filter_kb_cat(cat: str, filters: dict = None) -> tuple:

    meta = capi_category_meta(cat)
    filters = dict(filters or {})
    ftok = _cheap_filters_token(filters)
    spam = str(filters.get("spam") or "any")
    daybreak = filters.get("daybreak")
    origin = str(filters.get("origin") or "any")

    spam_label = {"any": "Any", "no": "No", "yes": "Yes"}.get(spam, spam)
    day_label = f"{daybreak} Day" if daybreak else "Any"
    day_cycle = [None, 1, 3, 7, 14, 30]
    try:
        di = day_cycle.index(int(daybreak) if daybreak not in (None, "", "0") else None)
        day_next = day_cycle[(di + 1) % len(day_cycle)]
    except (ValueError, TypeError):
        day_next = 1

    spam_next = {"any": "no", "no": "yes", "yes": "any"}.get(spam, "any")
    f_spam = dict(filters)
    f_spam["spam"] = spam_next

    f_day = dict(filters)
    if day_next:
        f_day["daybreak"] = day_next
    else:
        f_day.pop("daybreak", None)

    is_autoreg = meta["key"] == "autoreg"
    is_phishing = meta["key"] == "phishing"
    is_premium = meta["key"] == "premium"

    if is_autoreg:
        origin_label = "Auto-register"
        origin_row = None
    else:

        origin_cycle = ["any"] + list(CHEAP_ORIGIN_VALUES)
        try:
            oi = origin_cycle.index(origin if origin in origin_cycle else "any")
            origin_next = origin_cycle[(oi + 1) % len(origin_cycle)]
        except ValueError:
            origin_next = "any"
        origin_labels = dict(CHEAP_ORIGINS)
        origin_label = "All (mix)" if origin in ("any", "", None) else origin_labels.get(origin, origin)
        f_origin = dict(filters)
        if origin_next and origin_next != "any":
            f_origin["origin"] = origin_next
        else:
            f_origin.pop("origin", None)
        origin_row = True

    msg = (
        f"<b>{meta['title']} — Filters</b>\n\n"
        f"<code>Spamblock : {spam_label}\n"
        f"Last Actv : {day_label}\n"
        f"Origin    : {origin_label}</code>\n\n"
        f"Select an option below to modify:"
    )
    rows = [
        [
            btn("Spam Block", f"capi_fc_{meta['key']}_{_cheap_filters_token(f_spam)}", style="primary"),
            btn(f"Last Activity: {day_label}", f"capi_fc_{meta['key']}_{_cheap_filters_token(f_day)}", style="primary"),
        ],
    ]
    if is_autoreg:
        rows.append([btn(f"Origin: Auto-register 🔒", "capi_noop", style="primary")])
    else:

        rows.append([
            btn(f"Origin: {origin_label}", f"capi_fc_{meta['key']}_{_cheap_filters_token(f_origin)}", style="primary"),
        ])
    rows.append([btn("← Back (Apply Filters)", f"capi_cat_{meta['key']}_1_{ftok}", style="primary")])
    return msg, InlineKeyboardMarkup(rows)

def build_capi_preview_detail(acc: dict, bal: float) -> str:

    raw = acc.get("raw") if isinstance(acc.get("raw"), dict) else {}

    cc = str(acc.get("country") or raw.get("country") or "").strip()
    iso2 = to_iso2(cc) if cc else ""
    country = (
        str(acc.get("country_name") or raw.get("country_name") or "").strip()
        or (SERVER_COUNTRY_NAMES.get(iso2) if iso2 else "")
        or cc
        or "—"
    )

    origin_raw = str(acc.get("origin") or raw.get("origin") or "").strip()
    origin_label = str(acc.get("origin_label") or raw.get("origin_label") or "").strip()
    if not origin_label and origin_raw:
        origin_label = origin_raw.replace("_", " ").title()
    if not origin_label:
        origin_label = "—"
    resale_org = str(
        raw.get("resale_org")
        or raw.get("reseller")
        or origin_label
        or "—"
    )

    spam_s = str(acc.get("spam") or raw.get("spam") or "unknown").lower()
    if spam_s in ("yes", "1", "true"):
        spam_txt = "Yes"
    elif spam_s in ("no", "0", "false"):
        spam_txt = "No"
    else:
        spam_txt = "Unknown"

    prem_raw = acc.get("premium") if acc.get("premium") is not None else raw.get("premium")
    prem_yes = str(prem_raw).lower() in ("yes", "1", "true")
    prem_exp = (
        acc.get("premium_expires")
        or raw.get("premium_expires")
        or raw.get("premium_until")
        or raw.get("telegram_premium_expires")
        or raw.get("premium_expiry")
        or raw.get("premium_till")
    )
    if prem_yes:
        till = _cheap_fmt_date(prem_exp)
        prem_txt = f"Yes (till {till})" if till else "Yes"
    else:
        prem_txt = "No"

    uploaded = _cheap_fmt_ts(acc.get("uploaded_at") or raw.get("uploaded_at"))
    last_seen = _cheap_fmt_ts(acc.get("last_seen") or raw.get("last_seen"))

    ch = acc.get("channels") if acc.get("channels") is not None else raw.get("channels") or 0
    grp = acc.get("chats") if acc.get("chats") is not None else raw.get("chats") or 0
    if raw.get("conversations") is not None and not grp:
        grp = raw.get("conversations") or 0
    adm = acc.get("admin_of") if acc.get("admin_of") is not None else raw.get("admin_of") or 0
    groups_line = f"{ch} Ch | {grp} Grp | {adm} Adm"

    email_txt = _cheap_yn(acc.get("email") or raw.get("email"))
    twofa_txt = _cheap_yn(acc.get("password") or raw.get("password"))
    personal_txt = _cheap_yn(acc.get("personal") or raw.get("personal") or "no")

    price = float(acc.get("price") or 0)
    usd = price / 100.0 if price else 0.0

    body = "\n".join([
        f"Uploaded  : {uploaded}",
        f"Country   : {country}",
        f"Origin    : {origin_label}",
        f"Resale Org: {resale_org}",
        f"Last Seen : {last_seen}",
        f"Premium   : {prem_txt}",
        f"Groups/Ch : {groups_line}",
        f"Spam Block: {spam_txt}",
        f"2FA Pass  : {twofa_txt}",
        f"Email     : {email_txt}",
        f"Personal  : {personal_txt}",
    ])

    disclaimer = ""
    if prem_yes and price < 50:
        disclaimer = "\n<i>⚠️ premium not guaranteed</i>\n"
    return (
        f"<b>Confirm Purchase</b>\n\n"
        f"<b>Account Data</b>\n"
        f"<blockquote><code>{html.escape(body)}</code></blockquote>\n"
        f"{disclaimer}"
        f"<b>Price:</b> {fmt_price(price)} <i>(${usd:.2f})</i>\n"
        f"<b>Your Wallet:</b> {fmt_price(bal)}\n"
        f"Amount will be deducted from your bot wallet.\n\n"
        f"<b>Confirm?</b>"
    )

def _is_2fa_protected_account(password=None, acc=None) -> bool:

    candidates = [password]
    if isinstance(acc, dict):
        raw = acc.get("raw") if isinstance(acc.get("raw"), dict) else {}
        candidates.extend([
            acc.get("two_fa"),
            acc.get("password"),
            raw.get("two_fa"),
            raw.get("password"),
        ])
    for val in candidates:
        if val is True:
            return True
        s = str(val or "").strip().lower()
        if s in ("yes", "true", "1"):
            return True
        if s in ("", "no", "false", "0", "none", "null", "—", "-", "n/a"):
            continue

        if len(s) >= 1:
            return True
    return False

def build_capi_success_msg(phone, price, new_bal, order_no, dc=None) -> str:
    lines = [
        f"<b>Purchase Successful!</b>",
        f"",
        f"<b>Price Paid:</b> {fmt_price(price)}",
        f"<b>Phone:</b> <code>{html.escape(phone or '—')}</code>",
    ]
    if dc is not None:
        lines.append(f"<b>DC ID:</b> {html.escape(str(dc))}")
    lines.append(f"<b>Remaining Balance:</b> {fmt_price(new_bal)}")
    lines.append("")
    lines.append("════════════════════")
    lines.append("<b>Login Instructions</b>")
    lines.append("════════════════════")
    lines.append("")
    lines.append("1. Enter phone number in Telegram")
    lines.append("2. Request OTP from one of these apps:")
    lines.append("")
    lines.append("⭐ <b>Nicegram</b>")
    lines.append("⭐ <b>Telegraph</b>")
    lines.append("⭐ <b>Nekogram</b>")
    lines.append("")
    lines.append("<b>👉 OTP inhein apps se bhejo — Official Telegram se nahi.</b>")
    lines.append("")
    lines.append("3. Bot mein <b>Get Telegram Code</b> tap karke OTP lo")
    lines.append("4. OTP se login karo")
    lines.append("5. <b>Terminate Sessions</b> jab kaam ho jaye")
    lines.append("")
    lines.append(
        "<i>Note: This account is also logged in on another device. "
        "You can logout other sessions manually after 24 hours.</i>"
    )
    lines.append("")
    lines.append(f"🧾 Order: <code>{html.escape(order_no or '')}</code>")
    return "\n".join(lines)

def _format_order_account_quote(meta: dict, phone: str = "") -> str:

    ad = meta.get("account_details") if isinstance(meta.get("account_details"), dict) else {}
    if not ad:
        ad = meta if isinstance(meta, dict) else {}

    def _rel(ts):
        if not ts:
            return "—"
        try:
            if isinstance(ts, str) and not str(ts).replace(".", "").isdigit():
                return str(ts)[:20]
            val = float(ts)
            if val > 10_000_000_000:
                val /= 1000.0
            return datetime.utcfromtimestamp(val).strftime("%d %b %Y")
        except Exception:
            return str(ts)[:20]

    def _yn(v):
        if v is True or str(v).lower() in ("1", "yes", "true", "has"):
            return "Yes"
        if v is False or str(v).lower() in ("0", "no", "false"):
            return "No"
        return "—" if v in (None, "", "unknown") else str(v)

    phone_cc = country_from_phone(phone) if phone else ""

    country = phone_cc or to_iso2(str(ad.get("list_country") or meta.get("country") or "")) or ad.get("list_country") or meta.get("country") or "—"
    origin = ad.get("origin_label") or ad.get("origin") or meta.get("origin") or "—"
    if isinstance(origin, str) and origin.islower():
        origin = origin.replace("_", " ").title()
    spam = _yn(ad.get("spam") or meta.get("spam"))
    prem_raw = ad.get("premium")
    prem = _yn(prem_raw)
    if prem == "Yes" and ad.get("premium_expires"):
        prem = f"Yes (till {_rel(ad.get('premium_expires'))})"
    ch = ad.get("channels") or 0
    grp = ad.get("groups") or 0
    adm = ad.get("admin_of") or 0
    try:
        ch, grp, adm = int(ch or 0), int(grp or 0), int(adm or 0)
    except Exception:
        ch = grp = adm = 0
    email = _yn(ad.get("email"))
    personal = _yn(ad.get("personal"))
    twofa = _yn(meta.get("password") or meta.get("twofa") or ad.get("has_2fa"))
    if meta.get("password") not in (None, "", "null", "None"):
        twofa = "Yes"
    lines = [
        f"Uploaded  : {_rel(ad.get('uploaded_at'))}",
        f"Country   : {country}",
        f"Origin    : {origin}",
        f"Resale Org: {origin}",
        f"Last Seen : {_rel(ad.get('last_seen'))}",
        f"Premium   : {prem}",
        f"Groups/Ch : {ch} Ch | {grp} Grp | {adm} Adm",
        f"Spam Block: {spam}",
        f"2FA Pass  : {twofa}",
        f"Email     : {email}",
        f"Personal  : {personal}",
    ]
    return "\n".join(lines)

def _format_admin_order_details(order_id, row, meta, buyer_row=None) -> str:

    phone = str(meta.get("phone") or meta.get("number") or "").strip()
    order_no = str(meta.get("order_no") or meta.get("provider_order_id") or "").strip()
    amount = row["amount"] if row else 0
    date_s = str(row["created_at"])[:19] if row else "—"
    cat = str(meta.get("category") or meta.get("type") or "—").title()
    spam = meta.get("account_details", {}).get("spam") if isinstance(meta.get("account_details"), dict) else None
    if str(spam).lower() in ("no", "0", "false"):
        type_line = f"{cat} (Non-spam)"
    elif str(spam).lower() in ("yes", "1", "true", "has"):
        type_line = f"{cat} (Spam)"
    else:
        type_line = cat
    phone_iso = country_from_phone(phone) or str(meta.get("country") or "")
    iso2 = (to_iso2(phone_iso) or (phone_iso if len(str(phone_iso or "")) == 2 else "") or "").upper()
    fl = iso_flag(iso2) if iso2 else "🌍"
    cname = SERVER_COUNTRY_NAMES.get(iso2, "") or (server_country_name(iso2) if iso2 else "") or phone_iso or "—"
    status = str(meta.get("status") or "completed")
    st_txt = "Completed" if status.lower() in ("completed", "complete", "done", "") else status
    otp_st = str(meta.get("otp_status") or ("received" if meta.get("otp") or meta.get("last_code") else "pending"))
    if meta.get("otp") or meta.get("last_code"):
        otp_st = f"Received ({meta.get('otp') or meta.get('last_code')})"
    quote = _format_order_account_quote(meta, phone)

    buyer_block = ""
    if buyer_row:
        buyer_block = (
            f"\n👤 <b>Buyer:</b> {html.escape(str(buyer_row['first_name'] or '—'))}\n"
            f"📛 <b>Username:</b> @{html.escape(str(buyer_row['username'] or '—'))}\n"
            f"🪪 <b>User ID:</b>\n<code>{buyer_row['user_id']}</code>\n"
            f"💰 <b>Wallet:</b> {fmt_price(buyer_row['balance'] or 0)}\n"
            f"📈 <b>Spent / Orders:</b> {fmt_price(buyer_row['total_spent'] or 0)} · {buyer_row['total_orders'] or 0}\n"
        )

    return (
        f"✦━━━━━━━━━━━━━━━━━━━━✦\n"
        f"📑 <b>ORDER DETAILS</b>\n"
        f"✦━━━━━━━━━━━━━━━━━━━━✦\n\n"
        f"📑 <b>Order ID:</b>\n<code>{html.escape(order_id)}</code>\n"
        f"📅 <b>Date:</b> {html.escape(date_s)}\n"
        f"💰 <b>Amount:</b> {fmt_price(amount)}\n"
        f"{buyer_block}\n"
        f"{fl} <b>Country:</b> {html.escape(str(cname))}\n"
        f"📋 <b>Type:</b> {html.escape(type_line)}\n"
        f"📲 <b>Phone:</b>\n<code>{html.escape(phone or '—')}</code>\n\n"
        f"📄 <b>Account details:</b>\n"
        f"<blockquote><code>{html.escape(quote)}</code></blockquote>\n\n"
        f"<b>Order status</b> — {html.escape(st_txt)}\n"
        f"<b>OTP status</b> — {html.escape(str(otp_st))}"
    )

def build_capi_otp_msg(code: str, phone: str = "", received: str = "just now") -> str:

    code = str(code or "").strip()
    lines = [
        "<b>Telegram Login Code</b>",
        "",
        f"<b>OTP:</b> <code>{html.escape(code)}</code>",
        f"<b>Received:</b> {html.escape(received or 'just now')}",
        "",
        "<i>Use this code to login.</i>",
        "<i>Tap Refresh to get a newer code.</i>",
    ]
    return "\n".join(lines)

def capi_otp_actions_kb(order_no: str) -> InlineKeyboardMarkup:

    return InlineKeyboardMarkup([
        [btn("🔄 Refresh OTP", f"capi_otp_{order_no}", style="success")],
        [btn("Terminate Bot Connection", f"capi_termbot_{order_no}", style="primary")],
        [btn("Terminate All Sessions", f"capi_termall_{order_no}", style="danger")],
    ])

def capi_order_actions_kb(order_no: str, cat: str = "phishing", *, include_browse: bool = True) -> InlineKeyboardMarkup:

    rows = [
        [btn("📲 Get OTP Code", f"capi_otp_{order_no}", style="success")],
        [btn("🔌 Terminate Bot Connection", f"capi_termbot_{order_no}", style="primary")],
        [btn("🗑 Terminate All Sessions", f"capi_termall_{order_no}", style="danger")],
        [btn("📦 My Orders", "orders", style="primary"), btn("🏠 Home", "menu", style="primary")],
    ]
    if include_browse:
        rows.insert(3, [btn("Browse More", f"capi_cat_{cat}", style="success")])
    return InlineKeyboardMarkup(rows)

def build_capi_success_kb(order_no: str, cat: str = "phishing") -> InlineKeyboardMarkup:
    meta = capi_category_meta(cat)
    return InlineKeyboardMarkup([
        [btn("Get Telegram Code (OTP)", f"capi_otp_{order_no}", style="success")],
        [btn("Terminate Bot Connection", f"capi_termbot_{order_no}", style="primary")],
        [btn("Terminate All Sessions", f"capi_termall_{order_no}", style="danger")],
        [btn("Clean Account (Chats + All)", f"capi_termall_{order_no}", style="primary")],
        [
            btn("My Orders", "orders", style="primary"),
            btn("Browse More", f"capi_cat_{meta['key']}_1_any_any_any_0", style="success"),
        ],
    ])

def _cheap_filters_token(filters: dict) -> str:

    filters = filters or {}
    spam = str(filters.get("spam") or "any")[:3]
    prem = str(filters.get("premium") or "any")[:3]
    origin = str(filters.get("origin") or "any").replace("_", "~")[:24]
    nsb = "1" if filters.get("nsb") in (True, "1", "true", "yes") else "0"
    day = str(filters.get("daybreak") or "0")
    return "_".join([spam, prem, origin, nsb, day])

def _cheap_parse_filters_token(token: str) -> dict:
    parts = (token or "any_any_any_0_0").split("_")
    while len(parts) < 5:
        parts.append("0" if len(parts) >= 3 else "any")
    spam_map = {"any": "any", "yes": "yes", "no": "no", "y": "yes", "n": "no"}
    spam = spam_map.get(parts[0], parts[0] if parts[0] in ("yes", "no", "any") else "any")
    prem = spam_map.get(parts[1], parts[1] if parts[1] in ("yes", "no", "any") else "any")
    origin_raw = parts[2] if parts[2] and parts[2] != "any" else None
    origin = origin_raw.replace("~", "_") if origin_raw else None
    nsb = parts[3] == "1"
    try:
        day = int(parts[4]) if parts[4] not in ("0", "any", "") else None
    except (TypeError, ValueError):
        day = None
    f = {"spam": spam, "premium": prem}
    if origin:
        f["origin"] = origin
    if nsb:
        f["nsb"] = True
    if day:
        f["daybreak"] = day
    return f

def build_cheap_countries_kb(countries: list, page: int = 1):
    try:
        page_size = CHEAP_COUNTRIES_PAGE_SIZE
        items_all = list(countries or [])
        total = len(items_all)
        total_pages = max(1, (total + page_size - 1) // page_size) if total else 1
        page = max(1, min(int(page or 1), total_pages))
        start = (page - 1) * page_size
        items = items_all[start:start + page_size]

        rows = []
        row = []
        for c in items:
            code = str(c.get("code") or "").upper()
            flag = c.get("flag") or iso_flag(code)
            name = (c.get("name") or code)[:18]
            label = f"{flag} {code}"[:40]
            row.append(btn(label, f"capi_c_{code}", style="success"))
            if len(row) == 2:
                rows.append(row)
                row = []
        if row:
            rows.append(row)

        nav = []
        if page > 1:
            nav.append(btn("« Prev", f"capi_page_{page - 1}", style="primary"))
        nav.append(btn(f"• {page}/{total_pages} •", "noop", style="primary"))
        if page < total_pages:
            nav.append(btn("Next »", f"capi_page_{page + 1}", style="primary"))
        if nav:
            rows.append(nav)
        rows.append([
            btn("🔄 Refresh", "tg_accounts", style="success"),
            btn("← Back", "shop", style="primary"),
        ])

        msg = (
            f"{divider()}\n"
            f"📱 <b>TG ACCOUNTS</b>\n"
            f"{divider()}\n\n"
            f"📦 <b>{total}</b> countries with stock\n"
            f"↕️ Sorted after select · <b>Low → High</b>\n"
            f"🖱 Filters available per country\n"
            f"⚡ Instant phone · OTP via bot\n"
            f"♾ <i>Buy at your own risk. No refunds.</i>\n\n"
            f"👇 <i>Select a country:</i>"
        )
        return msg, InlineKeyboardMarkup(rows)
    except Exception as _e_build_cheap_countries_kb:
        logger.error("build_cheap_countries_kb failed (using fallback): %s", _e_build_cheap_countries_kb)
        return []

def build_cheap_accounts_kb(
    items: list,
    country: str,
    page: int = 1,
    filters: dict = None,
    has_more: bool = False,
    total=None,
):
    try:
        filters = filters or {}
        ftok = _cheap_filters_token(filters)
        page_size = CHEAP_ACCOUNTS_PAGE_SIZE
        items_all = list(items or [])

        total_local = len(items_all)
        total_pages = max(1, (total_local + page_size - 1) // page_size) if total_local else 1
        page = max(1, min(int(page or 1), total_pages))
        start = (page - 1) * page_size
        slice_items = items_all[start:start + page_size]

        flag = iso_flag(to_iso2(country)) if to_iso2(country) else "🌍"
        rows = []
        for it in slice_items:
            spam = str(it.get("spam") or "?").lower()
            prem = str(it.get("premium") or "no").lower()
            origin = (it.get("origin_label") or it.get("origin") or "—")[:10]
            spam_tag = "🚫" if spam == "yes" else ("✅" if spam == "no" else "❔")
            prem_tag = "⭐" if prem in ("yes", "1", "true") else ""
            price = float(it.get("price") or 0)
            label = f"{spam_tag}{prem_tag} {fmt_price(price)} · {origin}"[:60]
            rows.append([btn(label, f"capi_a_{it['id']}", style="success")])

        nav = []
        if page > 1:
            nav.append(btn("« Prev", f"capi_ap_{country}_{page - 1}_{ftok}", style="primary"))
        nav.append(btn(f"• {page}/{total_pages} •", "noop", style="primary"))
        if page < total_pages or has_more:
            nav.append(btn("Next »", f"capi_ap_{country}_{page + 1}_{ftok}", style="primary"))
        if nav:
            rows.append(nav)

        spam_l = str(filters.get("spam") or "any")
        prem_l = str(filters.get("premium") or "any")
        filter_hint = ""
        if spam_l != "any" or prem_l != "any" or filters.get("origin") or filters.get("nsb"):
            filter_hint = " ●"

        rows.append([
            btn(f"🖱 Filters{filter_hint}", f"capi_filt_{country}_{ftok}", style="primary"),
            btn("🔄 Refresh", f"capi_ap_{country}_1_{ftok}", style="success"),
        ])
        rows.append([btn("← Countries", "tg_accounts", style="primary")])

        shown_total = total if total is not None else total_local
        msg = (
            f"{divider()}\n"
            f"📱 <b>TG ACCOUNTS</b> — {flag} <b>{html.escape(country)}</b>\n"
            f"{divider()}\n\n"
            f"📦 Showing <b>{total_local}</b> · total ~{shown_total}\n"
            f"↕️ Sorted · <b>Cheap → High</b>\n"
            f"✅ = no spam · 🚫 = spam · ⭐ = premium\n"
            f"♾ <i>Buy at your own risk. No refunds.</i>\n\n"
            f"👇 <i>Select an account:</i>"
        )
        return msg, InlineKeyboardMarkup(rows)
    except Exception as _e_build_cheap_accounts_kb:
        logger.error("build_cheap_accounts_kb failed (using fallback): %s", _e_build_cheap_accounts_kb)
        return []

def build_cheap_filter_kb(country: str, filters: dict = None) -> tuple:
    filters = dict(filters or {})
    ftok = _cheap_filters_token(filters)
    spam = str(filters.get("spam") or "any")
    prem = str(filters.get("premium") or "any")
    origin = str(filters.get("origin") or "any")
    nsb = bool(filters.get("nsb"))

    def _cycle(cur, options):
        try:
            i = options.index(cur)
            return options[(i + 1) % len(options)]
        except ValueError:
            return options[0]

    spam_next = _cycle(spam, ["any", "no", "yes"])
    prem_next = _cycle(prem, ["any", "yes", "no"])

    f_spam = dict(filters)
    f_spam["spam"] = spam_next
    f_prem = dict(filters)
    f_prem["premium"] = prem_next
    f_nsb = dict(filters)
    if nsb:
        f_nsb.pop("nsb", None)
    else:
        f_nsb["nsb"] = True

    spam_label = {"any": "Spam: Any", "no": "Spam: No", "yes": "Spam: Yes"}.get(spam, f"Spam: {spam}")
    prem_label = {"any": "Premium: Any", "yes": "Premium: Yes", "no": "Premium: No"}.get(prem, f"Premium: {prem}")
    nsb_label = "NSB only: ON" if nsb else "NSB only: OFF"

    rows = [
        [btn(spam_label, f"capi_fc_{country}_{_cheap_filters_token(f_spam)}", style="primary")],
        [btn(prem_label, f"capi_fc_{country}_{_cheap_filters_token(f_prem)}", style="primary")],
        [btn(nsb_label, f"capi_fc_{country}_{_cheap_filters_token(f_nsb)}", style="primary")],
        [
            btn("🧹 Clear", f"capi_fc_{country}_any_any_any_0", style="danger"),
            btn("✅ Apply", f"capi_ap_{country}_1_{ftok}", style="success"),
        ],
        [btn("← Back", f"capi_ap_{country}_1_{ftok}", style="primary")],
    ]
    msg = (
        f"{divider()}\n"
        f"🖱 <b>FILTERS</b> — {html.escape(country)}\n"
        f"{divider()}\n\n"
        f"Tap a row to cycle options, then <b>Apply</b>.\n"
        f"• <b>Spam</b> — yes / no / any\n"
        f"• <b>Premium</b> — Telegram Premium\n"
        f"• <b>NSB</b> — never spam-blocked only\n\n"
        f"Results always sort <b>Cheap → High</b>."
    )
    return msg, InlineKeyboardMarkup(rows)

def build_cheap_preview_msg(acc: dict, user_balance: float = 0.0) -> str:
    flag = acc.get("flag") or iso_flag(acc.get("country") or "")
    country = html.escape(str(acc.get("country") or ""))
    name = html.escape(str(acc.get("country_name") or country))
    price = float(acc.get("price") or 0)
    origin = html.escape(str(acc.get("origin_label") or acc.get("origin") or "—"))
    spam = str(acc.get("spam") or "?").lower()
    prem = str(acc.get("premium") or "no").lower()
    email = str(acc.get("email") or "no").lower()
    pwd = str(acc.get("password") or "no").lower()
    spam_txt = {"yes": "Yes 🚫", "no": "No ✅"}.get(spam, spam)
    prem_txt = "Yes ⭐" if prem in ("yes", "1", "true") else "No"
    lines = [
        f"{divider()}",
        f"📱 <b>ACCOUNT PREVIEW</b>",
        f"{divider()}",
        f"",
        f"{flag} <b>{name}</b> (<code>{country}</code>)",
        f"💰 <b>Price:</b> <b>{fmt_price(price)}</b>",
        f"🏷 <b>Origin:</b> {origin}",
        f"📨 <b>Spam:</b> {spam_txt}",
        f"⭐ <b>Premium:</b> {prem_txt}",
        f"📧 <b>Email:</b> {email}",
        f"🔐 <b>2FA set:</b> {pwd}",
    ]
    if acc.get("chats") is not None:
        lines.append(f"💬 Chats: {acc.get('chats')} · Channels: {acc.get('channels')} · Contacts: {acc.get('contacts')}")
    lines.append(f"\n💳 <b>Your balance:</b> {fmt_price(user_balance)}")
    if user_balance < price:
        need = price - user_balance
        lines.append(f"⚠️ Need <b>{fmt_price(need)}</b> more to buy.")
    lines.append("\n♾ <i>Buy at your own risk. No refunds.</i>")
    return "\n".join(lines)

async def qc_s3_request(method: str, path: str, params: dict = None, json_body: dict = None) -> dict:
    return {"ok": False, "error": "QC S3 removed"}

async def qc_s3_wa_service_id() -> str:
    return ""

async def qc_s3_wa_countries() -> dict:
    return {"ok": False, "countries": []}

async def qc_s3_wa_cheapest_offer(country_id: str, service: str = None) -> dict:
    return {"ok": False}

async def qc_s3_wa_buy(country_id: str, operator: str = None, service: str = None) -> dict:
    return {"ok": False, "error": "Removed"}

async def qc_s3_wa_status(order_id: str) -> dict:
    return {"ok": False}

async def qc_s3_wa_cancel(order_id: str) -> dict:
    return {"ok": False}

def _qc_s3_cache_get(key: str, ttl: float = None):
    return None

def _qc_s3_cache_set(key: str, value) -> None:
    pass

def _tgshark_quality_from_entry(c: dict) -> str:
    return "standard"

def iso_flag(code: str) -> str:

    code = (code or "").strip().upper()
    if len(code) != 2 or not code.isalpha():
        return "🌍"
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code)

def strip_flag_emoji(text: str) -> str:

    if not text:
        return ""
    out = []
    i = 0
    s = str(text)
    while i < len(s):
        o = ord(s[i])

        if 0x1F1E6 <= o <= 0x1F1FF:
            i += 1
            continue
        out.append(s[i])
        i += 1
    return " ".join("".join(out).split())

def clean_country_display_name(code: str, raw_name: str = "") -> str:

    code = (code or "").upper()
    mapped = server_country_name(code)
    if mapped and mapped != code:
        return mapped
    return strip_flag_emoji(raw_name) or code

def server_country_name(code: str) -> str:
    code = (code or "").upper()
    return SERVER_COUNTRY_NAMES.get(code, code)

HEARTTG_API_BASE = ""
HEARTTG_API_KEY = ""
QC_S3_API_BASE = ""
QC_S3_API_KEY = ""
QC_S3_WA_SERVICE = ""
WP_PREFER_SERVER = "1"
SERVER_COUNTRIES_PAGE_SIZE = 20
SERVER_ORIGIN_FILTER_KEYS = ("phishing", "resale", "autoreg", "brute", "stealer")
SERVER_CLIST_FILTER_KEYS = ("spam", "premium")

def server_final_price(api_price) -> float:
    try:
        return round(float(api_price or 0), 2)
    except Exception:
        return 0.0

def _wp_cache_get(key: str, ttl: float = None):
    return None

def _wp_cache_set(key: str, value) -> None:
    pass

async def wp_request(path: str, params: dict = None) -> dict:
    return {"ok": False, "error": "Removed"}

async def wp_available_countries(server: str = None) -> dict:
    return {"ok": False, "countries": []}

async def wp_available_countries_merged() -> dict:
    return {"ok": False, "countries": []}

async def wp_get_price_fast(country_code: str, server: str = None) -> dict:
    return {"ok": False}

async def wp_get_price(country_code: str, server: str = None) -> dict:
    return {"ok": False}

async def wp_place_order(country_code: str, server: str = None) -> dict:
    return {"ok": False, "error": "Removed"}

async def wp_get_status(order_id: str, server: str = None) -> dict:
    return {"ok": False}

async def wp_cancel_order(order_id: str, server: str = None) -> dict:
    return {"ok": False}

def build_wp_terms_msg() -> str:
    return "Removed"

def build_wp_countries_kb(countries: list, page: int = 1):
    return "Removed", InlineKeyboardMarkup([[btn("← Shop", "shop", style="primary")]])

def _hearttg_cache_get(key: str, ttl: float = None):
    return None

def _hearttg_cache_set(key: str, value) -> None:
    pass

async def hearttg_request(method: str, path: str, params=None, json_body=None) -> dict:
    return {"ok": False, "error": "Removed"}

async def hearttg_stock(server: int = 1) -> dict:
    return {"ok": False, "items": []}

async def hearttg_server2_countries() -> dict:
    return {"ok": False, "countries": []}

async def hearttg_server2_enrich_prices(*a, **k) -> dict:
    return {"ok": False}

async def hearttg_server2_detail(country: str) -> dict:
    return {"ok": False}

async def hearttg_buy_server2(*a, **k) -> dict:
    return {"ok": False, "error": "Removed"}

async def hearttg_buy_account(*a, **k) -> dict:
    return {"ok": False, "error": "Removed"}

async def hearttg_order_otp(order_id: str) -> dict:
    return {"ok": False}

async def hearttg_order_status(order_id: str) -> dict:
    return {"ok": False}

async def hearttg_poll_otp(*a, **k) -> dict:
    return {"ok": False}

async def hearttg_watch_otp(*a, **k):
    return None

def hearttg_final_price_inr(*a, **k) -> float:
    return 0.0

def _hearttg_extract_otp_fields(res: dict) -> dict:
    return {}

def _htg_save_otp_to_db(*a, **k):
    pass

def _htg_load_otp_cache(*a, **k) -> dict:
    return {}

def vnhotp_final_price_inr(*a, **k) -> float:
    return 0.0

async def vnhotp_request(*a, **k) -> dict:
    return {"ok": False}

async def vnhotp_check() -> dict:
    return {"ok": False}

async def vnhotp_available_countries() -> dict:
    return {"ok": False, "countries": []}

async def vnhotp_country_info(code: str) -> dict:
    return {"ok": False}

async def vnhotp_place_order(code: str) -> dict:
    return {"ok": False}

async def vnhotp_get_code(number: str) -> dict:
    return {"ok": False}

def qc_s2_final_price(api_price) -> float:
    return 0.0

async def qc_s2_request(*a, **k) -> dict:
    return {"ok": False}

async def qc_s2_countries() -> dict:
    return {"ok": False, "countries": []}

async def qc_s2_buy(*a, **k) -> dict:
    return {"ok": False}

async def qc_s2_get_code(order_id: str) -> dict:
    return {"ok": False}

def build_qc_s2_countries_kb(countries: list, page: int = 1):
    return "Removed", InlineKeyboardMarkup([[btn("← Shop", "shop", style="primary")]])

def build_qc_s2_preview_msg(*a, **k) -> str:
    return "Removed"

def _server_cache_get(key: str, ttl: float = None):
    return None

def _server_cache_set(key: str, value) -> None:
    pass

async def server_api_request(*a, **k) -> dict:
    return {"ok": False, "error": "Removed"}

async def server_list_countries(filters=None) -> dict:
    return {"ok": False, "countries": []}

async def server_list_country_items(*a, **k) -> dict:
    return {"ok": False, "items": []}

async def server_fast_buy(item_id: int) -> dict:
    return {"ok": False, "error": "Removed"}

async def server_request_telegram_code(item_id: int) -> dict:
    return {"ok": False}

def server_get_cached_item(item_id: int):
    return None

def server_countries_kb(*a, **k):
    return InlineKeyboardMarkup([[btn("← Shop", "shop", style="primary")]])

def server_country_filter_kb(*a, **k):
    return InlineKeyboardMarkup([[btn("← Shop", "shop", style="primary")]])

def server_country_origin_kb(*a, **k):
    return InlineKeyboardMarkup([[btn("← Shop", "shop", style="primary")]])

def _filter_token(filters=None) -> str:
    return "any"

def _filters_from_token(token: str) -> dict:
    return {}

def _default_server_filters() -> dict:
    return {}

def _parse_server_order_row(delivered_data: str, order_id: str = "") -> dict:

    meta = {}
    raw = delivered_data
    if isinstance(raw, dict):
        meta = dict(raw)
    elif isinstance(raw, str) and raw.strip():
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                meta = obj
            else:
                meta = {"raw": str(obj)[:200]}
        except Exception:

            text = raw.strip()
            meta = {"raw_text": text}

            m = re.search(r"(\+?\d{8,15})", text)
            if m:
                meta["phone"] = m.group(1)
    if order_id and not meta.get("order_id"):
        meta["order_id"] = order_id

    for nest in ("account", "account_details", "credentials", "data", "result"):
        nested = meta.get(nest)
        if isinstance(nested, dict):
            for k, v in nested.items():
                if k not in meta or meta.get(k) in (None, "", "null", "None"):
                    meta[k] = v
            if nest == "account" and "account_details" not in meta:
                meta["account_details"] = nested

    phone = (
        meta.get("phone")
        or meta.get("number")
        or meta.get("phone_number")
        or meta.get("msisdn")
        or ""
    )
    phone = str(phone).strip()
    if phone and not phone.startswith("+") and phone.isdigit():
        phone = "+" + phone
    if phone:
        meta["phone"] = phone
        meta["number"] = phone

    country = (
        meta.get("country")
        or meta.get("country_code")
        or meta.get("iso")
        or meta.get("iso2")
        or ""
    )
    if not country and phone:
        country = country_from_phone(phone) or ""
    if country:
        meta["country"] = str(country).strip()
    return meta

def _order_display_country(meta: dict) -> tuple:

    meta = meta if isinstance(meta, dict) else {}
    phone = str(meta.get("phone") or meta.get("number") or "").strip()
    ad = meta.get("account_details") if isinstance(meta.get("account_details"), dict) else {}

    hints = [
        meta.get("country"),
        meta.get("country_code"),
        meta.get("iso2"),
        meta.get("iso"),
        meta.get("country_name"),
        meta.get("list_country"),
        ad.get("country") if ad else None,
        ad.get("country_code") if ad else None,
        ad.get("list_country") if ad else None,
        ad.get("country_name") if ad else None,
        ad.get("iso2") if ad else None,
    ]
    iso2 = ""
    for h in hints:
        if not h:
            continue
        try:
            iso2 = (iso2_from_any(h) or to_iso2(str(h)) or "").upper()
        except Exception:
            iso2 = ""
        if iso2 and len(iso2) == 2:
            break
    if not iso2 and phone:
        try:
            iso2 = (country_from_phone(phone) or "").upper()
        except Exception:
            iso2 = ""
    if iso2 and len(iso2) != 2:
        iso2 = ""
    flag = iso_flag(iso2) if iso2 else "🌍"
    name = (
        SERVER_COUNTRY_NAMES.get(iso2)
        or (server_country_name(iso2) if iso2 else "")
        or strip_flag_emoji(str(meta.get("country_name") or (ad.get("country_name") if ad else "") or ""))
        or iso2
        or next((str(h).strip() for h in hints if h and len(str(h).strip()) > 2), "")
        or "Unknown"
    )
    return flag, str(name)

def _order_short_date(created_at) -> str:
    try:
        s = str(created_at or "")
        if not s:
            return "—"

        if len(s) >= 10 and s[4] == "-":
            dt = datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S") if len(s) >= 19 else datetime.strptime(s[:10], "%Y-%m-%d")
            return dt.strftime("%d %b")
        return s[:11]
    except Exception:
        return str(created_at or "—")[:11]

def _order_button_label(meta: dict, amount, created_at) -> str:
    flag, cname = _order_display_country(meta if isinstance(meta, dict) else {})
    return f"{flag} {cname} | {fmt_price(amount)}"[:64]

def _order_otp_pending(meta: dict) -> bool:

    if not isinstance(meta, dict):
        return True
    code = (
        meta.get("otp")
        or meta.get("last_code")
        or meta.get("code")
        or meta.get("login_code")
        or meta.get("sms")
        or ""
    )
    if str(code).strip() and str(code).strip().lower() not in ("none", "null", "—", "-"):
        return False
    st = str(meta.get("otp_status") or meta.get("status") or "").strip().lower()
    if st in ("received", "ok", "done", "got", "delivered", "completed", "success"):

        if st in ("received", "got", "delivered") and not str(code).strip():
            return False
        if st in ("received", "got", "delivered"):
            return False
    return True

def _looks_like_phone(value) -> bool:
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    return 8 <= len(digits) <= 15

def build_cheap_terms_msg(flag: str, name: str, server_label: str, price: float, balance_line: str) -> str:

    return (
        f"{divider()}\n"
        f"🛒 <b>Order Confirmation & Terms</b>\n"
        f"{divider()}\n\n"
        f"📦 {flag} <b>{html.escape(str(name))}</b> · {html.escape(str(server_label))}\n"
        f"💰 <b>Price:</b> {fmt_price(price)}\n"
        f"💼 <b>Balance:</b> {balance_line}\n"
        f"{divider()}\n\n"
        f"🚨 <b>Please read before buying:</b>\n\n"
        f"• These are <b>cheap, unverified accounts</b> sold as-is. "
        f"The bot isn't responsible for any logouts. <b>Buy at your own risk.</b>\n\n"
        f"🚫 <b>No Refunds</b> — all sales are final.\n\n"
        f"✉️ <b>OTP Policy</b> — on some accounts the login code simply doesn't arrive. "
        f"This is expected for this tier, not a fault, so please don't request a refund for it.\n\n"
        f"❄️ <b>Freeze / Limit</b> — accounts are fresh; we're not responsible for any limitations after use.\n\n"
        f"⚠️ Tap <b>Accept & Buy</b> only if you agree to these terms."
    )

def build_server_quality_menu() -> tuple:

    msg = (
        f"{divider()}\n✓ <b>PHISHING ACCOUNTS</b>\n{divider()}\n\n"
        f"👇 <b>Choose quality:</b>\n\n"
        f"✓ <b>Cheap Quality</b> — spam / limited accounts\n"
        f"   <i>Lower price • spam-block or limits possible</i>\n\n"
        f"✓✓ <b>Good Quality</b> — spam free / no limit\n"
        f"   <i>Cleaner accounts • higher reliability</i>\n\n"
        f"⚡ Instant number • Login OTP when available\n"
        f"♾ <i>Buy at your own risk. No refunds.</i>"
    )
    kb = InlineKeyboardMarkup([
        [btn("✓ Cheap Quality", "srv_q_cheap", style="danger")],
        [btn("✓✓ Good Quality", "srv_q_good", style="success")],
        [btn("← Back", "shop", style="primary")],
    ])
    return msg, kb

_ISO3_TO_ISO2 = {
    "AFG": "AF", "ALB": "AL", "DZA": "DZ", "ARG": "AR", "ARM": "AM", "AUS": "AU",
    "AUT": "AT", "AZE": "AZ", "BHR": "BH", "BGD": "BD", "BLR": "BY", "BEL": "BE",
    "BOL": "BO", "BIH": "BA", "BRA": "BR", "BGR": "BG", "KHM": "KH", "CMR": "CM",
    "CAN": "CA", "CHL": "CL", "CHN": "CN", "COL": "CO", "CRI": "CR", "HRV": "HR",
    "CUB": "CU", "CYP": "CY", "CZE": "CZ", "DNK": "DK", "DOM": "DO", "ECU": "EC",
    "EGY": "EG", "SLV": "SV", "EST": "EE", "ETH": "ET", "FIN": "FI", "FRA": "FR",
    "GEO": "GE", "DEU": "DE", "GHA": "GH", "GRC": "GR", "GRL": "GL", "GTM": "GT",
    "HND": "HN", "HKG": "HK", "HUN": "HU", "ISL": "IS", "IND": "IN", "IDN": "ID",
    "IRN": "IR", "IRQ": "IQ", "IRL": "IE", "ISR": "IL", "ITA": "IT", "CIV": "CI",
    "JPN": "JP", "JOR": "JO", "KAZ": "KZ", "KEN": "KE", "KWT": "KW", "KGZ": "KG",
    "LAO": "LA", "LVA": "LV", "LBN": "LB", "LBY": "LY", "LTU": "LT", "LUX": "LU",
    "MAC": "MO", "MYS": "MY", "MDV": "MV", "MLT": "MT", "MEX": "MX", "MDA": "MD",
    "MNG": "MN", "MNE": "ME", "MAR": "MA", "MOZ": "MZ", "MMR": "MM", "NPL": "NP",
    "NLD": "NL", "NZL": "NZ", "NGA": "NG", "PRK": "KP", "MKD": "MK", "NOR": "NO",
    "OMN": "OM", "PAK": "PK", "PAN": "PA", "PRY": "PY", "PER": "PE", "PHL": "PH",
    "POL": "PL", "PRT": "PT", "PRI": "PR", "QAT": "QA", "ROU": "RO", "RUS": "RU",
    "RWA": "RW", "SAU": "SA", "SEN": "SN", "SRB": "RS", "SGP": "SG", "SVK": "SK",
    "SVN": "SI", "ZAF": "ZA", "KOR": "KR", "ESP": "ES", "LKA": "LK", "SDN": "SD",
    "SWE": "SE", "CHE": "CH", "SYR": "SY", "TWN": "TW", "TJK": "TJ", "TZA": "TZ",
    "THA": "TH", "TLS": "TL", "TUN": "TN", "TUR": "TR", "TKM": "TM", "UGA": "UG",
    "UKR": "UA", "ARE": "AE", "GBR": "GB", "USA": "US", "URY": "UY", "UZB": "UZ",
    "VEN": "VE", "VNM": "VN", "YEM": "YE", "ZMB": "ZM", "ZWE": "ZW",
}

_NAME_TO_ISO2 = {
    "afghanistan": "AF", "albania": "AL", "algeria": "DZ", "argentina": "AR",
    "armenia": "AM", "australia": "AU", "austria": "AT", "azerbaijan": "AZ",
    "bahrain": "BH", "bangladesh": "BD", "belarus": "BY", "belgium": "BE",
    "bolivia": "BO", "bosnia": "BA", "brazil": "BR", "bulgaria": "BG",
    "cambodia": "KH", "cameroon": "CM", "canada": "CA", "chile": "CL",
    "china": "CN", "colombia": "CO", "costa rica": "CR", "croatia": "HR",
    "cuba": "CU", "cyprus": "CY", "czechia": "CZ", "czech": "CZ", "denmark": "DK",
    "dominican": "DO", "ecuador": "EC", "egypt": "EG", "el salvador": "SV",
    "estonia": "EE", "ethiopia": "ET", "finland": "FI", "france": "FR",
    "georgia": "GE", "germany": "DE", "ghana": "GH", "greece": "GR",
    "greenland": "GL", "guatemala": "GT", "honduras": "HN", "hong kong": "HK",
    "hungary": "HU", "iceland": "IS", "india": "IN", "indonesia": "ID",
    "iran": "IR", "iraq": "IQ", "ireland": "IE", "israel": "IL", "italy": "IT",
    "ivory coast": "CI", "japan": "JP", "jordan": "JO", "kazakhstan": "KZ",
    "kenya": "KE", "kuwait": "KW", "kyrgyzstan": "KG", "laos": "LA",
    "latvia": "LV", "lebanon": "LB", "libya": "LY", "lithuania": "LT",
    "malaysia": "MY", "maldives": "MV", "malta": "MT", "mexico": "MX",
    "moldova": "MD", "mongolia": "MN", "montenegro": "ME", "morocco": "MA",
    "mozambique": "MZ", "myanmar": "MM", "nepal": "NP", "netherlands": "NL",
    "new zealand": "NZ", "nigeria": "NG", "north korea": "KP", "norway": "NO",
    "oman": "OM", "pakistan": "PK", "panama": "PA", "paraguay": "PY",
    "peru": "PE", "philippines": "PH", "poland": "PL", "portugal": "PT",
    "qatar": "QA", "romania": "RO", "russia": "RU", "rwanda": "RW",
    "saudi arabia": "SA", "senegal": "SN", "serbia": "RS", "singapore": "SG",
    "slovakia": "SK", "slovenia": "SI", "south africa": "ZA", "south korea": "KR",
    "spain": "ES", "sri lanka": "LK", "sudan": "SD", "sweden": "SE",
    "switzerland": "CH", "syria": "SY", "taiwan": "TW", "tajikistan": "TJ",
    "tanzania": "TZ", "thailand": "TH", "tunisia": "TN", "turkey": "TR",
    "turkiye": "TR", "turkmenistan": "TM", "uganda": "UG", "ukraine": "UA",
    "uae": "AE", "united arab emirates": "AE", "uk": "GB", "united kingdom": "GB",
    "usa": "US", "united states": "US", "uruguay": "UY", "uzbekistan": "UZ",
    "venezuela": "VE", "vietnam": "VN", "yemen": "YE", "zambia": "ZM",
    "zimbabwe": "ZW", "kiribati": "KI",
}

def iso2_from_any(*parts) -> str:

    for part in parts:
        if part is None:
            continue
        s = str(part).strip()
        if not s:
            continue

        if len(s) >= 2 and all(0x1F1E6 <= ord(c) <= 0x1F1FF for c in s[:2]):
            return "".join(chr(ord(c) - 0x1F1E6 + ord("A")) for c in s[:2])
        up = re.sub(r"[^A-Za-z]", "", s).upper()
        if len(up) == 2 and up.isalpha():
            return up
        if len(up) == 3 and up in _ISO3_TO_ISO2:
            return _ISO3_TO_ISO2[up]

        low = strip_flag_emoji(s).lower()
        low = re.sub(r"\b(no\s*spam|spam|no\s*limit|limit|new|\d{4})\b", " ", low)
        low = re.sub(r"\s+", " ", low).strip(" -|_")
        if low in _NAME_TO_ISO2:
            return _NAME_TO_ISO2[low]

        tokens = low.split()
        for n in (3, 2, 1):
            if len(tokens) >= n:
                cand = " ".join(tokens[:n])
                if cand in _NAME_TO_ISO2:
                    return _NAME_TO_ISO2[cand]

        m = re.search(r"\b([A-Z]{2})\b", s.upper())
        if m and m.group(1) in SERVER_COUNTRY_NAMES:
            return m.group(1)
    return ""

def to_iso2(code: str) -> str:

    return iso2_from_any(code) or ""

def build_quality_catalog_kb(entries: list, quality: str, page: int = 1) -> tuple:

    def _ok(e):
        if not e:
            return False
        if quality == "cheap":
            return True
        try:
            return float(e.get("price") or 0) > 0
        except (TypeError, ValueError):
            return False
    entries = [e for e in (entries or []) if _ok(e)]
    page_size = 20
    total = len(entries)
    total_pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(int(page or 1), total_pages))
    chunk = entries[(page - 1) * page_size: page * page_size]
    qtok = "cheap" if quality == "cheap" else "good"
    title = "✓ CHEAP QUALITY" if quality == "cheap" else "✓✓ GOOD QUALITY"

    kb = []
    row = []
    for e in chunk:
        try:
            _p = float(e.get("price") or 0)
        except (TypeError, ValueError):
            _p = 0.0
        src = e.get("source")
        iso = str(e.get("iso") or "").upper().strip()
        if not iso:
            iso = iso2_from_any(
                e.get("iso"), e.get("flag"), e.get("country"),
                e.get("name"), e.get("label"), e.get("code"), e.get("key"),
            )
        flag = e.get("flag") or (iso_flag(iso) if iso else "🌍")
        if flag == "🌍" and iso:
            flag = iso_flag(iso)

        short = (iso or str(e.get("country") or "?")).upper().strip()
        if len(short) > 2:
            short = short[:2]
        if not short:
            short = "?"
        price = e.get("price")
        try:
            pval = float(price) if price is not None else 0.0
        except (TypeError, ValueError):
            pval = 0.0
        if pval > 0:
            label = f"{flag} {short} | {fmt_price(pval)}"
        else:

            label = f"{flag} {short} | ·"
        label = label[:64]
        if src == "tgshark":
            cb = f"vnh_c_{e['code']}"
        elif src == "hearttg_s2":
            cb = f"htg_s2_{e.get('country') or e.get('iso') or e.get('key')}"
        elif src == "qc_s2":
            code = str(e.get("code") or e.get("iso") or "").upper().strip()
            cb = f"qcs2_c_{code}"
        else:
            cb = f"htg_i_{e['key']}"
        row.append(btn(label, cb, style="success"))
        if len(row) == 2:
            kb.append(row)
            row = []
    if row:
        kb.append(row)

    nav = []
    if page > 1:
        nav.append(btn("« Prev", f"srv_q_{qtok}_{page - 1}", style="primary"))
    nav.append(btn(f"• {page}/{total_pages} •", "noop", style="primary"))
    if page < total_pages:
        nav.append(btn("Next »", f"srv_q_{qtok}_{page + 1}", style="primary"))
    if nav:
        kb.append(nav)

    kb.append([btn("Back", "server_accounts", style="primary")])

    if quality == "cheap":
        stock_note = (
            "🕸 <b>Phishing / limited</b> · lower price\n"
            "<i>Tap a country for live price (full stock list)</i>"
        )
    else:
        stock_note = "✨ <b>Spam-free / clean</b> · good quality"
    msg = (
        f"{divider()}\n{title}\n{divider()}\n\n"
        f"📦 <b>{total}</b> items available\n"
        f"{stock_note}\n"
        f"↕️ Sorted · <b>Low → High</b>\n"
        f"⚡ Instant delivery • OTP when available\n"
        f"♾ <i>Buy at your own risk. No refunds.</i>\n\n"
        f"👇 <i>Select an item:</i>"
    )
    return msg, InlineKeyboardMarkup(kb)

async def load_quality_catalog(quality: str) -> dict:

    quality = "cheap" if str(quality).lower().startswith("cheap") else "good"
    cache_key = f"quality_catalog_v3:{quality}"
    cached = _hearttg_cache_get(cache_key, ttl=180.0)
    if cached is not None and isinstance(cached, dict) and (cached.get("items") or []):
        return cached

    def _has_price(r):
        try:
            return r.get("price") is not None and float(r.get("price") or 0) > 0
        except (TypeError, ValueError):
            return False

    def _sort_price(x):
        try:
            return float(x.get("price") or 1e12)
        except (TypeError, ValueError):
            return 1e12

    async def _load_s2():
        rows = []
        if quality != "cheap":
            return rows
        try:
            s2 = await hearttg_server2_countries()
        except Exception as e:
            logger.warning("S2 list failed: %s", type(e).__name__)
            return rows
        if not s2.get("ok"):
            return rows
        for it in (s2.get("items") or []):
            iso = str(it.get("iso") or "").upper().strip()
            if not iso:
                iso = iso2_from_any(
                    it.get("iso"), it.get("flag"), it.get("country"),
                    it.get("label"), it.get("key"),
                )
            flag = it.get("flag") or (iso_flag(iso) if iso else "🌍")
            rows.append({
                "source": "hearttg_s2",
                "key": it.get("key"),
                "country": it.get("country"),
                "name": it.get("label") or it.get("country") or it.get("key"),
                "iso": iso,
                "flag": flag,
                "price": it.get("price"),
                "qty": it.get("qty"),
                "quality": "cheap",
                "server": 2,
                "raw": it.get("raw") if isinstance(it.get("raw"), dict) else {},
            })

        for r in rows:
            cty = str(r.get("country") or "").lower()
            if not cty:
                continue
            hit = _hearttg_cache_get(f"htg_s2_listprice_{cty}", ttl=1800.0)
            if hit and float(hit.get("price") or 0) > 0:
                r["price"] = float(hit["price"])
                r["pay_usd"] = hit.get("pay_usd")
                if hit.get("qty") is not None:
                    r["qty"] = hit.get("qty")
        priced = [r for r in rows if _has_price(r)]

        if len(priced) < 80:
            try:

                rows = await hearttg_server2_enrich_prices(
                    rows, max_fetch=4, wait_retry=False,
                )
            except Exception as e:
                logger.warning("S2 enrich failed: %s", type(e).__name__)
        return rows

    async def _load_main():
        rows = []
        try:
            htg = await hearttg_stock(1)
        except Exception as e:
            logger.warning("Main stock failed: %s", type(e).__name__)
            return rows
        if not htg.get("ok"):
            return rows
        for it in (htg.get("items") or []):
            q = it.get("quality") or _quality_from_text(
                it.get("key"), it.get("label"), it.get("country_name"),
            )
            if quality == "cheap" and q == "good":
                continue
            if quality == "good" and q != "good":
                continue
            iso = str(it.get("iso") or "").upper().strip()
            if not iso:
                iso = iso2_from_any(
                    it.get("iso"), it.get("flag"), it.get("country"),
                    it.get("label"), it.get("key"),
                )
            flag = it.get("flag") or (iso_flag(iso) if iso else "🌍")
            rows.append({
                "source": "hearttg",
                "key": it.get("key"),
                "name": it.get("label") or it.get("key"),
                "iso": iso,
                "flag": flag,
                "price": it.get("price"),
                "qty": it.get("qty"),
                "quality": quality,
            })
        return rows

    async def _load_tg():
        rows = []
        try:
            listing = await vnhotp_available_countries()
        except Exception as e:
            logger.warning("TGShark failed: %s", type(e).__name__)
            return rows
        if not listing.get("ok"):
            return rows
        for c in (listing.get("countries") or []):
            q = _tgshark_quality_from_entry(c)
            if quality == "good" and q != "good":
                continue
            if quality == "cheap" and q == "good":
                continue
            iso = str(c.get("iso") or "").upper().strip()
            if not iso:
                iso = iso2_from_any(
                    c.get("iso"), c.get("flag"), c.get("name"),
                    c.get("label"), c.get("code"),
                )
            flag = c.get("flag") or (iso_flag(iso) if iso else "🌍")
            rows.append({
                "source": "tgshark",
                "code": c.get("code"),
                "name": c.get("name") or c.get("label") or c.get("code"),
                "iso": iso,
                "flag": flag,
                "price": c.get("price"),
                "qty": c.get("qty"),
                "quality": quality,
            })
        return rows

    async def _load_qc_s2_good():

        rows = []
        if quality != "good":
            return rows
        try:
            listing = await qc_s2_countries()
        except Exception as e:
            logger.warning("QC S2 good catalog failed: %s", type(e).__name__)
            return rows
        if not listing.get("ok"):
            return rows
        max_inr = float(0.0 or 90.0)
        for c in (listing.get("countries") or []):
            if not isinstance(c, dict):
                continue
            try:
                stock = int(c.get("stock") or 0)
            except (TypeError, ValueError):
                stock = 0
            if stock <= 0:
                continue
            try:
                price = float(c.get("price") or 0)
            except (TypeError, ValueError):
                price = 0.0
            if price <= 0:
                continue

            if price > max_inr:
                continue
            code = str(c.get("code") or "").upper().strip()
            if not code or len(code) > 3:
                continue
            iso = code if len(code) == 2 else str(c.get("iso") or code).upper()
            flag = c.get("flag") or (iso_flag(iso) if len(iso) == 2 else "🌍")
            name = strip_flag_emoji(str(c.get("name") or "")) or server_country_name(iso) or code
            rows.append({
                "source": "qc_s2",
                "code": code,
                "name": name,
                "iso": iso if len(iso) == 2 else code,
                "flag": flag,
                "price": price,
                "qty": stock,
                "quality": "good",
                "api_price": c.get("api_price"),
            })
        rows.sort(key=lambda x: (float(x.get("price") or 0), str(x.get("name") or "")))
        return rows

    if quality == "cheap":
        s2_rows, main_rows, tg_rows = await asyncio.gather(
            _load_s2(), _load_main(), _load_tg()
        )
        qc_rows = []
    else:
        main_rows, tg_rows, qc_rows = await asyncio.gather(
            _load_main(), _load_tg(), _load_qc_s2_good()
        )
        s2_rows = []

    if quality == "cheap":

        s2_all = list(s2_rows or [])
        main_cap = [r for r in main_rows if _has_price(r)]
        tg_cap = [r for r in tg_rows if _has_price(r)]
        by_key = {}

        for r in (s2_all + main_cap + tg_cap):
            src = str(r.get("source") or "")
            kid = str(r.get("key") or r.get("code") or r.get("iso") or "").strip().lower()
            if not kid:
                kid = f"id:{id(r)}"
            uk = f"{src}:{kid}"
            prev = by_key.get(uk)
            if prev is None:
                by_key[uk] = r
            elif _has_price(r) and (not _has_price(prev) or _sort_price(r) < _sort_price(prev)):
                by_key[uk] = r
        out = list(by_key.values())

        out.sort(key=lambda x: (
            0 if _has_price(x) else 1,
            _sort_price(x) if _has_price(x) else 0,
            str(x.get("iso") or x.get("name") or ""),
        ))
        out = out[:200]
    else:

        out = [r for r in (main_rows + tg_rows + qc_rows) if _has_price(r)]

        by_iso = {}
        for r in out:
            iso = str(r.get("iso") or r.get("code") or "").upper()
            key = iso if iso else f"id:{r.get('key') or r.get('code') or id(r)}"
            prev = by_iso.get(key)
            if prev is None or _sort_price(r) < _sort_price(prev):
                by_iso[key] = r
        out = list(by_iso.values())
        out.sort(key=lambda x: (_sort_price(x), str(x.get("name") or "")))
        out = out[:80]

    result = {"ok": True, "items": out, "quality": quality}
    if out:
        _hearttg_cache_set(cache_key, result)
    return result

def _vnh_sort_countries(countries: list, sort: str = "low") -> list:
    items = list(countries or [])
    if sort == "high":
        items.sort(key=lambda x: (-float(x.get("price") or 0), x.get("name") or ""))
    elif sort == "name":
        items.sort(key=lambda x: (x.get("name") or ""))
    else:

        items.sort(key=lambda x: (float(x.get("price") or 0), x.get("name") or ""))
    return items

def _vnh_filter_countries(countries: list, max_price: float = None) -> list:
    items = list(countries or [])
    if max_price is not None and max_price > 0:
        items = [c for c in items if float(c.get("price") or 0) <= float(max_price)]
    return items

def _vnh_country_label(c: dict) -> str:

    flag = c.get("flag") or "🌍"
    name = strip_flag_emoji(c.get("name") or c.get("code") or "")
    price = c.get("price")
    qty = c.get("qty")
    parts = [flag, name]
    if price:
        parts.append(f"· {fmt_price(price)}")
    if qty is not None and int(qty) > 0:
        parts.append(f"({int(qty)})")
    return " ".join(str(p) for p in parts if p)

def build_vnh_countries_kb(countries: list, page: int = 1, sort: str = "low", max_price=None) -> tuple:

    filtered = _vnh_filter_countries(countries, max_price)
    sorted_list = _vnh_sort_countries(filtered, sort)
    page_size = 20
    total = len(sorted_list)
    total_pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(int(page or 1), total_pages))
    chunk = sorted_list[(page - 1) * page_size: page * page_size]

    kb = []
    row = []
    for c in chunk:
        label = _vnh_country_label(c)

        row.append(btn(label[:60], f"vnh_c_{c['code']}", style="success"))
        if len(row) == 2:
            kb.append(row)
            row = []
    if row:
        kb.append(row)

    max_tok = "all" if max_price is None else str(int(max_price))
    nav = []
    if page > 1:
        nav.append(btn("« Prev", f"vnh_pg_{page - 1}_{sort}_{max_tok}", style="primary"))
    nav.append(btn(f"• {page}/{total_pages} •", "noop", style="primary"))
    if page < total_pages:
        nav.append(btn("Next »", f"vnh_pg_{page + 1}_{sort}_{max_tok}", style="primary"))
    if nav:
        kb.append(nav)

    sort_label = {"low": "⬆ Cheap→High", "high": "⬇ High→Cheap", "name": "🔤 A→Z"}.get(sort, "⬆ Cheap→High")
    filter_hint = f" · max {fmt_price(max_price)}" if max_price else ""
    kb.append([
        btn(f"🔃 {sort_label}", f"vnh_sort_{sort}_{max_tok}", style="primary"),
        btn(f"🖱 Filter{filter_hint}", f"vnh_filter_{sort}_{max_tok}", style="primary"),
    ])
    kb.append([
        btn("🔄 Refresh", f"vnh_pg_1_{sort}_{max_tok}", style="success"),
        btn("« Back", "shop", style="primary"),
    ])

    sort_text = {"low": "Cheap → High", "high": "High → Cheap", "name": "A → Z"}.get(sort, "Cheap → High")
    filt_text = f"\n🎯 <b>Max price:</b> {fmt_price(max_price)}" if max_price else ""
    msg = (
        f"{divider()}\n💎 <b>SERVER ACCOUNTS</b>\n{divider()}\n\n"
        f"🌍 <b>{total}</b> countries available\n"
        f"📊 <b>Sort:</b> {sort_text}{filt_text}\n"
        f"⚡ Instant number • Login OTP • 2FA when available\n"
        f"♾ <i>Buy at your own risk. No refunds.</i>\n\n"
        f"👇 <i>Select a country (cheapest first):</i>"
    )
    return msg, InlineKeyboardMarkup(kb)

def _server_cache_get(key: str, ttl: float = None):
    row = _server_cache.get(key)
    if not row:
        return None
    ts, value = row
    limit = 90.0 if ttl is None else float(ttl)
    if (time.monotonic() - ts) > limit:
        return None
    return value

def _server_cache_set(key: str, value) -> None:
    _server_cache[key] = (time.monotonic(), value)

async def server_api_request(method: str, path: str, params=None, json_body=None) -> dict:
    return {"ok": False, "error": "Legacy Server API removed — use Cheap API"}

def _extract_api_price(item: dict) -> float:
    return 0.0

def _truthy_api(value):
    return None

def _normalize_server_item(item: dict):
    return None

def _default_server_filters() -> dict:
    return {"spam": "any", "spam_free": "any", "premium": "any"}

def _cycle_filter_value(current: str) -> str:
    return "any"

def _server_filter_signature(filters=None) -> str:
    return "any"

def _server_api_extra_from_filters(filters=None) -> dict:
    return {}

def _item_matches_filters(item: dict, filters=None) -> bool:
    return True

async def server_fetch_market_page(page: int = 1, country: str = "", order_by: str = None, **kw) -> dict:
    return {"ok": False, "error": "removed", "items": []}

async def _server_scan_pages(*a, **k) -> dict:
    return {"ok": False, "items": []}

async def server_list_countries(filters=None) -> dict:
    return {"ok": False, "error": "Legacy Server API removed. Use Shop → Phishing / Autoreg / Premium.", "countries": []}

async def server_list_country_items(*a, **k) -> dict:
    return {"ok": False, "items": []}

def _fmt_server_ts(value) -> str:
    return "—"

def _build_server_account_details(item: dict) -> str:
    return "Removed"

def _build_server_order_details(item: dict) -> list:
    return []

def server_get_cached_item(item_id: int):
    return None

def _server_buy_looks_successful(data: dict) -> bool:
    return False

def _server_buy_error_code(data: dict) -> str:
    return "removed"

async def server_fast_buy(item_id: int) -> dict:
    return {"ok": False, "error": "Legacy Server API removed"}

def _looks_like_phone(value) -> bool:
    s = str(value or "")
    digits = "".join(ch for ch in s if ch.isdigit())
    return 8 <= len(digits) <= 15

def _extract_server_purchase(payload: dict, item_id: int = 0, country: str = "") -> dict:
    return {}

def _format_server_delivery(payload: dict, item_id: int, country: str, paid: float) -> str:
    return "Removed"

def _server_order_payload(*a, **k) -> dict:
    return {}

async def server_request_telegram_code(item_id: int) -> dict:
    return {"ok": False, "error": "removed"}

def server_countries_kb(*a, **k):
    return InlineKeyboardMarkup([[btn("← Shop", "shop", style="primary")]])

def _selected_server_origin(filters=None) -> str:
    return "any"

def _server_spam_label(filters=None) -> str:
    return "Any"

def _set_server_origin(filters: dict, origin: str) -> dict:
    return filters or {}

def server_country_filter_kb(*a, **k):
    return InlineKeyboardMarkup([[btn("← Shop", "shop", style="primary")]])

def server_country_origin_kb(*a, **k):
    return InlineKeyboardMarkup([[btn("← Shop", "shop", style="primary")]])

def _filter_token(filters=None) -> str:
    return "any"

def _filters_from_token(token: str) -> dict:
    return {}

def _server_cache_get(key: str, ttl: float = None):
    return None

def _server_cache_set(key: str, value) -> None:
    pass

def _pagination_buttons(prefix: str, page: int, total_pages: int, *, current_label: str = None):

    total_pages = max(1, int(total_pages))
    page = max(1, min(int(page), total_pages))
    if total_pages <= 7:
        nums = list(range(1, total_pages + 1))
    else:

        left = max(1, min(page - 3, total_pages - 6))
        nums = list(range(left, left + 7))
    row = []
    for n in nums:
        label = f"[{n}]" if n == page else str(n)
        row.append(btn(label, f"{prefix}{n}", style="primary"))
    return row

def server_countries_kb(
    countries: list,
    page: int = 1,
    sort: str = "low",
    filters: Optional[dict] = None,
) -> InlineKeyboardMarkup:

    page_size = int(SERVER_COUNTRIES_PAGE_SIZE)
    total = len(countries)
    total_pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(int(page), total_pages))
    start = (page - 1) * page_size
    chunk = countries[start:start + page_size]
    ftok = _filter_token(filters)

    keyboard = []
    for i in range(0, len(chunk), 2):
        row = []
        for c in chunk[i:i + 2]:
            price = c.get("min_price")
            price_part = fmt_price(price) if price is not None else "—"
            label = f"{c['flag']} {c['name']} | {price_part}"
            row.append(btn(label, f"srv_c_{c['code']}", style="success"))
        keyboard.append(row)

    if total_pages > 1:
        nav = []
        if page > 1:
            nav.append(btn("« Previous", f"srv_cp_{sort}_{ftok}_{page - 1}", style="primary"))
        nav.append(btn(f"{page}/{total_pages}", "noop", style="primary"))
        if page < total_pages:
            nav.append(btn("Next »", f"srv_cp_{sort}_{ftok}_{page + 1}", style="primary"))
        keyboard.append(nav)

    keyboard.append([
        btn("← Back", "shop", style="primary"),
        btn("🔎 Search", "srv_search", style="primary"),
        btn("⚙ Filters", f"srv_filters_{page}_{sort}_{ftok}", style="primary"),
    ])
    return InlineKeyboardMarkup(keyboard)

def _selected_server_origin(filters: Optional[dict] = None) -> str:

    f = filters or _default_server_filters()
    selected = [
        key for key in SERVER_ORIGIN_FILTER_KEYS
        if (f.get(key) or "any").lower() == "yes"
    ]
    return selected[0] if len(selected) == 1 else "any"

def _server_spam_label(filters: Optional[dict] = None) -> str:

    f = filters or _default_server_filters()
    spam = (f.get("spam") or "any").lower()
    spam_free = (f.get("spam_free") or "any").lower()
    if spam == "yes" or spam_free == "no":
        return "Spam"
    if spam == "no" or spam_free == "yes":
        return "Free"
    return "Any"

def _set_server_origin(filters: dict, origin: str) -> dict:

    origin = (origin or "any").strip().lower()
    for key in SERVER_ORIGIN_FILTER_KEYS:
        filters[key] = "any"
    if origin in SERVER_ORIGIN_FILTER_KEYS:
        filters[origin] = "yes"
    return filters

def server_country_filter_kb(
    page: int = 1,
    sort: str = "low",
    filters: Optional[dict] = None,
) -> InlineKeyboardMarkup:

    filters = filters or _default_server_filters()
    ftok = _filter_token(filters)
    origin = _selected_server_origin(filters)

    return InlineKeyboardMarkup([
        [
            btn(f"Spam: {_server_spam_label(filters)}",
                f"srv_clfcyc_{page}_{sort}_spam_{ftok}", style="primary"),
            btn(_filter_label("Premium", filters.get("premium", "any")),
                f"srv_clfcyc_{page}_{sort}_premium_{ftok}", style="primary"),
        ],
        [
            btn(
                f"Origin: {origin.capitalize() if origin != 'any' else 'Any'}",
                f"srv_clorigin_{page}_{sort}_{ftok}",
                style="primary",
            )
        ],
        [
            btn("💰 Low→High", f"srv_cfilter_{page}_low_{ftok}",
                style="success" if sort == "low" else "primary"),
            btn("💰 High→Low", f"srv_cfilter_{page}_high_{ftok}",
                style="success" if sort == "high" else "primary"),
        ],
        [
            btn("🧹 Clear", f"srv_clfcyc_{page}_{sort}_clear_{ftok}", style="danger"),
            btn("✅ Apply", f"srv_cp_{sort}_{ftok}_1", style="success"),
        ],
        [btn("← Back", f"srv_cp_{sort}_{ftok}_{page}", style="primary")],
    ])

def server_country_origin_kb(
    page: int = 1,
    sort: str = "low",
    filters: Optional[dict] = None,
) -> InlineKeyboardMarkup:

    filters = filters or _default_server_filters()
    ftok = _filter_token(filters)
    selected = _selected_server_origin(filters)

    options = ["any", *SERVER_ORIGIN_FILTER_KEYS]
    keyboard = []
    for i in range(0, len(options), 2):
        row = []
        for origin in options[i:i + 2]:
            label = "Any" if origin == "any" else origin.capitalize()
            if origin == selected:
                label = f"✓ {label}"
            row.append(btn(
                label,
                f"srv_cloriginset_{page}_{sort}_{origin}_{ftok}",
                style="success" if origin == selected else "primary",
            ))
        keyboard.append(row)

    keyboard.append([
        btn("← Back", f"srv_filters_{page}_{sort}_{ftok}", style="primary"),
    ])
    return InlineKeyboardMarkup(keyboard)

def _filter_token(filters: Optional[dict] = None) -> str:

    f = filters or _default_server_filters()
    vals = []
    for key in SERVER_CLIST_FILTER_KEYS:
        v = (f.get(key) or "any").lower()
        if v not in ("any", "yes", "no"):
            v = "any"
        vals.append(v[0])
    return "".join(vals)

def _filters_from_token(token: str) -> dict:

    f = _default_server_filters()
    keys = SERVER_CLIST_FILTER_KEYS
    token = (token or "").lower().replace("_", "")
    for i, key in enumerate(keys):
        if i >= len(token):
            break
        ch = token[i]
        f[key] = {"a": "any", "y": "yes", "n": "no"}.get(ch, "any")
    return f

def _filter_label(name: str, value: str) -> str:
    v = (value or "any").lower()
    if v == "yes":
        return f"{name}: Yes"
    if v == "no":
        return f"{name}: No"
    return f"{name}: Any"

def server_items_kb(
    country: str,
    items: list,
    page: int,
    has_next: bool,
    sort: str = "low",
    filters: Optional[dict] = None,
) -> InlineKeyboardMarkup:
    filters = filters or _default_server_filters()
    ftok = _filter_token(filters)

    keyboard = []

    for i in range(0, len(items), 2):
        row = []
        for it in items[i:i + 2]:
            label = f"{iso_flag(country)} {server_country_name(country)} | {fmt_price(it['price'])}"
            row.append(btn(label, f"srv_i_{it['item_id']}", style="success"))
        keyboard.append(row)

    keyboard.append([
        btn("⬆ Low→High", f"srv_so_{country}_{page}_low_{ftok}", style="primary"),
        btn("⬇ High→Low", f"srv_so_{country}_{page}_high_{ftok}", style="primary"),
    ])

    if page > 1 or has_next:
        row = []
        if page > 1:
            row.append(btn(str(page - 1), f"srv_p_{country}_{page - 1}_{sort}_{ftok}", style="primary"))
        row.append(btn(f"[{page}]", "noop", style="primary"))
        if has_next:
            row.append(btn(str(page + 1), f"srv_p_{country}_{page + 1}_{sort}_{ftok}", style="primary"))
        keyboard.append(row)

    keyboard.append([
        btn("← Back", "server_accounts", style="primary"),
        btn("🔎 Search", "srv_search", style="primary"),
        btn("⚙ Filters", f"srv_fmenu_{country}_{page}_{sort}_{ftok}", style="primary"),
    ])
    return InlineKeyboardMarkup(keyboard)

def _parse_srv_filter_token(parts, start_idx: int = 0) -> dict:

    if len(parts) > start_idx:
        return _filters_from_token(parts[start_idx])
    return _default_server_filters()

def server_filter_menu_kb(country: str, page: int = 1, sort: str = "low", filters: Optional[dict] = None) -> InlineKeyboardMarkup:

    filters = filters or _default_server_filters()
    ftok = _filter_token(filters)

    def cycle_btn(label: str, field: str):
        val = (filters.get(field) or "any").lower()
        return btn(_filter_label(label, val), f"srv_fcyc_{country}_{page}_{sort}_{field}_{ftok}", style="primary")

    return InlineKeyboardMarkup([
        [cycle_btn("Spam", "spam"), cycle_btn("Premium", "premium")],
        [cycle_btn("Phishing", "phishing"), cycle_btn("Resale", "resale")],
        [cycle_btn("Autoreg", "autoreg"), cycle_btn("Stealer", "stealer")],
        [cycle_btn("Brute", "brute")],
        [
            btn("💰 Low→High", f"srv_so_{country}_{page}_low_{ftok}", style="success" if sort == "low" else "primary"),
            btn("💰 High→Low", f"srv_so_{country}_{page}_high_{ftok}", style="success" if sort == "high" else "primary"),
        ],
        [btn("🧹 Clear", f"srv_fcyc_{country}_{page}_{sort}_clear_{ftok}", style="danger"),
         btn("✅ Apply", f"srv_p_{country}_1_{sort}_{ftok}", style="success")],
        [btn("← Back", f"srv_p_{country}_{page}_{sort}_{ftok}", style="primary")],
    ])

def server_sort_menu_kb(country: str, page: int = 1, sort: str = "low", filters: Optional[dict] = None) -> InlineKeyboardMarkup:
    filters = filters or _default_server_filters()
    ftok = _filter_token(filters)
    current = "Low to High" if sort == "low" else "High to Low"
    return InlineKeyboardMarkup([
        [btn("💰 Low to High", f"srv_so_{country}_{page}_low_{ftok}", style="success")],
        [btn("💰 High to Low", f"srv_so_{country}_{page}_high_{ftok}", style="success")],
        [btn(f"↕ Current: {current}", "noop", style="primary")],
        [btn("← Back", f"srv_p_{country}_{page}_{sort}_{ftok}", style="primary")],
    ])

def _emoji_key(value: str) -> str:

    return str(value).replace("\ufe0e", "").replace("\ufe0f", "")

def _is_flag_emoji(emoji: str) -> bool:

    if not emoji:
        return False

    if len(emoji) >= 2 and all(0x1F1E6 <= ord(c) <= 0x1F1FF for c in emoji[:2]):
        return True

    return any(0x1F1E6 <= ord(c) <= 0x1F1FF for c in emoji)

async def load_premium_emoji_packs():

    global PREMIUM_EMOJI_READY, _PREMIUM_EMOJI_RE
    PREMIUM_EMOJI_READY = False
    PREMIUM_EMOJI_MAP.clear()
    PREMIUM_EMOJI_NORMALIZED.clear()
    _PREMIUM_EMOJI_RE = None

    client = await _get_http_client()
    loaded = 0

    async def _ingest(pack_name: str, flags_only: bool = False, non_flags_only: bool = False) -> bool:
        try:
            resp = await client.get(
                f"https://api.telegram.org/bot{BOT_TOKEN}/getStickerSet",
                params={"name": pack_name},
            )
            data = resp.json()
            if not data.get("ok"):
                logger.warning(
                    "Premium emoji pack %s unavailable: %s",
                    pack_name, data.get("description", "unknown error"),
                )
                return False
            stickers = (data.get("result") or {}).get("stickers") or []
            count = 0
            for sticker in stickers:
                if sticker.get("type") != "custom_emoji":
                    continue
                emoji = sticker.get("emoji")
                emoji_id = sticker.get("custom_emoji_id")
                if not emoji or not emoji_id:
                    continue
                is_flag = _is_flag_emoji(emoji)
                if flags_only and not is_flag:
                    continue
                if non_flags_only and is_flag:
                    continue

                if emoji not in PREMIUM_EMOJI_MAP:
                    PREMIUM_EMOJI_MAP[emoji] = str(emoji_id)
                    count += 1
                PREMIUM_EMOJI_NORMALIZED.setdefault(_emoji_key(emoji), (emoji, str(emoji_id)))
            logger.info("Premium emoji pack %s: %d new mappings", pack_name, count)
            return True
        except Exception as e:
            logger.warning("Premium emoji pack %s failed: %s", pack_name, e)
            return False

    if await _ingest(FLAG_EMOJI_PACK, flags_only=True):
        loaded += 1

    for pack_name in PREMIUM_EMOJI_PACKS:
        if await _ingest(pack_name, non_flags_only=True):
            loaded += 1

    keys = set(PREMIUM_EMOJI_MAP)
    keys.update(PREMIUM_EMOJI_NORMALIZED)

    keys = sorted(keys, key=len, reverse=True)
    if keys:
        _PREMIUM_EMOJI_RE = re.compile("|".join(re.escape(k) for k in keys))
    PREMIUM_EMOJI_READY = bool(PREMIUM_EMOJI_MAP)
    logger.info(
        "Premium emoji: %d packs loaded, %d emoji mappings available",
        loaded, len(PREMIUM_EMOJI_MAP),
    )

def _lookup_premium_emoji_id(emoji: str):

    if not emoji or not PREMIUM_EMOJI_READY:
        return None
    mapped = PREMIUM_EMOJI_SYNONYMS.get(emoji, emoji)
    for candidate in (mapped, emoji, mapped.replace("\ufe0f", ""), emoji.replace("\ufe0f", "")):
        eid = PREMIUM_EMOJI_MAP.get(candidate)
        if eid:
            return eid
        norm = PREMIUM_EMOJI_NORMALIZED.get(_emoji_key(candidate))
        if norm:
            return norm[1]
    return None

def _apply_emoji_synonyms(chunk: str) -> str:

    if not chunk or not PREMIUM_EMOJI_SYNONYMS:
        return chunk
    keys = sorted(PREMIUM_EMOJI_SYNONYMS.keys(), key=len, reverse=True)
    out = chunk
    for src in keys:
        dst = PREMIUM_EMOJI_SYNONYMS[src]
        if src != dst and src in out:
            out = out.replace(src, dst)
    return out

def _premiumize_plain_chunk(chunk: str) -> str:

    if not chunk:
        return chunk
    chunk = _apply_emoji_synonyms(chunk)
    if not PREMIUM_EMOJI_READY or not _PREMIUM_EMOJI_RE:
        return chunk

    def repl(m):
        em = m.group(0)
        eid = _lookup_premium_emoji_id(em)
        if not eid:
            return em
        return f'<tg-emoji emoji-id="{eid}">{em}</tg-emoji>'

    return _PREMIUM_EMOJI_RE.sub(repl, chunk)

def _with_quote(text: str) -> str:

    if not text:
        return text
    s = str(text)
    if "<blockquote" in s.lower():
        return s
    return f"<blockquote>{s}</blockquote>"

def _premiumize_text(text: str) -> str:

    if not isinstance(text, str) or not text:
        return text
    if not PREMIUM_EMOJI_READY or not _PREMIUM_EMOJI_RE:
        return _with_quote(_apply_emoji_synonyms(text))

    parts = re.split(r"(<[^>]+>)", text)
    out = []
    in_code = False
    for part in parts:
        if not part:
            continue
        if part.startswith("<") and part.endswith(">"):
            low = part.lower()
            if low.startswith("<code") or low.startswith("<pre"):
                in_code = True
            elif low.startswith("</code") or low.startswith("</pre"):
                in_code = False
            out.append(part)
            continue
        if in_code:
            out.append(part)
        else:
            out.append(_premiumize_plain_chunk(part))
    return _with_quote("".join(out))

def _button_premium_icon(text: str):

    if not text:
        return None
    mapped = _apply_emoji_synonyms(str(text))
    if not PREMIUM_EMOJI_READY or not _PREMIUM_EMOJI_RE:
        return None
    m = _PREMIUM_EMOJI_RE.search(mapped)
    if not m:
        return None
    return _lookup_premium_emoji_id(m.group(0))

def _strip_leading_emojis(text: str) -> str:

    if not text:
        return text
    s = _apply_emoji_synonyms(str(text))
    if PREMIUM_EMOJI_READY and _PREMIUM_EMOJI_RE:
        while True:
            s2 = s.lstrip()
            m = _PREMIUM_EMOJI_RE.match(s2)
            if not m:
                break
            s = s2[m.end():].lstrip(" \t·|-")
        return s.strip() or str(text).strip()
    return re.sub(r"^([^\w₹$€£]+)\s*", "", s, count=1).strip() or s.strip()

def _premiumize_markup(markup):

    if not isinstance(markup, dict):
        return markup
    data = dict(markup)
    rows = []
    for row in data.get("inline_keyboard", []):
        new_row = []
        for button in row:
            b = dict(button)
            b.pop("style", None)
            raw_text = b.get("text") or ""
            icon = _button_premium_icon(raw_text)
            if icon:
                b["icon_custom_emoji_id"] = icon
                stripped = _strip_leading_emojis(raw_text)
                if stripped:
                    b["text"] = stripped
            else:
                b.pop("icon_custom_emoji_id", None)
                b["text"] = _apply_emoji_synonyms(raw_text)
            new_row.append(b)
        rows.append(new_row)
    data["inline_keyboard"] = rows
    return data

_ORIGINAL_MESSAGE_REPLY_TEXT = Message.reply_text
_ORIGINAL_BOT_SEND_MESSAGE = Bot.send_message
_ORIGINAL_MESSAGE_REPLY_PHOTO = Message.reply_photo
_ORIGINAL_BOT_SEND_PHOTO = Bot.send_photo
_ORIGINAL_MESSAGE_EDIT_TEXT = getattr(Message, "edit_text", None)

async def _premium_message_reply_text(self, text, *args, **kwargs):

    if kwargs.get("parse_mode") is None and "parse_mode" not in kwargs:
        kwargs["parse_mode"] = ParseMode.HTML
    return await _ORIGINAL_MESSAGE_REPLY_TEXT(self, _premiumize_text(text), *args, **kwargs)

async def _premium_bot_send_message(self, *args, **kwargs):
    if "text" in kwargs:
        kwargs["text"] = _premiumize_text(kwargs["text"])
    elif len(args) >= 2:
        args = list(args)
        args[1] = _premiumize_text(args[1])
        args = tuple(args)
    if "reply_markup" in kwargs and isinstance(kwargs["reply_markup"], dict):
        kwargs["reply_markup"] = _premiumize_markup(kwargs["reply_markup"])

    if kwargs.get("parse_mode") is None and "parse_mode" not in kwargs:
        kwargs["parse_mode"] = ParseMode.HTML
    return await _ORIGINAL_BOT_SEND_MESSAGE(self, *args, **kwargs)

async def _premium_message_reply_photo(self, *args, **kwargs):
    if "caption" in kwargs and kwargs["caption"]:
        kwargs["caption"] = _premiumize_text(kwargs["caption"])
    if "reply_markup" in kwargs and isinstance(kwargs["reply_markup"], dict):
        kwargs["reply_markup"] = _premiumize_markup(kwargs["reply_markup"])
    return await _ORIGINAL_MESSAGE_REPLY_PHOTO(self, *args, **kwargs)

async def _premium_bot_send_photo(self, *args, **kwargs):
    if "caption" in kwargs and kwargs["caption"]:
        kwargs["caption"] = _premiumize_text(kwargs["caption"])
    if "reply_markup" in kwargs and isinstance(kwargs["reply_markup"], dict):
        kwargs["reply_markup"] = _premiumize_markup(kwargs["reply_markup"])
    return await _ORIGINAL_BOT_SEND_PHOTO(self, *args, **kwargs)

Message.reply_text = _premium_message_reply_text
Bot.send_message = _premium_bot_send_message
Message.reply_photo = _premium_message_reply_photo
Bot.send_photo = _premium_bot_send_photo

def _markup_to_api_dict(reply_markup):

    if reply_markup is None:
        return None
    if isinstance(reply_markup, dict):
        return _premiumize_markup(reply_markup)

    try:
        raw = reply_markup.to_dict()
    except Exception:
        return reply_markup
    return _premiumize_markup(raw) if isinstance(raw, dict) else raw

async def send_log(chat_id, text: str, reply_markup=None):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        payload = {"chat_id": chat_id, "text": _premiumize_text(text), "parse_mode": "HTML"}
        api_markup = _markup_to_api_dict(reply_markup)
        if api_markup:
            payload["reply_markup"] = api_markup
        client = await _get_http_client()
        await client.post(url, json=payload)
    except Exception as e:
        logger.error(f"Failed to send log: {e}")

async def log_event(event: str, text: str):
    if not LOGS_CHAT_ID or not LOG_EVENTS.get(event, False):
        return
    await send_log(LOGS_CHAT_ID, text)

async def notify_admins(text: str):
    if not NOTIFY_ADMINS:
        return
    ids = set()
    for a in list(ADMIN_IDS or []):
        try:
            ids.add(int(a))
        except Exception:
            pass
    try:
        for a in list_all_admin_ids():
            try:
                ids.add(int(a))
            except Exception:
                pass
    except Exception:
        pass
    for a in list(globals().get("DEPOSIT_NOTIFY_EXTRA") or []):
        try:
            ids.add(int(a))
        except Exception:
            pass
    for admin_id in ids:
        await send_log(admin_id, text)

TELEGRAM_SERVICE_IDS = {777000, 42777}
_active_clients = {}
_processed_events = {}

_latest_otps = {}

def extract_otp(text: str) -> Optional[str]:
    if not text:
        return None
    patterns = [
        r"Login code[:\s]+(\d{4,6})",
        r"(\d{4,6})\s+is your login code",
        r"Your code[:\s]+(\d{4,6})",
        r"code[:\s]+(\d{4,6})",
        r"verification code[:\s]+(\d{4,6})",
        r"Do not give this code[^\d]*(\d{5,6})",
        r"^(\d{5,6})\b",
        r"\b(\d{5,6})\b",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return m.group(1)
    return None

def is_login_notification(text: str) -> bool:
    if not text:
        return False
    t = text.lower()
    keywords = [
        "new login", "logged in", "login notification",
        "detected a login", "signed in from", "authorized from",
        "new device", "device:", "location:",
    ]
    return any(kw in t for kw in keywords)

async def send_telegram_message(chat_id: int, text: str, reply_markup=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": _premiumize_text(text), "parse_mode": "HTML"}
    api_markup = _markup_to_api_dict(reply_markup)
    if api_markup:
        payload["reply_markup"] = api_markup
    try:
        client = await _get_http_client()
        await client.post(url, json=payload)
    except Exception as e:
        logger.error(f"Telegram send error: {e}")

async def safe_answer_callback(query, text: str = None, show_alert: bool = False):

    try:
        if text is None:
            await query.answer()
        else:
            await query.answer(text=str(text)[:200], show_alert=bool(show_alert))
    except BadRequest:

        pass
    except Exception as e:
        logger.debug("safe_answer_callback: %s", type(e).__name__)

async def safe_edit_or_reply(query, text: str, reply_markup=None, parse_mode=ParseMode.HTML):

    body = _premiumize_text(text)
    msg = getattr(query, "message", None)
    chat = getattr(msg, "chat", None) if msg else None

    prefer_reply = False
    try:
        ctype = str(getattr(chat, "type", "") or "").lower()
        prefer_reply = ctype in ("group", "supergroup", "channel")
    except Exception:
        prefer_reply = False

    async def _reply():
        try:
            if msg is not None:
                await msg.reply_text(body, reply_markup=reply_markup, parse_mode=parse_mode)
                return True
        except Exception as reply_err:
            logger.debug("reply_text failed: %s", reply_err)

        try:
            chat_id = None
            if msg is not None and getattr(msg, "chat", None) is not None:
                chat_id = msg.chat.id
            if chat_id is None and getattr(query, "from_user", None):
                chat_id = query.from_user.id
            if chat_id is None:
                return False
            bot = query.get_bot() if hasattr(query, "get_bot") else None
            if bot is None:
                return False
            await bot.send_message(chat_id, body, reply_markup=reply_markup, parse_mode=parse_mode)
            return True
        except Exception as send_err:
            logger.error("send_message fallback failed: %s", send_err)
            return False

    if prefer_reply:
        if await _reply():
            return

    try:
        await query.edit_message_text(body, reply_markup=reply_markup, parse_mode=parse_mode)
        return
    except BadRequest as e:
        err = str(e).lower()
        if "not modified" in err:
            return

        if any(x in err for x in ("no text", "caption", "message is not modified", "there is no text")):
            try:
                await query.edit_message_caption(caption=body, reply_markup=reply_markup, parse_mode=parse_mode)
                return
            except Exception:
                pass
        if await _reply():
            return
        logger.error("Edit error: %s", e)
    except Exception as e:
        logger.error("Edit message error: %s", e)
        await _reply()

async def handle_otp_message(client, phone: str, target_chat: int, account_data: dict, text: str) -> bool:
    now = time.time()
    event_key = (phone, text[:50].strip())
    if event_key in _processed_events and (now - _processed_events[event_key]) < 8.0:
        return False
    _processed_events[event_key] = now

    if is_login_notification(text):
        logger.info(f"🎉 New device login detected for {phone}!")
        try:
            me = await client.get_me()
            tg_id = me.id
            tg_username = f"@{me.username}" if me.username else "Not Set"
        except Exception:
            tg_id = "N/A"
            tg_username = "Not Set"

        device_match = re.search(r"Device:\s*([^\n\r]+)", text, re.IGNORECASE)
        device_name = device_match.group(1).strip() if device_match else "New Device"

        congrat_msg = (
            f"🎉 <b>Congratulations! Account Logged In!</b>\n\n"
            f"✅ Your Telegram account has been successfully logged in!\n\n"
            f"📱 <b>Phone:</b> <code>{phone}</code>\n"
            f"💻 <b>Device:</b> <code>{device_name}</code>\n"
            f"👤 <b>Username:</b> {tg_username}\n"
            f"🆔 <b>Account ID:</b> <code>{tg_id}</code>\n\n"
            f"🛡️ <i>Your session is now active. Thank you for shopping with {store_name()}!</i>"
        )
        await send_telegram_message(target_chat, congrat_msg)
        await log_event("otp",
            f"✅ <b>Account Logged In</b>\n\n"
            f"📱 <b>Phone:</b> <code>{phone}</code>\n"
            f"👤 <b>User:</b> <code>{target_chat}</code>\n"
            f"💻 <b>Device:</b> <code>{device_name}</code>")

        conn = get_db()
        conn.execute("UPDATE tg_accounts SET is_logged_in = 1, is_monitoring = 0 WHERE phone = ?", (phone,))
        conn.commit()
        conn.close()

        await stop_otp_session(phone)
        return True

    otp = extract_otp(text)
    if otp:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT otp_count, two_fa_password FROM tg_accounts WHERE phone = ?", (phone,))
        row = cursor.fetchone()
        current_count = row["otp_count"] if row else 0
        two_fa = row["two_fa_password"] if row else ""

        if current_count >= 2:
            logger.info(f"🚫 OTP limit reached (2) for {phone}")
            conn.close()
            return False

        new_count = current_count + 1
        conn.execute("UPDATE tg_accounts SET otp_count = ? WHERE phone = ?", (new_count, phone))
        conn.commit()
        conn.close()

        logger.info(f"🔑 OTP #{new_count} for {phone}: {otp}")

        _latest_otps[(target_chat, phone)] = {
            "otp": otp,
            "attempt": new_count,
            "two_fa": two_fa,
            "updated_at": time.time(),
        }

        twofa_line = f"🔐 <b>2FA:</b> <code>{two_fa}</code>\n" if two_fa else ""

        if new_count == 1:
            otp_msg = (
                f"🔑 <b>Login OTP Received</b>\n\n"
                f"📱 <b>Phone:</b> <code>{phone}</code>\n"
                f"🔐 <b>OTP Code:</b> <code>{otp}</code>\n"
                f"{twofa_line}\n"
                f"<i>Enter this code in Telegram to complete login.</i>"
            )
        else:
            otp_msg = (
                f"🔑 <b>Login OTP Received (Attempt {new_count}/2)</b>\n\n"
                f"📱 <b>Phone:</b> <code>{phone}</code>\n"
                f"🔐 <b>OTP Code:</b> <code>{otp}</code>\n"
                f"{twofa_line}\n"
                f"⚠️ <i>This is your FINAL OTP. Maximum 2 attempts allowed.</i>"
            )

        otp_keyboard = {
            "inline_keyboard": [[
                {"text": "Refresh OTP ♻️", "callback_data": f"otp_refresh_{phone}"},
                {"text": "Done ✅", "callback_data": "otp_done"},
            ]]
        }
        await send_telegram_message(target_chat, otp_msg, reply_markup=otp_keyboard)
        await log_event("otp",
            f"🔑 <b>OTP Forwarded</b>\n\n"
            f"📱 <b>Phone:</b> <code>{phone}</code>\n"
            f"👤 <b>User:</b> <code>{target_chat}</code>\n"
            f"🔐 <b>OTP:</b> <code>{otp}</code>\n"
            f"📊 <b>Attempt:</b> {new_count}/2")
        return True

    return False

def build_otp_handler(phone: str, target_chat: int, account_data: dict):
    async def on_message(client: Client, message):

        try:
            chat = getattr(message, "chat", None)
            chat_id = getattr(chat, "id", None) if chat is not None else None
            sender = getattr(message, "from_user", None)
            sender_id = (getattr(sender, "id", 0) or 0) if sender is not None else 0
            text = (getattr(message, "text", None) or getattr(message, "caption", None) or "") or ""
            text_l = text.lower()

            chat_type = str(getattr(chat, "type", "") or "").lower()
            is_private = (
                chat_type in ("private", "bot", "")
                or (isinstance(chat_id, int) and chat_id > 0)
            )
            is_service = (
                chat_id in TELEGRAM_SERVICE_IDS
                or sender_id in TELEGRAM_SERVICE_IDS
                or "login code" in text_l
                or "your code" in text_l
                or is_login_notification(text)
            )
            if not is_service:
                return
            if not is_private and chat_id not in TELEGRAM_SERVICE_IDS:
                return

            logger.info(f"📩 Service message for {phone}: {text[:60]}...")
            await handle_otp_message(client, phone, target_chat, account_data, text)
        except ValueError as e:
            if "peer" in str(e).lower():
                logger.debug("OTP handler ignored peer error for %s: %s", phone, e)
                return
            logger.warning("OTP handler ValueError for %s: %s", phone, e)
        except Exception as e:
            logger.warning("OTP handler error for %s: %s", phone, type(e).__name__)

    return on_message

def _is_dead_session_error(e: Exception) -> bool:
    s = str(e).upper()

    if "PEER ID INVALID" in s or "PEER ID" in s or "RESOLVE_PEER" in s:
        return False
    markers = (
        "AUTH_KEY_UNREGISTERED", "AUTH_KEY_INVALID", "AUTH_KEY_DUPLICATED",
        "SESSION_REVOKED", "SESSION_EXPIRED", "SESSION_AUTH_KEY_INVALID",
        "USER_DEACTIVATED", "API_ID_INVALID",

        "EOF WHEN READING A LINE", "EOF ERROR",
        "PHONE NUMBER IS REQUIRED", "ENTER PHONE NUMBER", "ENTER THE PHONE",
        "SESSION STRING IS EMPTY", "INVALID SESSION STRING",
    )
    if any(m in s for m in markers):
        return True

    if isinstance(e, EOFError):
        return True

    return False

async def update_account_telegram_bio(account: dict, bio: str) -> tuple[bool, str]:

    phone = account.get("phone", "")
    bio = (bio or "").strip()[:70]
    session_string = account.get("session_string") or ""

    if not session_string or session_is_fake(session_string):
        return False, "This account has no real Telegram session (manual/quick-added)."

    active = _active_clients.get(phone)
    if active is not None:
        try:
            await active.update_profile(bio=bio)
            return True, "Telegram bio updated."
        except Exception as e:
            return False, str(e)

    client = None
    try:
        client = Client(
            name=f"bio_{phone.replace('+', '')}_{secrets.token_hex(4)}",
            api_id=account.get("api_id") or DEFAULT_API_ID,
            api_hash=account.get("api_hash") or DEFAULT_API_HASH,
            session_string=session_string,
            in_memory=True,
            no_updates=True,
        )
        await client.start()
        await client.update_profile(bio=bio)
        return True, "Telegram bio updated."
    except Exception as e:
        logger.warning(f"Could not update Telegram bio for {phone}: {e}")
        return False, str(e)
    finally:
        if client is not None:
            try:
                await client.stop()
            except Exception:
                pass

async def start_otp_session(account: dict) -> bool:
    phone = account["phone"]
    if phone in _active_clients:
        return True

    session_string = (account.get("session_string") or "").strip()

    if not session_string or session_is_fake(session_string):
        try:
            conn = get_db()
            conn.execute(
                "UPDATE tg_accounts SET is_monitoring = 2 WHERE phone = ? AND is_sold = 1",
                (phone,),
            )
            conn.commit()
            conn.close()
        except Exception:
            pass
        logger.warning(
            "⏭ Skipping OTP session for %s — fake/empty session (quick-add). "
            "Re-add via LOGIN for real OTP forward.",
            phone,
        )
        return False

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tg_accounts SET is_monitoring = 1 WHERE phone = ? AND is_monitoring = 0 AND is_sold = 1",
        (phone,),
    )
    claimed = cursor.rowcount > 0
    conn.commit()
    conn.close()
    if not claimed:
        return True

    logger.info(f"🔌 Starting OTP session for {phone}...")
    client = None
    try:
        client = Client(
            name=f"otp_{phone.replace('+', '')}",
            api_id=account.get("api_id") or DEFAULT_API_ID,
            api_hash=account.get("api_hash") or DEFAULT_API_HASH,
            session_string=session_string,
            in_memory=True,
            no_updates=False,
        )

        acc_data = {"two_fa_password": account.get("two_fa_password", "")}

        try:
            otp_filter = pyro_filters.incoming & pyro_filters.private
        except Exception:
            otp_filter = pyro_filters.incoming

        client.add_handler(
            PyroMessageHandler(
                build_otp_handler(phone, account["otp_forward_to"], acc_data),
                otp_filter,
            )
        )

        async def _otp_client_error(client_obj, error):
            err_s = str(error)
            if "Peer id invalid" in err_s or "peer" in err_s.lower():
                logger.debug("OTP client ignored peer error for %s: %s", phone, error)
                return
            logger.warning("OTP client error for %s: %s", phone, type(error).__name__)

        try:
            client.add_handler(

                __import__("pyrogram.handlers", fromlist=["ErrorHandler"]).ErrorHandler(_otp_client_error)
            )
        except Exception:
            pass

        await client.start()
        _active_clients[phone] = client

        me = await client.get_me()
        logger.info(f"✅ OTP session active for {phone} ({me.first_name})")

        await log_event("otp",
            f"🔌 <b>OTP Session Started</b>\n\n"
            f"📱 <b>Phone:</b> <code>{phone}</code>\n"
            f"👤 <b>User:</b> <code>{account.get('otp_forward_to')}</code>\n"
            f"📊 <b>Status:</b> Monitoring active")
        return True

    except Exception as e:

        if "Peer id invalid" in str(e) or "peer id" in str(e).lower():
            logger.warning(
                "OTP start hit peer-resolve noise for %s (session kept retryable): %s",
                phone, e,
            )
            if client is not None and phone not in _active_clients:
                try:
                    await client.stop()
                except Exception:
                    pass
            try:
                conn = get_db()
                conn.execute("UPDATE tg_accounts SET is_monitoring = 0 WHERE phone = ?", (phone,))
                conn.commit()
                conn.close()
            except Exception:
                pass
            return False

        logger.error(f"❌ Failed to start OTP session for {phone}: {e}")

        if client is not None and phone not in _active_clients:
            try:
                await client.stop()
            except Exception:
                pass
        conn = get_db()
        if _is_dead_session_error(e):
            conn.execute("UPDATE tg_accounts SET is_monitoring = 2 WHERE phone = ?", (phone,))
            conn.commit()
            conn.close()
            await notify_admins(
                f"⚠️ <b>OTP FORWARDER FAILED — ACTION NEEDED</b>\n\n"
                f"📱 <b>Phone:</b> <code>{phone}</code>\n"
                f"❗ <b>Reason:</b> <code>{html.escape(str(e)[:120])}</code>\n\n"
                f"🛠 <i>The session is dead or fake. Re-add this account via "
                f"📦 Stock → 🔑 Add via LOGIN (quick-added stock has no real "
                f"session, so OTP can't be forwarded for it).</i>"
            )
        else:
            conn.execute("UPDATE tg_accounts SET is_monitoring = 0 WHERE phone = ?", (phone,))
            conn.commit()
            conn.close()
        await log_event("otp",
            f"❌ <b>OTP Session Failed</b>\n\n"
            f"📱 <b>Phone:</b> <code>{phone}</code>\n"
            f"⚠️ <b>Error:</b> <code>{html.escape(str(e)[:100])}</code>")
        return False

async def stop_otp_session(phone: str):
    if phone in _active_clients:
        try:
            await _active_clients[phone].stop()
        except Exception:
            pass
        del _active_clients[phone]
        logger.info(f"🔌 OTP session stopped for {phone}")
        try:
            conn = get_db()
            conn.execute("UPDATE tg_accounts SET is_monitoring = 0 WHERE phone = ? AND is_logged_in = 0", (phone,))
            conn.commit()
            conn.close()
        except Exception:
            pass
        await log_event("otp",
            f"🔌 <b>OTP Session Stopped</b>\n\n📱 <b>Phone:</b> <code>{phone}</code>")

async def otp_sync_loop():

    try:
        conn = get_db()
        conn.execute(
            """
            UPDATE tg_accounts
            SET is_monitoring = 2
            WHERE is_sold = 1
              AND otp_forward_to IS NOT NULL
              AND is_monitoring = 0
              AND is_logged_in = 0
              AND (
                    session_string IS NULL
                 OR session_string = ''
                 OR session_string LIKE 'SESSION_%'
              )
            """
        )
        conn.commit()
        conn.close()
    except Exception as e:
        logger.debug("OTP fake-session pre-mark skipped: %s", e)

    while True:
        try:
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM tg_accounts
                WHERE is_sold = 1 AND otp_forward_to IS NOT NULL
                AND is_monitoring = 0 AND is_logged_in = 0
                AND session_string IS NOT NULL
                AND session_string != ''
                AND session_string NOT LIKE 'SESSION_%'
            """)
            accounts = cursor.fetchall()
            conn.close()

            for i in range(0, len(accounts), 8):
                batch = [start_otp_session(dict(acc)) for acc in accounts[i:i + 8]]
                if batch:
                    await asyncio.gather(*batch, return_exceptions=True)
        except Exception as e:
            logger.error(f"OTP sync error: {e}")
        await asyncio.sleep(10)

def run_otp_sync():
    asyncio.run(otp_sync_loop())

_pending_logins = {}

async def login_send_code(phone: str) -> dict:
    phone = phone.strip()
    if not phone.startswith("+"):
        phone = "+" + phone
    try:
        client = Client(
            name=f"login_{phone.replace('+', '')}",
            api_id=DEFAULT_API_ID,
            api_hash=DEFAULT_API_HASH,
            in_memory=True,
            no_updates=True,
        )
        await client.connect()
        sent = await client.send_code(phone)
        _pending_logins[phone] = {
            "client": client,
            "phone_code_hash": sent.phone_code_hash,
            "api_id": DEFAULT_API_ID,
            "api_hash": DEFAULT_API_HASH,
        }
        return {"ok": True, "phone": phone, "message": f"OTP sent to {phone}"}
    except PhoneNumberInvalid:
        return {"ok": False, "message": "Invalid phone number. Use format: +919000000000"}
    except PhoneNumberBanned:
        return {"ok": False, "message": "This phone number is banned on Telegram."}
    except FloodWait as e:
        return {"ok": False, "message": f"Too many attempts. Wait {e.value} seconds."}
    except Exception as e:
        return {"ok": False, "message": f"Error: {str(e)}"}

async def login_verify_otp(phone: str, otp: str, two_fa_password: str = "", bio: str = "") -> dict:
    phone = phone.strip()
    if not phone.startswith("+"):
        phone = "+" + phone

    pending = _pending_logins.get(phone)
    if not pending:
        return {"ok": False, "message": "No pending login. Please start again from ➕ Add Account."}

    client = pending["client"]
    phone_code_hash = pending["phone_code_hash"]

    try:
        await client.sign_in(phone, phone_code_hash, otp.strip())
    except SessionPasswordNeeded:
        if not two_fa_password:
            return {"ok": False, "needs_2fa": True, "message": "2FA password required."}
        try:
            await client.check_password(two_fa_password)
        except Exception as e:
            return {"ok": False, "message": f"Wrong 2FA password: {e}"}
    except PhoneCodeInvalid:
        return {"ok": False, "message": "Wrong OTP code."}
    except PhoneCodeExpired:
        await _cancel_pending(phone)
        return {"ok": False, "message": "OTP expired. Start again from ➕ Add Account."}
    except Exception as e:
        return {"ok": False, "message": f"Login error: {str(e)}"}

    bio = (bio or "").strip()
    if bio:
        try:
            await client.update_profile(bio=bio[:70])
        except Exception as e:
            logger.warning(f"Could not update Telegram bio for {phone}: {e}")

    try:
        session_string = await client.export_session_string()
        me = await client.get_me()
    except Exception as e:
        return {"ok": False, "message": f"Session export failed: {e}"}

    await _cancel_pending(phone)

    return {
        "ok": True,
        "phone": phone,
        "session_string": session_string,
        "tg_name": me.first_name or "",
        "tg_username": f"@{me.username}" if me.username else "",
        "tg_id": me.id,
    }

async def _cancel_pending(phone: str):
    pending = _pending_logins.pop(phone, None)
    if pending:
        try:
            await pending["client"].disconnect()
        except Exception:
            pass

def parse_age_string(age_str: str) -> int:
    age_str = age_str.strip().lower()
    try:
        if age_str.endswith('m'):
            return int(age_str[:-1])
        if age_str.endswith('y'):
            return int(age_str[:-1]) * 12
        if age_str.endswith('w'):
            return int(age_str[:-1]) // 4
        if age_str.endswith('d'):
            return int(age_str[:-1]) // 30
        return int(age_str)
    except Exception:
        return 0

def get_age_label(age_months: int) -> str:
    if age_months == 0:
        return "🌱 Fresh (0-1 Month)"
    elif age_months < 1:
        return f"⏳ {age_months} Days (Aged)"
    elif age_months <= 3:
        return f"⏳ {age_months} Months (Aged)"
    elif age_months <= 6:
        return "🏆 6+ Months (Aged)"
    elif age_months < 12:
        return f"⏳ {age_months} Months (Aged)"
    else:
        years = age_months // 12
        months = age_months % 12
        if months == 0:
            return f"👑 {years}+ Year (Aged)"
        return f"👑 {years}Y {months}M (Aged)"

def fmt_price(price) -> str:
    try:
        p = float(price)
    except (TypeError, ValueError):
        p = default_price()
    return f"{CURRENCY_SYMBOL}{int(p)}" if float(p).is_integer() else f"{CURRENCY_SYMBOL}{p:.2f}"

def parse_price_input(raw) -> Optional[float]:
    if raw is None:
        return None
    s = str(raw).strip().lower()
    if not s:
        return None
    for junk in ("₹", "rs.", "rs", "inr", ",", " "):
        s = s.replace(junk, "")
    s = s.rstrip(".")
    if not s:
        return None
    try:
        multiplier = 1.0
        if s[-1] in ("k", "m") and len(s) > 1:
            multiplier = 1000.0 if s[-1] == "k" else 1000000.0
            s = s[:-1]
        price = float(s) * multiplier
    except ValueError:
        return None
    if price <= 0:
        return None
    return round(price, 2)

_RUNTIME_ADMIN_IDS = set()

def register_owner_username(user) -> None:

    try:
        uname = (getattr(user, "username", None) or "").strip().lstrip("@").lower()
        if not uname:
            return
        allowed = {str(x).strip().lstrip("@").lower() for x in (ADMIN_USERNAMES or []) if x}
        if uname not in allowed:
            return
        uid = int(getattr(user, "id", 0) or 0)
        if not uid:
            return
        _RUNTIME_ADMIN_IDS.add(uid)

        try:
            raw = get_setting("extra_admins", "") or ""
            ids = {int(x.strip()) for x in raw.split(",") if x.strip().isdigit()}
            if uid not in ids:
                ids.add(uid)
                set_setting("extra_admins", ",".join(str(i) for i in sorted(ids)))
        except Exception:
            pass
    except Exception:
        pass

def is_admin(user_id: int) -> bool:
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        return False
    if uid in ADMIN_IDS or uid in _RUNTIME_ADMIN_IDS:
        return True
    try:
        raw = get_setting("extra_admins", "") or ""
        extra = {int(x.strip()) for x in raw.split(",") if x.strip().isdigit()}
        return uid in extra
    except Exception:
        return False

def list_all_admin_ids() -> list:
    ids = list(ADMIN_IDS)
    ids.extend(list(_RUNTIME_ADMIN_IDS))
    try:
        raw = get_setting("extra_admins", "") or ""
        for x in raw.split(","):
            x = x.strip()
            if x.isdigit():
                uid = int(x)
                if uid not in ids:
                    ids.append(uid)
    except Exception:
        pass
    return ids

def add_extra_admin(uid: int) -> bool:
    uid = int(uid)
    if uid in ADMIN_IDS:
        return True
    raw = get_setting("extra_admins", "") or ""
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if str(uid) in parts:
        return True
    parts.append(str(uid))
    set_setting("extra_admins", ",".join(parts))
    return True

def get_or_create_user(user_id, username="", first_name="", ref_by=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        cursor.execute(
            "INSERT INTO users (user_id, username, first_name, balance, referred_by) VALUES (?, ?, ?, 0.0, ?)",
            (user_id, username or "", first_name or "User", ref_by)
        )
        conn.commit()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = cursor.fetchone()
    conn.close()

    return dict(user) if user is not None else {
        "user_id": user_id,
        "username": username or "",
        "first_name": first_name or "User",
        "balance": 0.0,
        "referred_by": ref_by,
        "total_spent": 0.0,
        "total_orders": 0,
        "is_banned": 0,
        "joined_at": None,
    }

def update_user_balance(user_id: int, amount: float) -> float:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0.0)", (user_id,))
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    new_bal = cursor.fetchone()[0]
    conn.close()
    return new_bal

def get_referral_stats(user_id: int) -> dict:

    conn = get_db()
    try:
        ref_count = int(
            conn.execute(
                "SELECT COUNT(*) FROM users WHERE referred_by = ?",
                (user_id,),
            ).fetchone()[0]
            or 0
        )
        row = conn.execute(
            "SELECT balance, COALESCE(referral_earned, 0) AS referral_earned FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        balance = float(row["balance"] if row else 0) if row else 0.0
        total_earned = float(row["referral_earned"] if row else 0) if row else 0.0
    finally:
        conn.close()
    return {
        "ref_count": ref_count,
        "total_earned": round(total_earned, 2),
        "balance": balance,
        "percent": float(REFERRAL_PERCENT),
        "link": f"https://t.me/{BOT_USERNAME}?start=ref_{user_id}",
    }

def credit_referral_on_purchase(buyer_id: int, amount: float) -> float:

    try:
        amount = float(amount or 0)
    except (TypeError, ValueError):
        return 0.0
    if amount <= 0 or float(REFERRAL_PERCENT) <= 0:
        return 0.0
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT referred_by FROM users WHERE user_id = ?",
            (int(buyer_id),),
        ).fetchone()
        if not row or not row["referred_by"]:
            return 0.0
        ref_by = int(row["referred_by"])
        if ref_by == int(buyer_id):
            return 0.0
        commission = round(amount * (float(REFERRAL_PERCENT) / 100.0), 2)
        if commission <= 0:
            return 0.0
        conn.execute(
            "UPDATE users SET balance = balance + ?, referral_earned = COALESCE(referral_earned, 0) + ? WHERE user_id = ?",
            (commission, commission, ref_by),
        )
        conn.commit()
        return commission
    except Exception as e:
        logger.error(f"credit_referral_on_purchase({buyer_id}): {e}")
        return 0.0
    finally:
        try:
            conn.close()
        except Exception:
            pass

def user_terms_accepted(user_id: int) -> bool:
    if is_admin(user_id):
        return True
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT COALESCE(terms_accepted, 0) FROM users WHERE user_id = ?",
            (int(user_id),),
        ).fetchone()
        return bool(row and int(row[0] or 0) == 1)
    except Exception:
        return False
    finally:
        conn.close()

def set_terms_accepted(user_id: int) -> None:
    conn = get_db()
    try:
        conn.execute(
            "UPDATE users SET terms_accepted = 1 WHERE user_id = ?",
            (int(user_id),),
        )
        conn.commit()
    finally:
        conn.close()

def terms_agree_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("✅ I Agree & Continue", "terms_agree", style="success")],
        [btn("📜 Read again", "terms_show", style="primary")],
    ])

async def send_terms_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = TERMS_TEXT
    kb = terms_agree_kb()
    if update.callback_query:
        await safe_edit_or_reply(update.callback_query, text, kb)
    elif update.message:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)

def confirm_referral_after_channel_join(user_id: int) -> dict:

    conn = get_db()
    try:
        row = conn.execute(
            "SELECT referred_by, COALESCE(referral_confirmed, 0) AS referral_confirmed "
            "FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            return {"confirmed": False, "referrer_id": None}
        ref_by = row["referred_by"]
        already = int(row["referral_confirmed"] or 0)
        if not ref_by or already == 1:
            return {"confirmed": False, "referrer_id": int(ref_by) if ref_by else None}

        if int(ref_by) == int(user_id):
            return {"confirmed": False, "referrer_id": None}
        cur = conn.execute(
            "UPDATE users SET referral_confirmed = 1 "
            "WHERE user_id = ? AND COALESCE(referral_confirmed, 0) = 0 AND referred_by IS NOT NULL",
            (user_id,),
        )
        conn.commit()
        if cur.rowcount != 1:
            return {"confirmed": False, "referrer_id": int(ref_by)}
        return {"confirmed": True, "referrer_id": int(ref_by)}
    except Exception as e:
        logger.error(f"confirm_referral_after_channel_join({user_id}) failed: {e}")
        return {"confirmed": False, "referrer_id": None}
    finally:
        conn.close()

async def maybe_confirm_referral_and_notify(bot, user_id: int, first_name: str = "") -> None:

    result = confirm_referral_after_channel_join(user_id)
    if not result.get("confirmed"):
        return
    ref_by = result.get("referrer_id")
    if not ref_by:
        return
    try:
        st = get_referral_stats(int(ref_by))
        await bot.send_message(
            int(ref_by),
            (
                f"🎁 <b>New referral confirmed!</b>\n\n"
                f"👤 <b>{html.escape(first_name or 'User')}</b> joined the channel via your link.\n"
                f"💰 <b>+{fmt_price(REFERRAL_REWARD_INR)}</b> unclaimed\n"
                f"👥 <b>Confirmed referrals:</b> {st['ref_count']}\n"
                f"📊 Progress: {st['progress']}/{st['min_claim']}"
            ),
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass

def refund_order_to_user(
    local_order_id: str = "",
    user_id: int = None,
    provider_order_id: str = "",
    amount: float = None,
    reason: str = "",
) -> dict:

    local_order_id = str(local_order_id or "").strip()
    provider_order_id = str(provider_order_id or "").strip()
    try:
        uid = int(user_id) if user_id is not None else None
    except (TypeError, ValueError):
        uid = None

    conn = get_db()
    try:
        row = None
        if local_order_id:
            if uid is not None:
                row = conn.execute(
                    "SELECT order_id, user_id, amount, delivered_data FROM orders "
                    "WHERE order_id = ? AND user_id = ?",
                    (local_order_id, uid),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT order_id, user_id, amount, delivered_data FROM orders WHERE order_id = ?",
                    (local_order_id,),
                ).fetchone()
        if not row and provider_order_id:

            if uid is not None:
                rows = conn.execute(
                    "SELECT order_id, user_id, amount, delivered_data FROM orders "
                    "WHERE user_id = ? ORDER BY created_at DESC LIMIT 80",
                    (uid,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT order_id, user_id, amount, delivered_data FROM orders "
                    "ORDER BY created_at DESC LIMIT 120"
                ).fetchall()
            for r in rows:
                try:
                    meta = json.loads(r["delivered_data"] or "{}")
                except Exception:
                    continue
                if not isinstance(meta, dict):
                    continue

                if str(meta.get("provider_order_id") or "").strip() == provider_order_id:
                    row = r
                    break
                otype = str(meta.get("type") or "").lower()
                if otype in ("whatsapp", "wp", "hearttg", "hearttg_s2", "htg"):
                    if str(meta.get("order_id") or "").strip() == provider_order_id:
                        row = r
                        break

        if not row:
            return {"ok": False, "error": "order_not_found", "refunded": False}

        oid = str(row["order_id"])
        owner = int(row["user_id"])
        if uid is not None and owner != uid:
            return {"ok": False, "error": "not_your_order", "refunded": False}

        try:
            meta = json.loads(row["delivered_data"] or "{}") if row["delivered_data"] else {}
        except Exception:
            meta = {}
        if not isinstance(meta, dict):
            meta = {}

        if meta.get("refunded") is True or str(meta.get("status") or "").lower() == "refunded":
            try:
                already = float(meta.get("refund_amount") or row["amount"] or 0)
            except (TypeError, ValueError):
                already = float(row["amount"] or 0)
            return {
                "ok": True,
                "already": True,
                "refunded": True,
                "amount": already,
                "order_id": oid,
                "user_id": owner,
                "balance": None,
            }

        try:
            refund_amt = float(amount) if amount is not None else float(row["amount"] or 0)
        except (TypeError, ValueError):
            refund_amt = float(row["amount"] or 0)
        if refund_amt <= 0:
            return {"ok": False, "error": "zero_amount", "refunded": False, "order_id": oid}

        conn.execute("INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0.0)", (owner,))
        conn.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (refund_amt, owner),
        )

        conn.execute(
            "UPDATE users SET total_spent = CASE "
            "WHEN total_spent >= ? THEN total_spent - ? ELSE 0 END WHERE user_id = ?",
            (refund_amt, refund_amt, owner),
        )
        meta["refunded"] = True
        meta["status"] = "refunded"
        meta["refund_amount"] = refund_amt
        meta["refund_reason"] = str(reason or "")[:200]
        meta["refunded_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        conn.execute(
            "UPDATE orders SET delivered_data = ? WHERE order_id = ?",
            (json.dumps(meta, ensure_ascii=False), oid),
        )
        bal_row = conn.execute(
            "SELECT balance FROM users WHERE user_id = ?", (owner,)
        ).fetchone()
        conn.commit()
        new_bal = float(bal_row[0]) if bal_row else 0.0
        return {
            "ok": True,
            "already": False,
            "refunded": True,
            "amount": refund_amt,
            "order_id": oid,
            "user_id": owner,
            "balance": new_bal,
        }
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        logger.error("refund_order_to_user failed: %s", e)
        return {"ok": False, "error": str(e)[:160], "refunded": False}
    finally:
        try:
            conn.close()
        except Exception:
            pass

def get_user_debt(user_id: int) -> float:
    conn = get_db()
    row = conn.execute("SELECT amount FROM user_debts WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return round(float(row[0]) if row else 0.0, 2)

def add_user_debt(user_id: int, amount: float) -> float:

    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO user_debts (user_id, amount, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
            "ON CONFLICT(user_id) DO UPDATE SET amount = amount + excluded.amount, "
            "updated_at = CURRENT_TIMESTAMP",
            (user_id, amount),
        )
        conn.commit()
        row = conn.execute("SELECT amount FROM user_debts WHERE user_id = ?", (user_id,)).fetchone()
        return round(float(row[0]) if row else amount, 2)
    finally:
        conn.close()

def get_all_countries() -> list:
    return [
        {"country": "India", "flag": "🇮🇳", "price": 22},
        {"country": "USA", "flag": "🇺🇸", "price": 40},
        {"country": "UK", "flag": "🇬🇧", "price": 45},
        {"country": "Canada", "flag": "🇨🇦", "price": 45},
        {"country": "Australia", "flag": "🇦🇺", "price": 50},
        {"country": "Russia", "flag": "🇷🇺", "price": 25},
        {"country": "Brazil", "flag": "🇧🇷", "price": 25},
        {"country": "Nigeria", "flag": "🇳🇬", "price": 18},
        {"country": "Pakistan", "flag": "🇵🇰", "price": 22},
        {"country": "Bangladesh", "flag": "🇧🇩", "price": 20},
        {"country": "Indonesia", "flag": "🇮🇩", "price": 20},
        {"country": "Philippines", "flag": "🇵🇭", "price": 22},
        {"country": "Vietnam", "flag": "🇻🇳", "price": 20},
        {"country": "Mexico", "flag": "🇲🇽", "price": 28},
        {"country": "Germany", "flag": "🇩🇪", "price": 45},
        {"country": "France", "flag": "🇫🇷", "price": 45},
        {"country": "UAE", "flag": "🇦🇪", "price": 35},
        {"country": "Singapore", "flag": "🇸🇬", "price": 45},
        {"country": "Turkey", "flag": "🇹🇷", "price": 30},
        {"country": "South Africa", "flag": "🇿🇦", "price": 25},
    ]

def country_flag(country: str) -> str:
    for c in get_all_countries():
        if c["country"].lower() == country.lower():
            return c["flag"]
    return "🌍"

def country_default_price(country: str) -> float:
    for c in get_all_countries():
        if c["country"].lower() == country.lower():
            return float(c["price"])
    return default_price()

def country_off(country: str) -> bool:
    return get_setting(f"off:{country.lower()}", "0") == "1"

def get_available_countries() -> list:
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT country, flag_emoji, MIN(price) as price, COUNT(*) as stock
            FROM tg_accounts
            WHERE is_sold = 0
            GROUP BY country
            HAVING stock > 0
        """)
        rows = cursor.fetchall()
        conn.close()

        result = []
        for r in rows:
            if get_setting(f"off:{r['country'].lower()}", "0") == "1":
                continue
            result.append({
                "country": r["country"],
                "flag": r["flag_emoji"] or "🌍",
                "price": int(r["price"]),
                "stock": r["stock"]
            })

        return result
    except Exception as _e_get_available_countries:
        logger.error("get_available_countries failed (using fallback): %s", _e_get_available_countries)
        return []

async def live_countries_for_shop() -> list:
    listing = await cheap_countries()
    if listing.get("ok"):
        out = []
        for c in (listing.get("countries") or []):
            code = str(c.get("iso2") or c.get("code") or "").upper()
            stock = int(c.get("stock") or c.get("count") or 0)
            if not code or stock <= 0:
                continue
            out.append({
                "country": code,
                "code": code,
                "iso2": code,
                "name": c.get("name") or code,
                "flag": c.get("flag") or "\U0001F30D",
                "price": float(c.get("price") or 0),
                "stock": stock,
            })
        if out:
            out.sort(key=lambda x: (x["price"], -x["stock"]))
            return out
    return get_available_countries()


async def live_scam_fake_countries() -> list:
    listing = await cheap_countries()
    if listing.get("ok"):
        out = []
        for c in (listing.get("countries") or []):
            code = str(c.get("iso2") or c.get("code") or "").upper()
            stock = int(c.get("stock") or c.get("count") or 0)
            if not code or stock <= 0:
                continue
            out.append({
                "country": code,
                "code": code,
                "iso2": code,
                "name": c.get("name") or code,
                "flag": c.get("flag") or "\U0001F30D",
                "price": float(c.get("price") or 0),
                "stock": stock,
            })
        if out:
            out.sort(key=lambda x: (x["price"], -x["stock"]))
            return out
    return get_available_countries()


def get_all_stock_countries() -> list:
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT country, flag_emoji, MIN(price) as price, COUNT(*) as stock
            FROM tg_accounts WHERE is_sold = 0
            GROUP BY country ORDER BY stock DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        out = []
        seen = set()
        for r in rows:
            seen.add(r["country"].lower())
            out.append({
                "country": r["country"], "flag": r["flag_emoji"] or country_flag(r["country"]),
                "price": int(r["price"]), "stock": r["stock"], "off": country_off(r["country"]),
            })
        for k in get_all_settings_keys():
            if k.startswith("off:"):
                name = k[4:]
                if name not in seen:
                    out.append({"country": name.capitalize(), "flag": country_flag(name),
                                "price": 0, "stock": 0, "off": True})
        return out
    except Exception as _e_get_all_stock_countries:
        logger.error("get_all_stock_countries failed (using fallback): %s", _e_get_all_stock_countries)
        return []

def get_all_settings_keys() -> list:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT key FROM bot_settings")
    keys = [r[0] for r in cursor.fetchall()]
    conn.close()
    return keys

def get_account_for_country_age(country: str, age_months: int) -> Optional[dict]:
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM tg_accounts
            WHERE country LIKE ? AND age_months = ? AND is_sold = 0
            ORDER BY id ASC LIMIT 1
        """, (f"{country}%", age_months))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    except Exception as _e_get_account_for_country_age:
        logger.error("get_account_for_country_age failed (using fallback): %s", _e_get_account_for_country_age)
        return None

def get_account_age_tiers(country: str) -> list:
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT age_months, MIN(price) as price, COUNT(*) as stock
            FROM tg_accounts
            WHERE country LIKE ? AND is_sold = 0
            GROUP BY age_months
            ORDER BY age_months ASC
        """, (f"{country}%",))
        rows = cursor.fetchall()
        conn.close()

        tiers = []
        for r in rows:
            am = r["age_months"]
            tiers.append({"age": am, "label": get_age_label(am), "price": int(r["price"]), "stock": r["stock"]})

        if not tiers:
            tiers = [
                {"age": 0, "label": "🌱 Fresh (0-1 Month)", "price": 25, "stock": 0},
                {"age": 1, "label": "⏳ 1 Month (Aged)", "price": 30, "stock": 0},
                {"age": 2, "label": "⏳ 2 Months (Aged)", "price": 35, "stock": 0},
                {"age": 6, "label": "🏆 6 Months (Aged)", "price": 45, "stock": 0},
                {"age": 12, "label": "👑 1 Year (Aged)", "price": 60, "stock": 0},
            ]
        return tiers
    except Exception as _e_get_account_age_tiers:
        logger.error("get_account_age_tiers failed (using fallback): %s", _e_get_account_age_tiers)
        return []

def generate_qr(upi: str, amount: float, code: str):

    purpose = f"{PAYMENT_PREFIX}{code}"[:40]
    try:
        am = f"{float(amount):.2f}"
    except (TypeError, ValueError):
        am = str(amount)
    upi_string = f"upi://pay?pa={upi}&am={am}&cu=INR&tn={purpose}"
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(upi_string)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    return img, purpose

def generate_code() -> str:
    return "".join(secrets.choice(string.digits) for _ in range(4))

def generate_pay_note() -> str:

    return "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))

def _extract_email_body(msg) -> str:
    body = ""
    try:
        if msg.is_multipart():
            for part in msg.walk():
                ctype = part.get_content_type()
                if ctype in ("text/plain", "text/html"):
                    payload = part.get_payload(decode=True)
                    if payload:
                        body += payload.decode(errors="ignore") + "\n"
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                body = payload.decode(errors="ignore")
    except Exception:
        pass
    body = re.sub(r"<[^>]+>", " ", body or "")
    body = html.unescape(body)
    return body

def _amount_variants(amount: float) -> list:
    try:
        a = float(amount)
    except (TypeError, ValueError):
        a = 0.0
    ai = int(round(a))
    af2 = f"{a:.2f}"
    variants = {
        str(ai), f"{a:.0f}", f"{a:.1f}", af2,
        f"₹{ai}", f"₹{af2}", f"₹ {ai}", f"₹ {af2}",
        f"rs{ai}", f"rs {ai}", f"rs.{ai}", f"rs. {ai}",
        f"rs{af2}", f"rs {af2}", f"inr {ai}", f"inr{ai}",
        f"{ai}.00", f"{ai}.0",
    }
    return [v.lower() for v in variants if v]

def _extract_utr(text: str) -> str:
    if not text:
        return ""
    patterns = [
        r"(?:UTR|UPI\s*(?:Ref|Txn|Transaction|Reference)?(?:\s*(?:No|ID|Ref|Number))?)[:\s#\-]*([A-Za-z0-9]{8,22})",
        r"(?:Ref(?:erence)?\s*(?:No|Num|ID)?)[:\s#\-]*([A-Za-z0-9]{8,22})",
        r"\b(\d{12})\b",
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return ""

def _extract_received_amount(text: str) -> float:

    if not text:
        return 0.0
    raw = str(text)
    low = raw.lower()

    patterns = [

        r"(?:received|credited|deposited|credit(?:ed)?(?:\s+of)?|payment\s+of|paid\s+you|sent\s+you)\s*(?:rs\.?|inr|₹)?\s*([0-9]{1,7}(?:\.[0-9]{1,2})?)",
        r"(?:rs\.?|inr|₹)\s*([0-9]{1,7}(?:\.[0-9]{1,2})?)\s*(?:received|credited|deposited|has been credited)",

        r"you\s+(?:have\s+)?received\s+(?:rs\.?|inr|₹)?\s*([0-9]{1,7}(?:\.[0-9]{1,2})?)",

        r"(?:rs\.?|inr|₹)\s*([0-9]{1,7}(?:\.[0-9]{1,2})?)\s*(?:credite|success|paid)",

        r"(?:rs\.?|inr|₹)\s*([0-9]{1,7}(?:\.[0-9]{1,2})?)",
    ]
    candidates = []
    for p in patterns:
        for m in re.finditer(p, low, re.IGNORECASE):
            try:
                val = float(m.group(1))
            except (TypeError, ValueError):
                continue
            if 1.0 <= val <= 500000.0:
                candidates.append(val)
        if candidates:
            break
    if not candidates:
        return 0.0

    return round(float(candidates[0]), 2)

def check_gmail_payment(amount: float, code: str, expected_utr: str = "",
                         email_addr: str = None, password: str = None) -> tuple:

    email_addr = str((email_addr if email_addr is not None else GMAIL_EMAIL) or "").strip()
    password = str((password if password is not None else GMAIL_PASSWORD) or "").strip().replace(" ", "")
    if not email_addr or not password:
        return False, None, None, False, 0.0

    expected_utr = str(expected_utr or "").strip()
    expected_norm = expected_utr.replace(" ", "").upper()
    note_code = str(code or "").strip()
    note_full = f"{PAYMENT_PREFIX}{note_code}".lower() if note_code else ""

    mail = None
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com", timeout=12)
        mail.login(email_addr, password)
        mail.select("inbox", readonly=True)

        id_set = []

        terms = []
        if expected_norm and len(expected_norm) >= 6:
            terms.append(expected_utr)
            terms.append(expected_norm)
        if note_code and len(note_code) >= 4:
            terms.append(note_code)
            terms.append(f"{PAYMENT_PREFIX}{note_code}")
        for t in terms:
            t = str(t or "").strip()
            if len(t) < 4:
                continue
            try:
                st, data = mail.search(None, f'TEXT "{t}"')
                if st == "OK" and data and data[0]:
                    id_set.extend(data[0].split())
            except Exception:
                pass

        if not id_set:
            try:
                st, data = mail.search(None, "ALL")
                if st == "OK" and data and data[0]:
                    id_set = data[0].split()[-25:]
            except Exception:
                pass

        seen = set()
        scan_ids = []
        for mid in reversed(id_set):
            if mid in seen:
                continue
            seen.add(mid)
            scan_ids.append(mid)
            if len(scan_ids) >= 15:
                break

        amount_vars = _amount_variants(amount) if amount else []
        credit_keys = (
            "received", "credited", "credit", "deposited", "payment received",
            "money received", "you received", "successful", "has been credited",
            "upi", "paid you", "sent you",
        )
        utr_hit = note_hit = soft_hit = None

        for e_id in scan_ids:
            try:
                status, data = mail.fetch(e_id, "(RFC822)")
            except Exception:
                continue
            if status != "OK" or not data or not data[0]:
                continue
            try:
                msg = email.message_from_bytes(data[0][1])
            except Exception:
                continue

            subject = ""
            try:
                raw_sub = decode_header(msg.get("Subject", ""))[0][0]
                if isinstance(raw_sub, bytes):
                    raw_sub = raw_sub.decode(errors="ignore")
                subject = str(raw_sub or "")
            except Exception:
                subject = str(msg.get("Subject") or "")

            body = _extract_email_body(msg)
            full_raw = subject + " " + body
            full_text = full_raw.lower()
            full_upper = full_raw.upper().replace(" ", "")
            received_amt = _extract_received_amount(full_raw)
            parsed_utr = _extract_utr(full_raw) or ""
            from_hdr = str(msg.get("From") or "")
            sender = from_hdr[:80] if from_hdr else "UPI"

            if expected_norm and len(expected_norm) >= 6:
                if expected_norm in full_upper or (
                    parsed_utr and parsed_utr.replace(" ", "").upper() == expected_norm
                ):

                    utr_hit = (
                        True,
                        expected_utr or parsed_utr,
                        sender,
                        True,
                        float(received_amt or 0),
                    )
                    break

            if note_full and (note_full in full_text or (
                note_code and len(note_code) >= 4 and note_code.lower() in full_text
            )):
                note_hit = (
                    True,
                    parsed_utr or expected_utr or "AUTO",
                    sender,
                    True,
                    float(received_amt or 0),
                )
                break

            if not expected_norm:
                if amount_vars and not any(v in full_text for v in amount_vars):
                    continue
                if any(k in full_text for k in credit_keys):
                    if soft_hit is None:
                        soft_hit = (
                            True,
                            parsed_utr or "AUTO",
                            sender,
                            False,
                            float(received_amt or 0),
                        )

        try:
            mail.close()
            mail.logout()
        except Exception:
            pass

        if utr_hit:
            return utr_hit
        if note_hit:
            return note_hit
        if soft_hit and not expected_norm:
            return soft_hit
        return False, None, None, False, 0.0

    except Exception as e:
        logger.error("Gmail check error (%s): %s", email_addr[:24], e)
        try:
            if mail:
                mail.logout()
        except Exception:
            pass
        return False, None, None, False, 0.0

def credit_approved_deposit(tx_id: str, user_id: int, amount: float, utr: str = "", gateway: str = "UPI-AUTO") -> dict:

    conn = get_db()
    try:
        try:
            conn.execute("BEGIN IMMEDIATE")
        except Exception:
            pass

        utr_s = str(utr or "").strip()
        if not utr_s or utr_s.upper() in ("AUTO", "N/A", "NONE"):
            utr_s = f"AUTO:{user_id}:{tx_id}"

        used = conn.execute(
            "SELECT tx_id FROM deposits WHERE utr = ? AND status IN ('approved','completed') LIMIT 1",
            (utr_s,),
        ).fetchone()
        if used:
            conn.rollback()
            return {"ok": False, "error": "Payment already used", "already": True}

        row = conn.execute(
            "SELECT * FROM deposits WHERE tx_id = ? AND user_id = ?",
            (tx_id, user_id),
        ).fetchone()
        if not row:
            conn.rollback()
            return {"ok": False, "error": "Deposit not found"}
        status = str(row["status"] or "")
        if status in ("approved", "completed", "rejected", "cancelled"):
            conn.rollback()
            return {"ok": False, "error": f"Already {status}", "already": True}
        if status not in ("waiting_screenshot", "waiting_utr", "pending", "verifying"):
            conn.rollback()
            return {"ok": False, "error": f"Invalid status: {status}"}

        cur = conn.execute(
            "UPDATE deposits SET status = 'approved', amount = ?, utr = ?, gateway = ? "
            "WHERE tx_id = ? AND status IN ('waiting_screenshot','waiting_utr','pending','verifying')",
            (round(float(amount), 2), utr_s, gateway, tx_id),
        )
        if cur.rowcount != 1:
            conn.rollback()
            return {"ok": False, "error": "Race: already processed", "already": True}

        amount = round(float(amount), 2)
        debt_row = conn.execute(
            "SELECT amount FROM user_debts WHERE user_id = ?", (user_id,)
        ).fetchone()
        outstanding_debt = round(float(debt_row[0]) if debt_row else 0.0, 2)
        debt_paid = min(outstanding_debt, amount)
        wallet_credit = round(amount - debt_paid, 2)

        if debt_paid > 0:
            remaining_debt = round(outstanding_debt - debt_paid, 2)
            if remaining_debt > 0:
                conn.execute(
                    "UPDATE user_debts SET amount = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?",
                    (remaining_debt, user_id),
                )
            else:
                conn.execute("DELETE FROM user_debts WHERE user_id = ?", (user_id,))

        if wallet_credit > 0:
            conn.execute(
                "UPDATE users SET balance = balance + ? WHERE user_id = ?",
                (wallet_credit, user_id),
            )

        bal_row = conn.execute(
            "SELECT balance, referred_by, first_name FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        new_bal = float(bal_row["balance"] if bal_row else wallet_credit)
        referred_by = bal_row["referred_by"] if bal_row else None
        first_name = (bal_row["first_name"] if bal_row else "") or "User"
        conn.commit()
        return {
            "ok": True,
            "amount": amount,
            "wallet_credit": wallet_credit,
            "debt_paid": debt_paid,
            "new_balance": new_bal,
            "referred_by": referred_by,
            "first_name": first_name,
            "utr": utr or str(row["utr"] or ""),
        }
    except Exception as e:
        conn.rollback()
        logger.exception("credit_approved_deposit failed: %s", e)
        return {"ok": False, "error": str(e)}
    finally:
        conn.close()

def clear_acc_flow(context: ContextTypes.DEFAULT_TYPE):
    for k in ("flow", "acc_mode", "new_acc", "price_target", "bal_uid", "bal_mode", "ban_uid",
              "dep_code", "dep_amount", "dep_tx_id", "deposit_amount", "awaiting_deposit", "bc_chat", "bc_mid",
              "support_uid", "gv_draft", "pc_draft", "bq", "stock_edit_country", "stock_edit_new_country", "account_bio"):
        context.user_data.pop(k, None)

class _ColorButton(InlineKeyboardButton):

    def __init__(self, text, callback_data=None, url=None, style=None):
        kwargs = {"text": str(text)}
        if url:
            kwargs["url"] = url
        else:
            kwargs["callback_data"] = callback_data
        super().__init__(**kwargs)

        st = (str(style).strip().lower() if style else None) or None
        if st in ("success", "primary", "danger"):
            self._custom_style = st
        else:
            self._custom_style = None
        self._premium_icon_id = None

    def to_dict(self, *args, **kwargs):
        d = super().to_dict(*args, **kwargs)
        raw_text = d.get("text") or ""
        icon = self._premium_icon_id or _button_premium_icon(raw_text)
        if icon:
            d["icon_custom_emoji_id"] = icon
            stripped = _strip_leading_emojis(raw_text)
            if stripped:
                d["text"] = stripped
        else:
            d.pop("icon_custom_emoji_id", None)
            d["text"] = _apply_emoji_synonyms(raw_text)

        if self._custom_style:
            d["style"] = self._custom_style
        else:
            d.pop("style", None)
        return d

def _bold_button_text(text) -> str:
    return str(text)

def btn(text, callback_data=None, url=None, style=None):
    return _ColorButton(_bold_button_text(text), callback_data=callback_data, url=url, style=style)

def colored_buttons_active() -> bool:

    return False

def vip_tier(total_spent: float) -> dict:
    tier = VIP_TIERS[0]
    for t in VIP_TIERS:
        if total_spent >= t["min_spent"]:
            tier = t
    return tier

def next_vip(total_spent: float):
    for t in VIP_TIERS:
        if total_spent < t["min_spent"]:
            return t
    return None

def _today_str() -> str:
    return datetime.now().strftime("%Y-%m-%d")

def _yesterday_str() -> str:
    return datetime.fromtimestamp(time.time() - 86400).strftime("%Y-%m-%d")

def get_reward_row(user_id: int) -> dict:
    conn = get_db()
    row = conn.execute("SELECT * FROM rewards WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else {"user_id": user_id, "streak": 0, "last_claim": "", "total_earned": 0.0}

def claim_daily_reward(user_id: int):
    row = get_reward_row(user_id)
    today = _today_str()
    if row["last_claim"] == today:
        return None
    streak = row["streak"] + 1 if row["last_claim"] == _yesterday_str() else 1
    amount = min(DAILY_REWARD_BASE + (streak - 1) * DAILY_REWARD_STREAK_BONUS, DAILY_REWARD_MAX)
    amount = round(amount, 2)

    conn = get_db()
    conn.execute("""
        INSERT INTO rewards (user_id, streak, last_claim, total_earned)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET streak = ?, last_claim = ?,
                                           total_earned = total_earned + ?
    """, (user_id, streak, today, amount, streak, today, amount))
    conn.commit()
    conn.close()

    new_bal = update_user_balance(user_id, amount)
    return amount, streak, new_bal

def gv_active() -> bool:
    return get_setting("gv_active", "0") == "1"

def gv_amount() -> float:
    try:
        return float(get_setting("gv_amount", "0"))
    except (TypeError, ValueError):
        return 0.0

def gv_max_claims() -> int:
    try:
        return int(get_setting("gv_max", "0"))
    except (TypeError, ValueError):
        return 0

def gv_id() -> str:
    return get_setting("gv_id", "")

def gv_claimed_count() -> int:
    conn = get_db()
    row = conn.execute("SELECT COUNT(*) FROM giveaway_claims WHERE giveaway_id = ?", (gv_id(),)).fetchone()
    conn.close()
    return row[0] if row else 0

def gv_user_claimed(user_id: int) -> bool:
    conn = get_db()
    row = conn.execute(
        "SELECT 1 FROM giveaway_claims WHERE giveaway_id = ? AND user_id = ?",
        (gv_id(), user_id)
    ).fetchone()
    conn.close()
    return bool(row)

def promo_get(code: str):
    conn = get_db()
    row = conn.execute("SELECT * FROM promo_codes WHERE code = ?", (code,)).fetchone()
    conn.close()
    return dict(row) if row else None

def promo_redeem(user_id: int, raw_code: str):
    code = raw_code.strip().upper()
    p = promo_get(code)
    if not p:
        return False, "❌ <b>Invalid code.</b> Double-check it and try again.", None
    if not p["is_active"]:
        return False, "⛔ <b>This code is currently disabled.</b>", None
    if p["used_count"] >= p["max_uses"]:
        return False, "😩 <b>Code fully claimed — too slow!</b>", None
    conn = get_db()
    already = conn.execute("SELECT 1 FROM promo_redemptions WHERE code = ? AND user_id = ?",
                           (code, user_id)).fetchone()
    if already:
        conn.close()
        return False, "😏 <b>You already redeemed this code!</b>", None
    conn.execute("INSERT INTO promo_redemptions (code, user_id, amount) VALUES (?, ?, ?)",
                 (code, user_id, p["amount"]))
    conn.execute("UPDATE promo_codes SET used_count = used_count + 1 WHERE code = ?", (code,))
    conn.commit()
    conn.close()
    new_bal = update_user_balance(user_id, p["amount"])
    return True, p["amount"], new_bal

def promo_deactivate_if_full(code: str):
    p = promo_get(code)
    if p and p["used_count"] >= p["max_uses"]:
        conn = get_db()
        conn.execute("UPDATE promo_codes SET is_active = 0 WHERE code = ?", (code,))
        conn.commit()
        conn.close()

def alert_subscribe(user_id: int, country: str):
    conn = get_db()
    conn.execute("INSERT OR IGNORE INTO stock_alerts (user_id, country) VALUES (?, ?)",
                 (user_id, country.lower()))
    conn.commit()
    conn.close()

def alert_subscribed(user_id: int, country: str) -> bool:
    conn = get_db()
    row = conn.execute("SELECT 1 FROM stock_alerts WHERE user_id = ? AND country = ?",
                       (user_id, country.lower())).fetchone()
    conn.close()
    return bool(row)

def alert_take_subscribers(country: str) -> list:
    conn = get_db()
    rows = conn.execute("SELECT user_id FROM stock_alerts WHERE country = ?",
                        (country.lower(),)).fetchall()
    conn.execute("DELETE FROM stock_alerts WHERE country = ?", (country.lower(),))
    conn.commit()
    conn.close()
    return [r["user_id"] for r in rows]

async def announce_restock(context, country: str):
    flag = country_flag(country)
    conn = get_db()
    prow = conn.execute(
        "SELECT MIN(price) p, COUNT(*) c FROM tg_accounts WHERE country LIKE ? AND is_sold = 0",
        (f"{country}%",)).fetchone()
    conn.close()
    if not prow or not prow["c"]:
        return
    price = prow["p"] or 0
    stock = prow["c"]

    dm_text = (
        f"{divider()}\n"
        f"🚨 <b>RESTOCK ALERT!</b> 🚨\n"
        f"{divider()}\n\n"
        f"{flag} <b>{country}</b> is BACK IN STOCK!\n\n"
        f"💰 <b>Price:</b> {fmt_price(price)}\n"
        f"📦 <b>Available:</b> {stock}\n\n"
        f"⚡ <i>Sell-outs are fast — grab yours NOW!</i>"
    )
    for uid in alert_take_subscribers(country):
        try:
            await send_telegram_message(uid, dm_text, reply_markup={"inline_keyboard": [
                [{"text": "🛒 BUY NOW", "callback_data": "shop", "style": "success"}],
            ]})
        except Exception:
            pass

    if CHANNEL_ID and CHANNEL_ANNOUNCE:
        try:
            await send_log(int(CHANNEL_ID),
                f"🚨 <b>STOCK DROP!</b> 🚨\n\n"
                f"{flag} <b>{country}</b> — {fmt_price(price)}\n"
                f"📦 {stock} account(s) available\n\n"
                f"⚡ Grab yours before it sells out!")
        except Exception as e:
            logger.debug(f"channel announce failed: {e}")

def vip_badge(total_spent: float) -> str:
    t = vip_tier(total_spent)
    icons = {"Bronze": "🥉", "Silver": "🥈", "Gold": "🥇", "Platinum VIP": "💠"}
    return f"{icons.get(t['name'], '🎖')} {t['name']}"

SESSION_FAKE_PREFIX = "SESSION_"

def session_is_fake(session_string: str) -> bool:
    return (session_string or "").startswith(SESSION_FAKE_PREFIX)

def session_stats() -> dict:
    try:
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM tg_accounts");            total = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM tg_accounts WHERE is_sold = 0");  unsold = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM tg_accounts WHERE is_sold = 1");  sold = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM tg_accounts WHERE is_monitoring = 1"); monitored = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM tg_accounts WHERE is_monitoring = 2"); dead = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM tg_accounts WHERE is_logged_in = 1");  logged = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM tg_accounts WHERE has_2fa = 1");       with2fa = c.fetchone()[0]
        conn.close()
        return {"total": total, "unsold": unsold, "sold": sold, "monitored": monitored,
                "dead": dead, "logged": logged, "with2fa": with2fa,
                "live_clients": len(_active_clients)}
    except Exception as _e_session_stats:
        logger.error("session_stats failed (using fallback): %s", _e_session_stats)
        return {"total":0,"unsold":0,"sold":0,"monitored":0,"dead":0,"logged":0,"with2fa":0,"live_clients":len(_active_clients)}

def get_account_by_id(acc_id: int):
    try:
        conn = get_db()
        row = conn.execute("SELECT * FROM tg_accounts WHERE id = ?", (acc_id,)).fetchone()
        conn.close()
        return dict(row) if row else None
    except Exception as _e_get_account_by_id:
        logger.error("get_account_by_id failed (using fallback): %s", _e_get_account_by_id)
        return None

def sold_sessions_page(page: int, per_page: int = 8):
    try:
        conn = get_db()
        rows = conn.execute("""
            SELECT id, phone, country, flag_emoji, price, is_monitoring, is_logged_in,
                   otp_count, sold_to, session_string
            FROM tg_accounts WHERE is_sold = 1 ORDER BY id DESC LIMIT ? OFFSET ?
        """, (per_page, (page - 1) * per_page)).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM tg_accounts WHERE is_sold = 1").fetchone()[0]
        conn.close()
        return [dict(r) for r in rows], total
    except Exception as _e_sold_sessions_page:
        logger.error("sold_sessions_page failed (using fallback): %s", _e_sold_sessions_page)
        return []

def guide_pages() -> list:
    return [
        ("🛒 HOW TO BUY", (
            "Buying takes less than <b>60 seconds</b>:\n\n"
            "1️⃣ Tap <b>🟢 BUY ACCOUNT</b> on the main menu\n"
            "2️⃣ Pick a 🟩 <b>green country</b> (in stock)\n"
            "3️⃣ Choose the account <b>age</b> you want\n"
            "4️⃣ Check the order summary &amp; tap <b>✅ CONFIRM</b>\n\n"
            "💸 <b>No balance?</b> Tap <b>🟡 ADD FUNDS</b> — pay via UPI and "
            "your wallet is credited automatically after verification.\n\n"
            "💡 <i>Older accounts (⏳ aged / 👑 1 year+) are stronger and "
            "last longer — worth the extra rupees!</i>"
        )),
        ("⚡ AUTO OTP DELIVERY", (
            "Every purchase includes <b>FREE live OTP forwarding</b>:\n\n"
            "1️⃣ After payment, the account is linked to YOU\n"
            "2️⃣ Log in to Telegram with the delivered number\n"
            "3️⃣ The login code arrives in THIS chat — instantly ⚡\n"
            "4️⃣ You also get a 🎉 success message when login completes\n\n"
            "⚠️ <b>Important:</b> you get a maximum of <b>2 OTP codes</b> "
            "per purchase, so keep the code safe and type it correctly.\n\n"
            "💡 <i>Don't close or block the bot — it's your OTP receiver!</i>"
        )),
        ("🔐 LOGIN TO YOUR ACCOUNT", (
            "The account comes with <b>phone + session + 2FA</b>:\n\n"
            "1️⃣ Open Telegram → <b>Log in by phone number</b>\n"
            "2️⃣ Enter the phone you bought\n"
            "3️⃣ The OTP arrives here — type it in Telegram\n"
            "4️⃣ If 2FA was included, enter the 🔐 cloud password we sent\n"
            "5️⃣ Done — the account is fully YOURS ✅\n\n"
            "🛡 <b>Safety rules:</b>\n"
            "▪️ Never share the 2FA password with anyone\n"
            "▪️ Set YOUR own recovery email after login\n"
            "▪️ Don't spam from a fresh account — warm it up slowly"
        )),
        ("💳 DEPOSITS &amp; UPI", (
            "Adding money is <b>automatic</b> via bank email:\n\n"
            "1️⃣ Tap <b>🟡 ADD FUNDS</b> → choose an amount\n"
            "2️⃣ Pay the QR / UPI — <b>EXACT amount</b>\n"
            "3️⃣ Wait 10–30 sec, then tap <b>I HAVE PAID</b>\n"
            "4️⃣ Bot checks confirmation email → balance credits instantly\n"
            "5️⃣ If auto fails, send screenshot for manual approval\n\n"
            "⚠️ <b>Important:</b> Pay the exact amount. Never send fake proof."
        )),
        ("💼 EARN MONEY", (
            f"<b>{store_name()} pays you — 4 ways:</b>\n\n"
            f"🎁 <b>Refer &amp; Earn</b> — {REFERRAL_PERCENT}% of every deposit "
            "your friends make, FOREVER. Share your link from 💼 Earn hub.\n\n"
            "🏆 <b>Daily Check-in</b> — free money every day, bigger with "
            "every streak day. Don't break the chain! 🔥\n\n"
            "🎉 <b>Giveaways</b> — free balance drops, announced in the "
            f"channel. Claim inside the 💼 Earn hub.\n\n"
            "🎟 <b>Promo codes</b> — grab codes from our channel and redeem "
            "them for free balance.\n\n"
            "🧭 <b>Account Guide</b> — browse available stock, review details, "
            "and use the support button if you need help."
        )),
        ("❓ FAQ", (
            "<b>Q: How fast is delivery?</b>\n"
            "A: Instant. Automated 24/7 — even at 3 AM ⚡\n\n"
            "<b>Q: Is the account mine forever?</b>\n"
            "A: Yes — full session + 2FA handed to you.\n\n"
            "<b>Q: Payment done but not verified?</b>\n"
            "A: Wait 1–2 min, verify again, then tap 🆘 CONTACT ADMIN.\n\n"
            "<b>Q: Where do I get stock updates?</b>\n"
            f"📢 Join our channel: @{channel_username()}\n\n"
            "<b>Q: Still need help?</b>\n"
            f"🆘 @{support_username()} — or use CONTACT ADMIN in the bot."
        )),
    ]

def divider() -> str:
    return "✦━━━━━━━━━━━━━━━━━━━━✦"

def menu_banners(user_id: int) -> str:
    banners = []
    if gv_active() and not gv_user_claimed(user_id):
        banners.append("🎉 <b>GIVEAWAY LIVE</b> — free money waiting!")
    try:
        rw = get_reward_row(user_id)
        if rw["last_claim"] != _today_str():
            banners.append("🎁 <b>DAILY REWARD</b> — check-in to claim!")
    except Exception:
        pass
    if not banners:
        return ""
    return "\n\n✦ <b>Today:</b> " + "  •  ".join(banners)

def welcome_text_for(user_row, tg_user, stock: int = None) -> str:

    uid = tg_user.id
    stock_txt = format_stock_count(stock) if stock is not None else "…"
    return WELCOME_TEXT.format(
        store=html.escape(store_name()),
        tagline=html.escape(store_tagline()),
        name=html.escape(tg_user.first_name or "User"),
        id=uid,
        balance=f"{user_row['balance']:.2f}",
        currency=CURRENCY_SYMBOL,
        stock=stock_txt,
    )

async def build_welcome_text(user_row, tg_user) -> str:
    stock = await get_live_stock_count()
    return welcome_text_for(user_row, tg_user, stock=stock)

def main_menu_kb(user_id: int) -> InlineKeyboardMarkup:
    rows = [
        [btn("🛒 Buy Account", "shop", style="success")],
        [
            btn("📦 My Orders", "orders", style="primary"),
            btn("👤 Profile", "prof", style="primary"),
        ],
        [
            btn("💰 Recharge", "dep", style="primary"),
            btn("🎁 Refer | Code", "refer_code", style="primary"),
        ],
        [
            btn("🔑 Reseller API", "reseller", style="primary"),
            btn("📋 Support", "support", style="primary"),
        ],
        [btn("📜 Terms & Conditions", "terms", style="primary")],
    ]
    if is_admin(user_id):
        rows.append([btn("👑 Admin Panel", "adm", style="danger")])
    return InlineKeyboardMarkup(rows)

def products_kb(countries: list, page: int = 1) -> InlineKeyboardMarkup:
    page_size = 8
    total = len(countries)
    total_pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(page, total_pages))
    start = (page - 1) * page_size
    items = countries[start:start + page_size]

    keyboard = []
    for c in items:
        if c["stock"] > 0:
            keyboard.append([btn(
                f"{c['flag']} {c['country']} — {fmt_price(c['price'])} 〔{c['stock']}〕",
                f"cty_{c['country']}", style="success"
            )])
        else:
            keyboard.append([btn(
                f"{c['flag']} {c['country']} — OUT OF STOCK",
                "noop", style="danger"
            )])

    nav = []
    if page > 1:
        nav.append(btn("« Prev", f"manpg_{page-1}", style="primary"))
    nav.append(btn(f"• {page}/{total_pages} •", "noop", style="primary"))
    if page < total_pages:
        nav.append(btn("Next »", f"manpg_{page+1}", style="primary"))
    if nav:
        keyboard.append(nav)

    keyboard.append([
        btn("🔄 Refresh", "manual_accounts", style="success"),
        btn("← Back", "shop", style="primary"),
        btn("🏠 Home", "menu", style="primary"),
    ])
    return InlineKeyboardMarkup(keyboard)

def age_tiers_kb(country: str, tiers: list) -> InlineKeyboardMarkup:
    keyboard = []
    for t in tiers:
        if t["stock"] > 0:
            keyboard.append([btn(
                f"{t['label']} — {fmt_price(t['price'])} 〔{t['stock']}〕",
                f"age_{country}_{t['age']}", style="success"
            )])
        else:
            keyboard.append([btn(
                f"{t['label']} — OUT OF STOCK",
                "noop", style="danger"
            )])
    if all(t["stock"] == 0 for t in tiers):
        keyboard.append([btn("🔔 Alert Me When Restocked", f"alme_{country}", style="danger")])
    keyboard.append([
        btn("← Back", "manual_accounts", style="primary"),
        btn("🏠 Home", "menu", style="primary"),
    ])
    return InlineKeyboardMarkup(keyboard)

def confirm_buy_kb(acc_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("✅ Confirm Purchase", f"dobuy_{acc_id}", style="success")],
        [btn("← Back to Shop", "shop", style="primary")],
        [btn("🏠 Home", "menu", style="primary")],
    ])

def deposit_qr_pick_kb(amount: float) -> InlineKeyboardMarkup:

    am = f"{float(amount):g}"
    return InlineKeyboardMarkup([
        [
            btn("📱 QR 1", f"depqr_1_{am}", style="success"),
            btn("📱 QR 2", f"depqr_2_{am}", style="success"),
        ],
        [btn("✕ Cancel", "dep_cancel", style="danger")],
    ])

def _deposit_upi_for_slot(slot: int) -> str:
    slot = int(slot or 1)
    if slot == 2:
        return (UPI2_ID or "").strip() or upi_id()
    return upi_id()

def _deposit_gmail_for_slot(slot: int) -> tuple:

    slot = int(slot or 1)
    if slot == 2:
        return (GMAIL2_EMAIL or "").strip(), (GMAIL2_PASSWORD or "").strip().replace(" ", "")
    return (GMAIL_EMAIL or "").strip(), (GMAIL_PASSWORD or "").strip().replace(" ", "")

def deposit_kb() -> InlineKeyboardMarkup:

    return InlineKeyboardMarkup([
        [
            btn("₹10", "dep_10", style="success"),
            btn("₹50", "dep_50", style="success"),
            btn("₹100", "dep_100", style="success"),
        ],
        [
            btn("₹250", "dep_250", style="success"),
            btn("₹500", "dep_500", style="success"),
            btn("₹1000", "dep_1000", style="success"),
        ],
        [btn("✏️ Custom Amount", "dep_cust", style="primary")],
        [btn("« Back", "dep", style="primary"), btn("🏠 Home", "menu", style="primary")],
    ])

def recharge_hub_kb() -> InlineKeyboardMarkup:

    return InlineKeyboardMarkup([
        [btn("🇮🇳 Pay via UPI (India)", "dep_upi", style="success")],
        [btn("💎 Pay via Crypto (Global)", "dep_crypto", style="primary")],
        [btn("📜 Recharge History", "dep_hist", style="primary")],
        [btn("« Back to Menu", "menu", style="primary")],
    ])

def crypto_pay_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn(f"💬 DM Admin — {SUPPORT_USERNAME}", url=f"https://t.me/{SUPPORT_USERNAME.lstrip('@')}")],
        [btn("« Back", "dep", style="primary")],
    ])

def verify_pay_kb() -> InlineKeyboardMarkup:

    return InlineKeyboardMarkup([
        [btn("✅ Submit UTR / Txn ID", "dep_utr_ask", style="success")],
        [btn("❌ Cancel Payment", "dep_cancel", style="danger")],
    ])

def manual_deposit_cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("❌ Cancel", "dep_cancel", style="danger"),
         btn("🏠 Home", "menu", style="primary")],
    ])

def payment_admin_kb(customer_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("✅ ACCEPT", f"depapprove_{customer_id}", style="success"),
         btn("❌ REJECT", f"depreject_{customer_id}", style="danger")],
    ])

def back_home_kb(back_cb: str = "menu") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("← Back", back_cb, style="primary"),
         btn("🏠 Home", "menu", style="primary")],
    ])

def admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            btn("STATS ", "adm_stats", style="primary"),
            btn("STOCK ", "adm_stock", style="primary"),
        ],
        [
            btn("PRICING ", "adm_pricing", style="primary"),
            btn("USERS ", "adm_users", style="primary"),
        ],
        [
            btn("BROADCAST l", "adm_bc", style="primary"),
            btn("SETTINGS ", "adm_set", style="primary"),
        ],
        [
            btn("LEADERBOARD ", "adm_leaderboard", style="success"),
            btn("PROMO ", "adm_promo", style="success"),
        ],
        [
            btn("SESSIONS ", "adm_sessions", style="primary"),
            btn("ORDERS ", "adm_orders", style="primary"),
        ],
        [
            btn("EXPORT ", "adm_export", style="primary"),
            btn("PENDING ", "adm_pending", style="primary"),
        ],
        [btn("💳 PENDING PAYMENTS", "adm_payments", style="success")],
        [btn("➕ ADD ADMIN", "adm_add_admin", style="success")],
        [btn("🏠 Home", "menu", style="primary")],
    ])

def admin_stock_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("🔑 Add via LOGIN (real session)", "stk_login", style="success")],
        [btn("📝 Quick Add (manual session)", "stk_manual", style="primary")],
        [btn("📝 Change Account Bio", "adm_change_bio", style="success")],
        [btn("✏️ Edit Account Details", "adm_edit_details", style="success")],
        [btn("🔄 In / Out of Stock", "adm_toggle", style="primary")],
        [btn("✏️ Edit Country / Flag", "adm_edit_stock", style="success")],
        [btn("🗑 Remove Stock", "adm_remove", style="danger")],
        [btn("🔁 Restart OTP Forwarder", "adm_otp_reset", style="primary")],
        [btn("📚 BULK QUICK ADD", "stk_bulk", style="primary")],
        [btn("« Admin", "adm", style="primary"),
         btn("🏠 Home", "menu", style="primary")],
    ])

def admin_pricing_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("🌍 Change Country Price", "pr_cty", style="success")],
        [btn("📱 Change Phone Price", "pr_phone", style="primary")],
        [btn("⚙️ Default Price", "pr_default", style="primary")],
        [btn("📈 Cheap API Margin", "pr_api_margin", style="success")],
        [btn("📋 View Pricelist", "adm_pricelist", style="primary")],
        [btn("« Admin", "adm", style="primary"),
         btn("🏠 Home", "menu", style="primary")],
    ])

def admin_users_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            btn("💰 Add Balance", "us_bal", style="success"),
            btn("💸 Deduct Balance", "us_deduct", style="danger"),
        ],
        [btn("🚫 Ban / ♻️ Unban", "us_ban", style="danger")],
        [btn("🔍 User Info", "us_info", style="primary")],
        [btn("📋 User List", "us_list", style="primary")],
        [btn("« Admin", "adm", style="primary"),
         btn("🏠 Home", "menu", style="primary")],
    ])

def admin_settings_kb() -> InlineKeyboardMarkup:
    maint = "🟢 ON" if maintenance_on() else "🔴 OFF"
    has_vid = bool((get_setting("menu_video_file_id", "") or "").strip() or (get_setting("menu_video_url", "") or "").strip())
    vid_label = "🎬 Menu Video: SET ✓" if has_vid else "🎬 Set Menu Video"
    rows = [
        [
            btn("🤖 Bot Name", "cfg_name", style="primary"),
            btn("📢 Channel", "cfg_channel", style="primary"),
        ],
        [
            btn("🆘 Support", "cfg_support", style="primary"),
            btn("💳 UPI ID", "cfg_upi", style="primary"),
        ],
        [btn("💬 Tagline", "cfg_tag", style="primary")],
        [btn(vid_label, "cfg_menu_video", style="success" if has_vid else "primary")],
    ]
    if has_vid:
        rows.append([btn("🗑 Clear Menu Video", "cfg_menu_video_clear", style="danger")])
    rows.append([btn("📢 Force-Sub: ON/OFF", "cfg_fs", style="primary")])
    rows.append([btn(f"🔧 Maintenance: {maint}", "cfg_maint",
                     style="danger" if maintenance_on() else "success")])
    rows.append([btn("« Admin", "adm", style="primary"),
                 btn("🏠 Home", "menu", style="primary")])
    return InlineKeyboardMarkup(rows)

def admin_giveaway_kb() -> InlineKeyboardMarkup:
    on = gv_active()
    return InlineKeyboardMarkup([
        [btn("🎉 NEW GIVEAWAY", "agv_new", style="success")],
        [btn("🟢 TURN ON" if not on else "🔴 TURN OFF", "agv_toggle",
             style="success" if not on else "danger")],
        [btn("♻️ Reset Claims", "agv_reset", style="danger")],
        [btn("« Admin", "adm", style="primary"),
         btn("🏠 Home", "menu", style="primary")],
    ])

def broadcast_confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("SEND TO ALL ✅", "bc_send", style="success")],
        [btn("❌ Cancel", "bc_cancel", style="danger")],
    ])

def new_acc_cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("❌ Cancel", "acc_cancel", style="danger")],
    ])

def _default_force_channels() -> list:

    chans = []
    try:
        cid = int(CHANNEL_ID) if CHANNEL_ID else 0
    except (TypeError, ValueError):
        cid = 0
    uname = (CHANNEL_USERNAME or "").lstrip("@").strip()
    if cid:
        invite = f"https://t.me/{uname}" if uname else ""
        chans.append({
            "id": cid,
            "username": uname,
            "title": uname or str(cid),
            "invite": invite,
            "private": False,
        })
    return chans

def get_force_channels() -> list:

    configured = get_setting("force_channels_set", "0") == "1"
    raw = (get_setting("force_channels", "") or "").strip()
    if configured:
        try:
            data = json.loads(raw) if raw else []
        except Exception as e:
            logger.warning("force_channels parse: %s", e)
            data = []
        out = []
        if isinstance(data, list):
            for c in data:
                if not isinstance(c, dict):
                    continue
                try:
                    cid = int(c.get("id") or 0)
                except (TypeError, ValueError):
                    continue
                if not cid:
                    continue
                out.append({
                    "id": cid,
                    "username": str(c.get("username") or "").lstrip("@"),
                    "title": str(c.get("title") or c.get("username") or str(cid)),
                    "invite": str(c.get("invite") or ""),
                    "private": bool(c.get("private")),
                })
        return out

    return _default_force_channels()

def save_force_channels(chans: list) -> None:
    clean = []
    for c in chans or []:
        if not isinstance(c, dict):
            continue
        try:
            cid = int(c.get("id") or 0)
        except (TypeError, ValueError):
            continue
        if not cid:
            continue
        clean.append({
            "id": cid,
            "username": str(c.get("username") or "").lstrip("@"),
            "title": str(c.get("title") or c.get("username") or str(cid))[:64],
            "invite": str(c.get("invite") or "")[:200],
            "private": bool(c.get("private")),
        })
    set_setting("force_channels", json.dumps(clean, ensure_ascii=False))
    set_setting("force_channels_set", "1")

def add_force_channel(chat_id: int, username: str = "", title: str = "",
                      invite: str = "", private: bool = False) -> list:
    chans = get_force_channels()
    chans = [c for c in chans if int(c.get("id") or 0) != int(chat_id)]
    uname = (username or "").lstrip("@")
    if not invite:
        invite = f"https://t.me/{uname}" if uname else ""
    chans.append({
        "id": int(chat_id),
        "username": uname,
        "title": (title or uname or str(chat_id))[:64],
        "invite": invite,
        "private": bool(private),
    })
    save_force_channels(chans)
    return chans

def remove_force_channel(chat_id: int) -> list:
    chans = [c for c in get_force_channels() if int(c.get("id") or 0) != int(chat_id)]
    save_force_channels(chans)
    return chans

def _ensure_force_join_table():
    try:
        conn = get_db()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS force_join_requests (
                user_id INTEGER NOT NULL,
                chat_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, chat_id)
            )
            """
        )
        conn.commit()
        conn.close()
    except Exception as e:
        logger.warning("force_join_requests table: %s", e)

def record_force_join_request(user_id: int, chat_id: int) -> None:
    _ensure_force_join_table()
    try:
        conn = get_db()
        conn.execute(
            "INSERT OR REPLACE INTO force_join_requests (user_id, chat_id, created_at) VALUES (?,?,CURRENT_TIMESTAMP)",
            (int(user_id), int(chat_id)),
        )
        conn.commit()
        conn.close()
    except Exception as e:
        logger.warning("record join request: %s", e)

def has_force_join_request(user_id: int, chat_id: int) -> bool:
    _ensure_force_join_table()
    try:
        conn = get_db()
        row = conn.execute(
            "SELECT 1 FROM force_join_requests WHERE user_id=? AND chat_id=? LIMIT 1",
            (int(user_id), int(chat_id)),
        ).fetchone()
        conn.close()
        return bool(row)
    except Exception:
        return False

def clear_force_join_request(user_id: int, chat_id: int = None) -> None:
    _ensure_force_join_table()
    try:
        conn = get_db()
        if chat_id is None:
            conn.execute("DELETE FROM force_join_requests WHERE user_id=?", (int(user_id),))
        else:
            conn.execute(
                "DELETE FROM force_join_requests WHERE user_id=? AND chat_id=?",
                (int(user_id), int(chat_id)),
            )
        conn.commit()
        conn.close()
    except Exception:
        pass

def force_sub_kb() -> InlineKeyboardMarkup:
    rows = []
    for i, ch in enumerate(get_force_channels(), 1):
        invite = (ch.get("invite") or "").strip()
        uname = (ch.get("username") or "").strip()
        if not invite and uname:
            invite = f"https://t.me/{uname}"
        title = (ch.get("title") or uname or f"Channel {i}")[:28]
        priv = "🔒 " if ch.get("private") else "📢 "
        if invite:
            rows.append([btn(f"{priv}Join {title}", url=invite, style="primary")])
        else:
            rows.append([btn(f"{priv}{title} (set invite link)", "fscheck", style="primary")])
    rows.append([btn("✅ I Joined / Requested — Check", "fscheck", style="success")])
    return InlineKeyboardMarkup(rows)

async def _member_ok(bot, chat_id: int, user_id: int, private: bool = False) -> bool:

    try:
        m = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)
        status = str(getattr(m, "status", "") or "").lower()
        if status in ("member", "administrator", "creator", "restricted"):
            return True
        if private and has_force_join_request(user_id, chat_id):
            return True
        return False
    except Exception as e:
        logger.debug("get_chat_member %s/%s: %s", chat_id, user_id, e)
        if private and has_force_join_request(user_id, chat_id):
            return True
        return False

async def check_force_sub(bot, user_id: int) -> bool:

    if is_admin(user_id):
        return True
    fs_on = get_setting("force_sub", "1" if FORCE_SUB else "0") == "1"
    if not fs_on:
        return True
    chans = get_force_channels()
    if not chans:
        logger.error("Force-sub ON but no channels configured")
        return False
    for ch in chans:
        cid = int(ch.get("id") or 0)
        if not cid:
            return False
        ok = await _member_ok(bot, cid, user_id, private=bool(ch.get("private")))
        if not ok:
            return False
    return True

async def send_force_sub_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):

    chans = get_force_channels()
    lines = [
        f"{divider()}",
        f"📢 <b>JOIN REQUIRED CHANNELS</b>",
        f"{divider()}",
        "",
        f"🔒 Bot use karne se pehle <b>saare</b> channels join / request karo:",
        "",
    ]
    for i, ch in enumerate(chans, 1):
        title = html.escape(str(ch.get("title") or ch.get("username") or ch.get("id")))
        kind = "Private (Request to Join)" if ch.get("private") else "Public"
        lines.append(f"{i}. <b>{title}</b> — <i>{kind}</i>")
    lines += [
        "",
        f"1️⃣ Har channel pe <b>Join / Request</b> dabao",
        f"2️⃣ Private channel pe <b>Request to Join</b> bhejo",
        f"3️⃣ Phir <b>I Joined / Requested — Check</b> dabao",
        "",
        f"⚠️ Private channel: bot admin hona chahiye (invite links permission).",
    ]
    text = "\n".join(lines)
    if update.callback_query:
        await safe_edit_or_reply(update.callback_query, text, force_sub_kb())
    elif update.message:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=force_sub_kb())

_MENU_VIDEO_FILE_ID = None

async def _delete_menu_video(context, chat_id: int):

    try:
        mid = context.user_data.pop("menu_video_msg_id", None)
    except Exception:
        mid = None
    if not mid or not chat_id:
        return
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=mid)
    except Exception:
        pass

async def send_main_menu(bot, chat_id: int, user_row, tg_user, context=None, query=None):

    global _MENU_VIDEO_FILE_ID
    caption = await build_welcome_text(user_row, tg_user)
    try:
        caption = _premiumize_text(caption)
    except Exception:
        pass
    kb = main_menu_kb(tg_user.id)

    file_id = (
        (_MENU_VIDEO_FILE_ID or "").strip()
        or (get_setting("menu_video_file_id", "") or "").strip()
        or (CFG("MENU_VIDEO_FILE_ID", "")).strip()
    )
    video_url = (
        (get_setting("menu_video_url", "") or "").strip()
        or (CFG("MENU_VIDEO_URL", "")).strip()
    )

    async def _send_vid(src):

        try:
            return await bot.send_document(
                chat_id=chat_id,
                document=src,
                caption=caption,
                parse_mode=ParseMode.HTML,
                reply_markup=kb,
                disable_content_type_detection=False,
            )
        except Exception:

            return await bot.send_video(
                chat_id=chat_id,
                video=src,
                caption=caption,
                parse_mode=ParseMode.HTML,
                reply_markup=kb,
                supports_streaming=False,
            )

    video_sent = False
    if file_id:
        try:
            msg = await _send_vid(file_id)
            _MENU_VIDEO_FILE_ID = file_id
            video_sent = True
            if context is not None and msg:
                context.user_data["menu_video_msg_id"] = msg.message_id
            return
        except Exception as e:
            logger.warning("menu video file_id failed: %s", e)
            _MENU_VIDEO_FILE_ID = None
            try:
                set_setting("menu_video_file_id", "")
            except Exception:
                pass

    if (not video_sent) and video_url.startswith("http"):
        try:
            msg = await _send_vid(video_url)
            video_sent = True
            if msg:
                fid_new = None
                if getattr(msg, "document", None) and msg.document.file_id:
                    fid_new = msg.document.file_id
                elif getattr(msg, "video", None) and msg.video.file_id:
                    fid_new = msg.video.file_id
                if fid_new:
                    _MENU_VIDEO_FILE_ID = fid_new
                    set_setting("menu_video_file_id", fid_new)
            if context is not None and msg:
                context.user_data["menu_video_msg_id"] = msg.message_id
            return
        except Exception as e:
            logger.warning("menu video URL failed: %s", e)

    try:
        msg = await bot.send_message(chat_id, caption, parse_mode=ParseMode.HTML, reply_markup=kb)
        if context is not None and msg:
            context.user_data["menu_video_msg_id"] = msg.message_id
    except Exception:
        if query is not None:
            try:
                await safe_edit_or_reply(query, caption, kb)
            except Exception:
                pass

async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    register_owner_username(user)
    chat = update.effective_chat

    if chat and str(getattr(chat, "type", "") or "").lower() == "channel":
        return
    if not user or not getattr(user, "id", None):
        return

    if chat and str(getattr(chat, "type", "") or "").lower() in ("group", "supergroup"):
        try:
            bot_info = await context.bot.get_me()
            uname = bot_info.username or "bot"
            await update.message.reply_text(
                f"👋 Open me in <b>private chat</b> to use the shop:\n"
                f"➡️ https://t.me/{uname}?start=1",
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            )
        except Exception:
            pass
        return

    ref_by = None

    if context.args:
        try:
            arg = context.args[0]
            if arg.startswith("ref_"):
                ref_by = int(arg.replace("ref_", ""))
                if ref_by == user.id:
                    ref_by = None
        except Exception:
            pass

    db_user = get_or_create_user(user.id, user.username, user.first_name, ref_by)

    if db_user["is_banned"] and not is_admin(user.id):
        await update.message.reply_text(
            f"{divider()}\n"
            f"🚫 <b>ACCESS DENIED</b>\n"
            f"{divider()}\n\n"
            f"You have been <b>banned</b> from {html.escape(store_name())}.\n"
            f"🆘 Contact support: @{support_username()}",
            parse_mode=ParseMode.HTML,
        )
        return

    if maintenance_on() and not is_admin(user.id):
        await update.message.reply_text(
            f"{divider()}\n"
            f"🔧 <b>MAINTENANCE MODE</b>\n"
            f"{divider()}\n\n"
            f"{html.escape(store_name())} is under maintenance right now.\n"
            f"⏰ Please check back a little later!",
            parse_mode=ParseMode.HTML,
        )
        return

    if not await check_force_sub(context.bot, user.id):
        await send_force_sub_prompt(update, context)
        return

    if not user_terms_accepted(user.id):
        await send_terms_prompt(update, context)
        return

    await maybe_confirm_referral_and_notify(context.bot, user.id, user.first_name or "")

    chat_id = update.effective_chat.id if update.effective_chat else user.id
    await send_main_menu(context.bot, chat_id, db_user, user, context=context)

    await log_event("user_join",
        f"👤 <b>New User</b>\n\n"
        f"🆔 <b>User ID:</b> <code>{user.id}</code>\n"
        f"👤 <b>Name:</b> {html.escape(user.first_name)}\n"
        f"📛 <b>Username:</b> @{user.username or 'None'}")

def support_message() -> str:
    return (
        "🆘 <b>SUPPORT</b>\n\n"
        "Need help with orders, OTP or payments?\n"
        "Use the buttons below to reach us.\n\n"
        "📌 <b>USEFUL LINKS:</b>\n"
        f"👥 <b>Join Group:</b> <code>{SUPPORT_USERNAME}</code>\n"
        f"💬 <b>Direct / DM:</b> <code>{SUPPORT_USERNAME}</code>\n"
        "🦋 <b>Admin:</b> @" + support_username()
    )

def support_info_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("👥 Join Channel", url=f"https://t.me/{CHANNEL_USERNAME.lstrip('@')}", style="primary"),
         btn("💬 Direct DM", url=f"https://t.me/{SUPPORT_USERNAME.lstrip('@')}", style="primary")],
        [btn("🦋 Contact Admin", url=f"https://t.me/{SUPPORT_USERNAME.lstrip('@')}", style="primary")],
        [btn("🏠 Home", "menu", style="primary")],
    ])

async def build_reseller_bot_file(setup: dict, buyer_id: int) -> str:

    here = ""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        here = os.getcwd()
    cwd = os.getcwd()
    template_paths = [
        os.path.join(here, "reseller.py"),
        os.path.join(cwd, "reseller.py"),
        os.path.join(here, "templates", "reseller.py"),
        os.path.join(cwd, "templates", "reseller.py"),
        "/home/workdir/attachments/reseller.py",
        "/home/workdir/artifacts/reseller.py",
        "reseller.py",
    ]

    self_paths = [
        os.path.abspath(__file__) if here else "",
        os.path.join(here, "main.py"),
        os.path.join(cwd, "main.py"),
        "/home/workdir/artifacts/main.py",
    ]
    src = None
    for p in template_paths:
        try:
            if p and os.path.isfile(p) and os.path.getsize(p) > 10000:
                src = p
                break
        except Exception:
            continue
    if not src:
        for p in self_paths:
            try:
                if p and os.path.isfile(p) and os.path.getsize(p) > 10000:
                    src = p
                    logger.warning("reseller.py missing — using %s as clone template", p)
                    break
            except Exception:
                continue
    if not src:
        raise FileNotFoundError(
            "reseller.py template not found. Upload reseller.py next to main.py on the host."
        )
    with open(src, "r", encoding="utf-8", errors="replace") as fh:
        code = fh.read()
    token = str(setup.get("bot_token") or "").strip()
    owner = int(setup.get("owner_id") or 0)
    upi = str(setup.get("upi_id") or "").strip()
    gmail = str(setup.get("gmail") or "").strip()
    ch_user = str(setup.get("channel_username") or "").strip().lstrip("@")
    ch_id = int(setup.get("channel_id") or 0)
    logs_id = str(setup.get("logs_id") or "").strip()

    def _sub(pattern, repl, count=1):
        nonlocal code
        code2, n = re.subn(pattern, repl, code, count=count)
        if n:
            code = code2
        return n

    n_tok = _sub(
        r'BOT_TOKEN\s*=\s*os\.getenv\("BOT_TOKEN",\s*"[^"]*"\)\.strip\(\)',
        f'BOT_TOKEN     = CFG("BOT_TOKEN", "{token}").strip()',
    )
    if not n_tok:
        _sub(r'BOT_TOKEN\s*=\s*"[^"]*"', f'BOT_TOKEN     = "{token}"')
    _sub(r'ADMIN_IDS\s*=\s*\[[^\]]*\]', f'ADMIN_IDS     = [{owner}]')
    _sub(r'CHANNEL_USERNAME\s*=\s*"[^"]*"', f'CHANNEL_USERNAME  = "@{ch_user}"')
    _sub(r'CHANNEL_ID\s*=\s*-?\d+', f'CHANNEL_ID        = {ch_id}')
    _sub(r'UPI_ID\s*=\s*"[^"]*"', f'UPI_ID        = "{upi}"')
    if upi:
        _sub(
            r'UPI2_ID\s*=\s*os\.getenv\("UPI2_ID",\s*"[^"]*"\)\.strip\(\)',
            f'UPI2_ID       = CFG("UPI2_ID", "{upi}").strip()',
        )
    if gmail:
        _sub(
            r'GMAIL_EMAIL\s*=\s*os\.getenv\("GMAIL_EMAIL",\s*"[^"]*"\)\.strip\(\)',
            f'GMAIL_EMAIL     = CFG("GMAIL_EMAIL", "{gmail}").strip()',
        )
    if logs_id:
        _sub(r'LOGS_CHAT_ID\s*=\s*"[^"]*"', f'LOGS_CHAT_ID  = "{logs_id}"')
    _sub(r'BOT_VERSION\s*=\s*"[^"]*"', f'BOT_VERSION   = "5.0-R{buyer_id}"')

    _sub(r'DB_PATH\s*=\s*"[^"]*"', f'DB_PATH = "reseller_{buyer_id}.db"')

    out_dir = here or cwd or "."
    try:
        os.makedirs(out_dir, exist_ok=True)
    except Exception:
        out_dir = cwd or "."
    out_path = os.path.join(out_dir, f"new_reseller_{buyer_id}.py")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(code)
    if not os.path.isfile(out_path) or os.path.getsize(out_path) < 1000:
        raise RuntimeError(f"Failed to write clone file at {out_path}")
    return out_path

def reseller_plans_msg() -> str:

    return (
        "✦━━━━━━━━━━━━━━━━━━━━✦\n"
        "❤️ <b>HEY RESELLERS!</b>\n"
        "✦━━━━━━━━━━━━━━━━━━━━✦\n\n"
        "🎁 <b>14 DAYS FREE TRIAL</b> 🔑\n\n"
        "🤖 <b>Cheap API Clone Bot</b>\n"
        "💰 <b>Price:</b> ₹0 (FREE)\n\n"
        "🚀 Launch Your Own Telegram\n"
        "Accounts Selling Bot!\n"
        "⏳ Full Access For <b>14 Days</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"📩 Want This Bot?\n"
        f"DM — <b>{SUPPORT_USERNAME}</b> ❤️\n"
        "✦━━━━━━━━━━━━━━━━━━━━✦"
    )

def reseller_plans_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("📩 Contact Developer", url=f"https://t.me/{SUPPORT_USERNAME.lstrip('@')}", style="success")],
        [btn("« Back", "menu", style="primary")],
    ])

RESELLER_PLANS = {
    "499": {"price": 499.0, "name": "CHEAP API CLONE BOT", "code": "clone_bot"},
    "149": {"price": 149.0, "name": "API ACCESS ONLY", "code": "api_only"},
    "249": {"price": 249.0, "name": "MANUAL AC SELLING BOT", "code": "manual_bot"},
    "699": {"price": 699.0, "name": "API KEY + SELLING BOT", "code": "api_bot"},
}

async def command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    command = (update.message.text or "").split()[0].lstrip("/").split("@")[0].lower()
    db_user = get_or_create_user(user.id, user.username, user.first_name, None)

    if db_user["is_banned"] and not is_admin(user.id):
        await update.message.reply_text(
            f"🚫 <b>ACCESS DENIED</b>\n\nYou have been banned from {html.escape(store_name())}.",
            parse_mode=ParseMode.HTML,
        )
        return

    if maintenance_on() and not is_admin(user.id):
        await update.message.reply_text(
            f"🔧 <b>MAINTENANCE MODE</b>\n\n{html.escape(store_name())} is under maintenance right now.",
            parse_mode=ParseMode.HTML,
        )
        return

    if not await check_force_sub(context.bot, user.id):
        await send_force_sub_prompt(update, context)
        return

    if not user_terms_accepted(user.id):
        await send_terms_prompt(update, context)
        return

    await maybe_confirm_referral_and_notify(context.bot, user.id, user.first_name or "")

    if command in ("balance", "profile"):
        conn = get_db()
        ref_count = conn.execute(
            "SELECT COUNT(*) FROM users WHERE referred_by = ? AND COALESCE(referral_confirmed, 0) = 1",
            (user.id,),
        ).fetchone()[0]
        conn.close()
        tier = vip_tier(float(db_user["total_spent"]))
        rw = get_reward_row(user.id)
        role = "Manager" if is_admin(user.id) else (tier.get("name") or "Member")
        points = int(rw.get("streak") or 0)
        bal = float(db_user["balance"] or 0)
        spent = float(db_user["total_spent"] or 0)
        orders = int(db_user["total_orders"] or 0)
        bal_txt = f"{CURRENCY_SYMBOL}{bal:,.2f}"
        spent_txt = f"{CURRENCY_SYMBOL}{spent:,.2f}"
        msg = (
            f"👤 <b>PROFILE</b>\n\n"
            f"<b>ID</b>  <code>{user.id}</code>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"<b>Wallet Balance</b>  ›  <b>{bal_txt}</b>\n\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"<b>Total Orders</b>  ›  <b>{orders}</b>\n"
            f"<b>Total Spent</b>  ›  <b>{spent_txt}</b>\n\n"
            f"━━━━━━━━━━━━━━━━━━━━"
        )
        kb = InlineKeyboardMarkup([
            [btn("💰 Recharge", "dep", style="success"), btn("📦 My Orders", "orders", style="primary")],
            [btn("🏠 Home", "menu", style="primary")],
        ])
        await update.message.reply_text(msg, parse_mode=ParseMode.HTML, reply_markup=kb)
        return

    if command == "addfund":
        await update.message.reply_text(
            f"{divider()}\n💳 <b>ADD FUNDS</b>\n{divider()}\n\n"
            f"💰 <b>Your Balance:</b> <b>{fmt_price(db_user['balance'])}</b>\n"
            f"📌 <b>UPI ID:</b> <code>{upi_id()}</code>\n\n👇 <i>Select amount:</i>",
            parse_mode=ParseMode.HTML, reply_markup=deposit_kb())
        return

    if command == "buy":

        countries = await live_countries_for_shop()
        if not countries:
            await update.message.reply_text(
                f"{divider()}\n📦 <b>STOCK STATUS</b>\n{divider()}\n\n"
                f"🟥 <b>All items are OUT OF STOCK right now.</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [btn("🔄 Refresh", "shop", style="success")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return
        msg = (
            f"{divider()}\n"
            f"🛒 <b>AVAILABLE STOCK</b>\n"
            f"{divider()}\n\n"
            f"🥏 <b>Phish</b> — phishing, No spam,\n"
            f"‼️ <b>Spam</b> — spam account, safe log in\n"
            f"🌟 <b>Good</b> — spam free, no any restriction\n\n"
            f"⚡ <i>Instant delivery • Auto OTP • 2FA included</i>\n"
            f"👇 <i>Select a country:</i>"
        )
        await update.message.reply_text(
            msg, parse_mode=ParseMode.HTML, reply_markup=products_kb(countries, 1)
        )
        return

    if command == "bal":

        if not is_admin(user.id):
            await update.message.reply_text("❌ <b>Admins only!</b>", parse_mode=ParseMode.HTML)
            return
        if not update.effective_chat or update.effective_chat.type not in ("group", "supergroup"):
            await update.message.reply_text("ℹ️ <b>/bal</b> is for checking a user's balance by replying to their group message.", parse_mode=ParseMode.HTML)
            return
        replied = update.message.reply_to_message
        target = replied.from_user if replied else None
        target_id = getattr(target, "id", None) if target else None
        if not target_id:
            await update.message.reply_text(
                "❌ Reply to the user's message and send <code>/bal</code>.",
                parse_mode=ParseMode.HTML,
            )
            return
        target_row = get_or_create_user(
            target_id,
            getattr(target, "username", "") or "",
            getattr(target, "first_name", "") or "User",
        )
        debt = get_user_debt(target_id)
        username = f"@{html.escape(target.username)}" if getattr(target, "username", None) else "—"
        await update.message.reply_text(
            f"{divider()}\n💰 <b>USER BALANCE</b>\n{divider()}\n\n"
            f"👤 <b>Name:</b> {html.escape(target.first_name or 'User')}\n"
            f"📛 <b>Username:</b> {username}\n"
            f"🆔 <b>User ID:</b> <code>{target_id}</code>\n\n"
            f"💳 <b>Balance:</b> <b>{fmt_price(target_row['balance'])}</b>\n"
            f"🧾 <b>Udhar:</b> <b>{fmt_price(debt)}</b>",
            parse_mode=ParseMode.HTML,
        )
        return

    if command == "orders":
        await update.message.reply_text(
            f"{divider()}\n📦 <b>MY ORDERS</b>\n{divider()}\n\n👇 View your recent orders below.",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([[btn("📦 View Orders", "orders", style="primary")], [btn("🏠 Home", "menu", style="primary")]]))
        return

    if command == "support":
        await update.message.reply_text(support_message(), parse_mode=ParseMode.HTML, reply_markup=support_info_kb())
        return

    if command == "admin":
        if not is_admin(user.id):
            await update.message.reply_text("❌ <b>Admins only!</b>", parse_mode=ParseMode.HTML)
            return
        await update.message.reply_text(
            f"{divider()}\n👑 <b>ADMIN CONTROL PANEL</b>\n{divider()}\n\nSelect an option below:",
            parse_mode=ParseMode.HTML, reply_markup=admin_kb())
        return

    if command == "help":
        await update.message.reply_text(
            "<b>📚 COMMANDS</b>\n\n/start — Open bot\n/buy — Browse accounts\n/profile — My profile & balance\n/balance — My profile & balance\n/bal — Admin: check replied user's balance\n/addfund — Add funds\n/orders — My orders\n/support — Support & Terms\n/terms — Terms of service\n/admin — Admin panel",
            parse_mode=ParseMode.HTML, reply_markup=main_menu_kb(user.id))
        return

    if command == "terms":
        await update.message.reply_text(
            TERMS_TEXT,
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [btn("🛒 Browse Accounts", "shop", style="success")],
                [btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        return

    if command == "cancel":
        clear_acc_flow(context)
        await update.message.reply_text(
            "🚫 <b>Cancelled.</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=main_menu_kb(user.id),
        )
        return

    await update.message.reply_text("❓ <b>Unknown command.</b> Use /start or /help.", parse_mode=ParseMode.HTML, reply_markup=main_menu_kb(user.id))

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = update.effective_user
    register_owner_username(user)
    data = query.data or ""

    await safe_answer_callback(query)

    chat = update.effective_chat
    chat_type = str(getattr(chat, "type", "") or "").lower() if chat else ""

    if chat_type != "private":
        allow_public = {
            "fscheck", "terms_agree", "terms_show", "terms", "noop",
        }
        if data not in allow_public and not data.startswith("fsch_"):
            try:
                bot_info = await context.bot.get_me()
                uname = bot_info.username or "bot"
                await safe_answer_callback(
                    query,
                    f"Open bot in private: t.me/{uname}",
                    show_alert=True,
                )
            except Exception:
                pass
            return

    _LEAVE_MAIN = {
        "shop", "orders", "prof", "dep", "refer", "reseller", "support", "terms", "adm",
    }
    if data in _LEAVE_MAIN:
        chat_id = query.message.chat_id if query.message else user.id
        await _delete_menu_video(context, chat_id)

    if data not in ("fscheck", "terms_agree", "terms_show") and not await check_force_sub(context.bot, user.id):
        await send_force_sub_prompt(update, context)
        return
    if (
        not is_admin(user.id)
        and data not in ("fscheck", "terms_agree", "terms_show", "terms")
        and not user_terms_accepted(user.id)
    ):
        await send_terms_prompt(update, context)
        return

    db_user = get_or_create_user(user.id, user.username, user.first_name)

    if data != "fscheck":
        await maybe_confirm_referral_and_notify(context.bot, user.id, user.first_name or "")

    if db_user["is_banned"] and not is_admin(user.id):
        await safe_answer_callback(query, "🚫 You are banned from this store!", show_alert=True)
        return

    if maintenance_on() and not is_admin(user.id):
        await safe_edit_or_reply(
            query,
            f"{divider()}\n🔧 <b>MAINTENANCE MODE</b>\n{divider()}\n\n"
            f"{html.escape(store_name())} is under maintenance. ⏰ Check back soon!",
            back_home_kb(),
        )
        return

    if data.startswith("otp_refresh_"):
        phone = data[len("otp_refresh_"):].strip()
        latest = _latest_otps.get((user.id, phone))

        if not latest and phone:
            try:
                conn = get_db()
                rows = conn.execute(
                    "SELECT delivered_data FROM orders WHERE user_id = ? "
                    "ORDER BY created_at DESC LIMIT 15",
                    (user.id,),
                ).fetchall()
                conn.close()
                for r in rows or []:
                    try:
                        obj = json.loads(r[0] or "{}")
                    except Exception:
                        continue
                    if not isinstance(obj, dict):
                        continue
                    p = str(obj.get("phone") or obj.get("number") or "").strip()
                    if p and p != phone and p.lstrip("+") != phone.lstrip("+"):
                        continue
                    otp_val = str(obj.get("otp") or obj.get("code") or "").strip()
                    if otp_val:
                        latest = {
                            "otp": otp_val,
                            "two_fa": str(obj.get("twofa") or obj.get("password") or ""),
                            "attempt": 1,
                        }
                        break
            except Exception as e:
                logger.debug("otp_refresh db fallback: %s", type(e).__name__)

        if not latest:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n⏳ <b>NO OTP YET</b>\n{divider()}\n\n"
                f"📱 <b>Phone:</b> <code>{html.escape(phone)}</code>\n\n"
                f"Open Telegram and request the login code for this number.\n"
                f"When the code arrives it is auto-forwarded here.\n"
                f"Then tap <b>Refresh OTP</b>.",
                InlineKeyboardMarkup([
                    [btn("♻️ Refresh OTP", f"otp_refresh_{phone}", style="primary")],
                    [btn("📦 My Orders", "orders", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        otp = str(latest.get("otp", ""))
        attempt = latest.get("attempt", 1)
        two_fa = latest.get("two_fa", "")

        twofa_line = (
            f"🔐 <b>2FA:</b> <code>{html.escape(str(two_fa))}</code>\n"
            if two_fa else ""
        )

        refresh_msg = (
            f"{divider()}\n"
            f"🔑 <b>Login OTP Received</b>\n"
            f"{divider()}\n\n"
            f"📱 <b>Phone:</b> <code>{html.escape(phone)}</code>\n"
            f"🔐 <b>OTP Code:</b> <code>{html.escape(otp)}</code>\n"
            f"{twofa_line}\n"
            f"📊 <b>Attempt:</b> {attempt}/2\n\n"
            f"<i>Latest OTP received for this account.</i>"
        )

        otp_keyboard = InlineKeyboardMarkup([[
            btn("Refresh OTP ♻️", f"otp_refresh_{phone}", style="primary"),
            btn("Done ✅", "otp_done", style="success"),
        ]])
        await safe_edit_or_reply(query, refresh_msg, otp_keyboard)
        return

    if data == "otp_done":
        clear_acc_flow(context)
        db_user = get_or_create_user(user.id)
        await safe_edit_or_reply(
            query,
            await build_welcome_text(db_user, user),
            main_menu_kb(user.id),
        )
        return

    if data == "noop":
        await safe_answer_callback(query, "ℹ️ Out of stock — check other countries!", show_alert=True)
        return

    if data == "menu":
        clear_acc_flow(context)
        db_user = get_or_create_user(user.id)
        chat_id = query.message.chat_id if query.message else user.id
        try:
            await query.message.delete()
        except Exception:
            pass
        await send_main_menu(context.bot, chat_id, db_user, user, context=context, query=query)
        return

    if data == "wishlist":
        await safe_edit_or_reply(
            query,
            f"{divider()}\n♡ <b>WISHLIST</b>\n{divider()}\n\n"
            f"<i>Save countries you want alerts for from stock alerts.\n"
            f"Coming features will live here.</i>",
            InlineKeyboardMarkup([
                [btn("🔔 Stock Alerts", "stock_alerts", style="primary")],
                [btn("« Profile", "prof", style="primary")],
                [btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        return

    if data == "language":
        await safe_edit_or_reply(
            query,
            f"{divider()}\n🌐 <b>LANGUAGE</b>\n{divider()}\n\n"
            f"Current: <b>English</b>\n\n"
            f"<i>More languages coming soon.</i>",
            InlineKeyboardMarkup([
                [btn("🇬🇧 English ✓", "noop", style="success")],
                [btn("« Profile", "prof", style="primary")],
                [btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        return

    if data == "terms":
        await safe_edit_or_reply(
            query,
            TERMS_TEXT,
            InlineKeyboardMarkup([
                [btn("🛒 Browse Accounts", "shop", style="success")],
                [btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        return

    if data == "fscheck":
        if await check_force_sub(context.bot, user.id):
            await maybe_confirm_referral_and_notify(context.bot, user.id, user.first_name or "")
            if not user_terms_accepted(user.id):
                await send_terms_prompt(update, context)
            else:
                await safe_edit_or_reply(query, await build_welcome_text(db_user, user), main_menu_kb(user.id))
        else:
            missing = []
            for ch in get_force_channels():
                ok = await _member_ok(context.bot, int(ch["id"]), user.id, private=bool(ch.get("private")))
                if not ok:
                    missing.append(str(ch.get("title") or ch.get("id")))
            tip = ", ".join(missing[:4]) if missing else "required channel(s)"
            await safe_answer_callback(
                query,
                f"❌ Pending: {tip}",
                show_alert=True,
            )
            await send_force_sub_prompt(update, context)
        return

    if data == "terms_show" or data == "terms":
        await safe_edit_or_reply(query, TERMS_TEXT, terms_agree_kb() if not user_terms_accepted(user.id) else back_home_kb("menu"))
        return

    if data == "terms_agree":
        set_terms_accepted(user.id)
        await maybe_confirm_referral_and_notify(context.bot, user.id, user.first_name or "")
        await safe_answer_callback(query, "✅ Terms accepted")
        chat_id = query.message.chat_id if query.message else user.id
        try:
            await query.message.delete()
        except Exception:
            pass
        await send_main_menu(context.bot, chat_id, db_user, user, context=context, query=query)
        return

    if data == "shop" or data.startswith("shoppg_"):
        page = 1
        if data.startswith("shoppg_"):
            try:
                page = int(data.split("_")[1])
            except Exception:
                page = 1
        countries = await live_countries_for_shop()
        if not countries:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📦 <b>STOCK STATUS</b>\n{divider()}\n\n"
                f"🟥 <b>All items are OUT OF STOCK right now.</b>\n\n"
                f"🔔 <i>New stock drops are announced in our channel — "
                f"join @{channel_username()} so you don't miss it!</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh", "shop", style="success")],
                    [btn("📢 Channel", url=f"https://t.me/{channel_username()}", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ])
            )
            return

        msg = (
    f"{divider()}\n"
    f"🛒 <b>AVAILABLE STOCK</b>\n"
    f"{divider()}\n\n"

    f"📍 <b>Phish</b> — phishing, spam unknown,\n"
    f"‼️ <b>Spam</b> — spam account, safe log in\n"
    f"💎 <b>Good</b> — spam free, no any restriction\n\n"
    f"⚡ <i>Instant delivery • Auto OTP • 2FA included</i>\n"
    f"♾ <i>Buy at your own risk. No refunds:</i>"
                )

        source_keyboard = InlineKeyboardMarkup([
            [btn("📋 Phishing Accounts", "capi_cat_phishing", style="success")],
            [btn("⭕ Autoreg Accounts", "capi_cat_autoreg", style="primary")],
            [btn("⭐ Premium Accounts", "capi_cat_premium", style="success")],
            [btn("← Back to Menu", "menu", style="primary")],
        ])
        source_msg = (
            f"{divider()}\n"
            f"🧠 <b>WHICH ACCOUNT?</b>\n"
            f"{divider()}\n\n"
            f"📋 <b>Phishing</b> — <i>sasta, spam unknown.</i>\n"
            f"<i>Bulk / automation ke liye best value.</i>\n\n"
            f"⭕ <b>Autoreg</b> — <i>fresh registered.</i>\n"
            f"<i>Balanced price, sabse zyada stock.</i>\n\n"
            f"⭐ <b>Premium</b> — <i>spam-free non-spam</i>\n"
            f"<i>Sabse clean account, price zyada.</i>\n\n"
            f"<i>🚨 No refunds • buy at your own risk</i>"
        )
        await safe_edit_or_reply(query, source_msg, source_keyboard)
        return

    if data == "server_accounts":

        await safe_answer_callback(query)
        cat = "phishing"
        context.user_data["capi_cat"] = cat
        context.user_data["capi_filters"] = {}
        context.user_data["capi_sort"] = "asc"
        await safe_edit_or_reply(
            query,
            f"{divider()}\n🎣 <b>Phishing TG Accounts</b>\n{divider()}\n\n🔸 Loading stock…",
            InlineKeyboardMarkup([[btn("← Back", "shop", style="primary")]]),
        )
        listing = await cheap_countries()
        countries = listing.get("countries") or [] if listing.get("ok") else []
        context.user_data["capi_countries"] = countries
        mins = await cheap_country_min_prices(cat, {}, countries)
        prices = mins.get("prices") or {}
        if not prices:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🎣 <b>Phishing TG Accounts</b>\n{divider()}\n\n"
                f"🟥 <b>No stock right now.</b>",
                InlineKeyboardMarkup([
                    [btn("⚙ Filters", "capi_filt_phishing_any_any_any_0", style="primary")],
                    [btn("🔄 Retry", "capi_cat_phishing", style="success")],
                    [btn("← Back", "shop", style="primary")],
                ]),
            )
            return
        msg, kb = build_capi_catalog_kb(countries, prices, cat, page=1, filters={}, sort="asc")
        await safe_edit_or_reply(query, msg, kb)
        return

    if data == "whatsapp_accounts":
        await safe_answer_callback(query)
        await safe_edit_or_reply(
            query,
            f"{divider()}\n💬 <b>WhatsApp Accounts</b>\n{divider()}\n\n"
            f"❌ <b>Disabled.</b> Only <b>Cheap</b> stock is available.\n\n"
            f"Use Shop → Phishing / Autoreg / Premium.",
            InlineKeyboardMarkup([[btn("← Back to Shop", "shop", style="primary")]]),
        )
        return

    if data == "wp_noop":
        await safe_answer_callback(query)
        return

    if data == "wp_agree" or data.startswith("wp_page_"):
        await safe_answer_callback(query)
        page = 1
        if data.startswith("wp_page_"):
            try:
                page = int(data.split("_")[-1])
            except (TypeError, ValueError):
                page = 1
        if not _wp_cache_get("wp_countries_merged"):
            try:
                await safe_edit_or_reply(
                    query,
                    f"{divider()}\n💬 <b>Loading…</b>\n{divider()}",
                    InlineKeyboardMarkup([[btn("← Back", "whatsapp_accounts", style="primary")]]),
                )
            except Exception:
                pass
        listing = await wp_available_countries_merged()
        if not listing.get("ok"):
            await safe_edit_or_reply(
                query,
                f"❌ <b>Could not load WhatsApp stock</b>\n\n"
                f"<i>{html.escape(str(listing.get('error') or 'API error'))}</i>\n\n"
                f"<i>Supplier API is temporarily offline — not a bot error.</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Retry", "wp_agree", style="success")],
                    [btn("← Back", "whatsapp_accounts", style="primary")],
                ]),
            )
            return
        countries = listing.get("countries") or []
        context.user_data["wp_countries"] = countries
        context.user_data["wp_server"] = "merged"
        msg, kb = build_wp_countries_kb(countries, page=page)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("wp_c_"):

        rest = data[len("wp_c_"):].strip()
        parts = rest.split("_", 1)
        if len(parts) == 2 and parts[0] in ("1", "2", "s3"):
            srv = parts[0]
            code = parts[1].strip()
        else:
            code = rest.strip()
            srv = None
        await safe_answer_callback(query)
        info = None
        for c in (context.user_data.get("wp_countries") or []):
            if str(c.get("code") or "").lower() == code.lower():
                info = c
                break
            if str(c.get("iso") or "").upper() == code.upper():
                info = c
                break
        if srv is None:
            srv = str((info or {}).get("server") or "1")
        if str(srv) in ("merged", "s3", "vth", "vnh"):
            srv = "1"

        if str(srv) in ("s3", "vth"):
            await safe_edit_or_reply(
                query,
                "❌ This stock source is disabled.\n\nOnly VNH WhatsApp numbers are available.",
                InlineKeyboardMarkup([[btn("« Countries", "wp_agree", style="primary")]]),
            )
            return

        if False:
            country_id = str((info or {}).get("code") or code)
            service = (info or {}).get("service")
            offer = await qc_s3_wa_cheapest_offer(country_id, service=service)
            if not offer.get("ok"):
                await safe_edit_or_reply(
                    query,
                    f"❌ <b>Price unavailable</b>\n\n"
                    f"<i>{html.escape(str(offer.get('error') or 'Try another country'))}</i>",
                    InlineKeyboardMarkup([[btn("« Countries", "wp_agree", style="primary")]]),
                )
                return
            price = float(offer.get("price") or 0)
            qty = offer.get("stock")
            context.user_data["wp_s3_offer"] = {
                "country": country_id,
                "operator": offer.get("operator"),
                "service": offer.get("service"),
                "api_price": offer.get("api_price"),
                "price": price,
            }
        else:
            price_res = await wp_get_price(code.lower(), server=srv)
            if not price_res.get("ok"):
                await safe_edit_or_reply(
                    query,
                    f"❌ <b>Price unavailable</b>\n\n"
                    f"<i>{html.escape(str(price_res.get('error') or 'Try another country'))}</i>",
                    InlineKeyboardMarkup([[btn("« Countries", "wp_agree", style="primary")]]),
                )
                return
            price = float(price_res.get("price") or 0)
            srv = str(price_res.get("server") or srv)
            qty = (info or {}).get("qty") or (info or {}).get("stock")
            if price_res.get("stock") is not None:
                try:
                    qty = int(price_res["stock"])
                except (TypeError, ValueError):
                    pass

        iso = str((info or {}).get("iso") or code).upper()
        if len(iso) > 2:
            iso = iso[:2]
        name = (info or {}).get("name") or server_country_name(iso) or iso
        flag = (info or {}).get("flag") or iso_flag(iso if len(iso) == 2 else "")
        db_user = get_or_create_user(user.id, user.username, user.first_name)
        bal = float(db_user.get("balance") or 0)
        can_buy = bal >= price and price > 0
        stock_line = f"📦 <b>Stock:</b> {qty}\n" if qty is not None else ""
        src_label = "VTH / Quick Codes S3" if srv == "s3" else "VNH"
        msg = (
            f"{divider()}\n"
            f"💬 <b>WHATSAPP — {html.escape(str(name))}</b>\n"
            f"{divider()}\n\n"
            f"{flag} <b>{html.escape(str(name))}</b> (<code>{html.escape(iso)}</code>)\n"
            f"💵 <b>Price:</b> {fmt_price(price)}\n"
            f"💼 <b>Your Balance:</b> {fmt_price(bal)}\n"
            f"{stock_line}"
            f"🌐 <b>Source:</b> {src_label}\n\n"
            f"• Fresh number (OTP login)\n"
            f"• OTP delivered in-bot after you request code on WhatsApp\n"
            f"• No refunds · success not guaranteed (WA security)\n"
        )
        if not can_buy and price > 0:
            msg += f"\n⚠️ <b>Need {fmt_price(price - bal)} more</b> to buy."
        kb_rows = []
        buy_code = str((info or {}).get("code") or code)
        if can_buy:
            kb_rows.append([btn(f"✅ Buy Now — {fmt_price(price)}", f"wp_buy_{srv}_{buy_code}", style="success")])
        else:
            kb_rows.append([btn("💳 Add Funds", "addfund", style="primary")])
        kb_rows.append([btn("« Countries", "wp_agree", style="primary")])
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb_rows))
        return

    if data.startswith("wp_buy_"):

        rest = data[len("wp_buy_"):].strip()
        parts = rest.split("_", 1)
        if len(parts) == 2 and parts[0] in ("1", "2", "s3"):
            srv = parts[0]
            code = parts[1].strip()
        else:
            code = rest.strip()
            srv = "1"
            for c in (context.user_data.get("wp_countries") or []):
                if str(c.get("code") or "").lower() == code.lower():
                    srv = str(c.get("server") or "1")
                    break
        await safe_answer_callback(query)

        info = None
        for c in (context.user_data.get("wp_countries") or []):
            if str(c.get("code") or "").lower() == code.lower():
                info = c
                break

        if str(srv) in ("s3", "vth"):
            await safe_edit_or_reply(
                query,
                "❌ This stock source is disabled.\n\nOnly VNH WhatsApp numbers are available.",
                InlineKeyboardMarkup([
                    [btn("« Countries", "wp_agree", style="primary")],
                    [btn("🏠 Main Menu", "menu", style="primary")],
                ]),
            )
            return

        if False:
            offer = context.user_data.get("wp_s3_offer") or {}
            country_id = str(offer.get("country") or (info or {}).get("code") or code)
            service = offer.get("service") or (info or {}).get("service")
            operator = offer.get("operator")
            if not operator:
                live = await qc_s3_wa_cheapest_offer(country_id, service=service)
                if not live.get("ok"):
                    await safe_answer_callback(query, str(live.get("error") or "API error"), show_alert=True)
                    return
                operator = live["operator"]
                service = live.get("service") or service
                price = float(live.get("price") or 0)
                api_price = float(live.get("api_price") or 0)
            else:
                price = float(offer.get("price") or (info or {}).get("price") or 0)
                api_price = float(offer.get("api_price") or 0)
                if price <= 0 and api_price > 0:
                    price = qc_s3_final_price(api_price)
            if price <= 0:
                await safe_answer_callback(query, "Invalid price from API.", show_alert=True)
                return
            db_user = get_or_create_user(user.id)
            bal = float(db_user["balance"] or 0)
            if bal < price:
                await safe_answer_callback(query, f"Insufficient balance. Need {fmt_price(price)}", show_alert=True)
                return
            iso = str((info or {}).get("iso") or "").upper()
            name = (info or {}).get("name") or server_country_name(iso) or iso or country_id
            flag = (info or {}).get("flag") or iso_flag(iso if len(iso) == 2 else "")
            new_bal = update_user_balance(user.id, -price)
            await safe_edit_or_reply(
                query,
                f"⏳ <b>Ordering WhatsApp number (VTH)…</b>\n\n{flag} {html.escape(str(name))}",
                InlineKeyboardMarkup([[btn("« Countries", "wp_agree", style="primary")]]),
            )
            order = await qc_s3_wa_buy(country_id, operator=operator, service=service)
            if not order.get("ok"):
                update_user_balance(user.id, price)
                await safe_edit_or_reply(
                    query,
                    f"❌ <b>Order failed</b>\n\n"
                    f"<i>{html.escape(str(order.get('error') or 'API error'))}</i>\n\n"
                    f"💰 Balance restored: {fmt_price(float(get_or_create_user(user.id)['balance']))}",
                    InlineKeyboardMarkup([
                        [btn("🔄 Try again", f"wp_c_s3_{country_id}", style="success")],
                        [btn("« Countries", "wp_agree", style="primary")],
                    ]),
                )
                return
            if order.get("price"):
                try:
                    live = float(order["price"])
                    if live > 0 and abs(live - price) > 0.01:
                        update_user_balance(user.id, price - live)
                        price = live
                        new_bal = float(get_or_create_user(user.id)["balance"])
                except (TypeError, ValueError):
                    pass
            number = order.get("number") or ""
            order_id = order.get("order_id") or ""
            oid = f"WA{secrets.token_hex(4).upper()}"
            delivered = {
                "type": "whatsapp",
                "server": "s3",
                "source": "qc_s3",
                "country_code": country_id,
                "country": name,
                "iso": iso,
                "number": number,
                "order_id": order_id,
                "operator": operator,
                "service": service,
            }
            conn = get_db()
            conn.execute(
                "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) VALUES (?,?,?,?,?)",
                (oid, user.id, 0, price, json.dumps(delivered, ensure_ascii=False)),
            )
            conn.execute(
                "UPDATE users SET total_spent = total_spent + ?, total_orders = total_orders + 1 WHERE user_id = ?",
                (price, user.id),
            )
            conn.commit()
            try:
                credit_referral_on_purchase(user.id, price)
            except Exception:
                pass
            conn.close()
            context.user_data[f"wp_oid_{oid}"] = order_id
            context.user_data[f"wp_srv_{oid}"] = "s3"
            num_line = f"📱 <b>Number:</b> <code>{html.escape(number)}</code>\n" if number else ""
            await safe_edit_or_reply(
                query,
                f"{divider()}\n✅ <b>WHATSAPP NUMBER DELIVERED</b>\n{divider()}\n\n"
                f"🧾 <b>Order:</b> <code>{oid}</code>\n"
                f"{flag} <b>{html.escape(str(name))}</b>\n"
                f"{num_line}"
                f"💰 <b>Paid:</b> {fmt_price(price)}\n"
                f"💳 <b>Balance:</b> {fmt_price(new_bal)}\n"
                f"🌐 <b>Source:</b> VTH / S3\n\n"
                f"📲 Open WhatsApp → enter this number → request the code,\n"
                f"then tap <b>Get OTP</b> below.\n\n"
                f"⚠️ <i>Success not guaranteed. No refunds. Save details now.</i>",
                InlineKeyboardMarkup([
                    [btn("📲 Get OTP Code", f"wp_otp_{oid}", style="success")],
                    [btn("❌ Cancel Order", f"wp_cancel_{oid}", style="danger")],
                    [btn("📦 My Orders", "orders", style="primary")],
                    [btn("💬 Buy another", "wp_agree", style="primary")],
                ]),
            )
            return

        price_res = await wp_get_price(code.lower(), server=srv)
        if not price_res.get("ok"):
            await safe_answer_callback(query, str(price_res.get("error") or "API error"), show_alert=True)
            return
        price = float(price_res.get("price") or 0)
        if price <= 0:
            await safe_answer_callback(query, "Invalid price from API.", show_alert=True)
            return
        if str(srv) not in ("1", "2"):
            srv = "1"
        db_user = get_or_create_user(user.id)
        bal = float(db_user["balance"] or 0)
        if bal < price:
            await safe_answer_callback(query, f"Insufficient balance. Need {fmt_price(price)}", show_alert=True)
            return
        iso = str((info or {}).get("iso") or code).upper()
        name = (info or {}).get("name") or server_country_name(iso) or iso
        flag = (info or {}).get("flag") or iso_flag(iso if len(iso) == 2 else "")
        new_bal = update_user_balance(user.id, -price)
        await safe_edit_or_reply(
            query,
            f"⏳ <b>Ordering WhatsApp number…</b>\n\n{flag} {html.escape(str(name))}",
            InlineKeyboardMarkup([[btn("« Countries", "wp_agree", style="primary")]]),
        )
        order = await wp_place_order(code.lower(), server=srv)
        if not order.get("ok"):
            update_user_balance(user.id, price)
            await safe_edit_or_reply(
                query,
                f"❌ <b>Order failed</b>\n\n"
                f"<i>{html.escape(str(order.get('error') or 'API error'))}</i>\n\n"
                f"💰 Balance restored: {fmt_price(float(get_or_create_user(user.id)['balance']))}\n\n"
                f"<i>WhatsApp security often blocks numbers — try another country or retry.</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Try again", f"wp_c_{srv}_{code}", style="success")],
                    [btn("« Countries", "wp_agree", style="primary")],
                ]),
            )
            return
        number = order.get("number") or ""
        order_id = order.get("order_id") or ""
        srv = order.get("server") or srv
        oid = f"WP{secrets.token_hex(4).upper()}"
        delivered = {
            "type": "whatsapp",
            "server": srv,
            "country_code": code,
            "country": iso,
            "name": name,
            "number": number,
            "order_id": order_id,
            "price_usd": order.get("price_usd"),
        }
        conn = get_db()
        conn.execute(
            "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) VALUES (?,?,?,?,?)",
            (oid, user.id, 0, price, json.dumps(delivered, ensure_ascii=False)),
        )
        conn.execute(
            "UPDATE users SET total_spent = total_spent + ?, total_orders = total_orders + 1 WHERE user_id = ?",
            (price, user.id),
        )
        conn.commit()
        try:
            credit_referral_on_purchase(user.id, price)
        except Exception:
            pass
        conn.close()
        context.user_data[f"wp_oid_{oid}"] = order_id
        context.user_data[f"wp_srv_{oid}"] = srv
        num_line = f"📱 <b>Number:</b> <code>{html.escape(number)}</code>\n" if number else ""
        await safe_edit_or_reply(
            query,
            f"{divider()}\n✅ <b>WHATSAPP NUMBER DELIVERED</b>\n{divider()}\n\n"
            f"🧾 <b>Order:</b> <code>{oid}</code>\n"
            f"{flag} <b>{html.escape(str(name))}</b>\n"
            f"{num_line}"
            f"💰 <b>Paid:</b> {fmt_price(price)}\n"
            f"💳 <b>Balance:</b> {fmt_price(new_bal)}\n\n"
            f"📲 Open WhatsApp → enter this number → request the code,\n"
            f"then tap <b>Get OTP</b> below.\n\n"
            f"⚠️ <i>Success not guaranteed. No refunds. Save details now.</i>",
            InlineKeyboardMarkup([
                [btn("🔄 Check OTP Again", f"wp_otp_{oid}", style="primary")],
                [btn("❌ Cancel Number", f"wp_cancel_{oid}", style="danger")],
                [btn("🏠 Main Menu", "menu", style="primary")],
            ]),
        )
        await log_event(
            "purchase",
            f"💬 <b>WhatsApp Number Sold</b>\n\n"
            f"👤 <b>User:</b> <code>{user.id}</code> {html.escape(user.first_name or '')}\n"
            f"🌍 <b>Country:</b> {html.escape(str(name))} ({html.escape(code)})\n"
            f"📱 <b>Number:</b> <code>{html.escape(number or '—')}</code>\n"
            f"🆔 <b>API order:</b> <code>{html.escape(order_id or '—')}</code>\n"
            f"💵 <b>Amount:</b> {fmt_price(price)}",
        )
        return

    if data.startswith("wp_otp_"):
        oid = data[len("wp_otp_"):].strip()
        await safe_answer_callback(query, "⏳ Checking OTP…")

        try:
            await query.edit_message_text(
                _premiumize_text(
                    f"⏳ <b>Checking OTP status, please wait…</b>"
                ),
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [btn("🔄 Check OTP Again", f"wp_otp_{oid}", style="primary")],
                    [btn("❌ Cancel Number", f"wp_cancel_{oid}", style="danger")],
                    [btn("🏠 Main Menu", "menu", style="primary")],
                ]),
            )
        except Exception:
            pass

        api_oid = context.user_data.get(f"wp_oid_{oid}") or ""
        srv = context.user_data.get(f"wp_srv_{oid}") or WP_PREFER_SERVER
        number = ""
        if not api_oid:
            try:
                conn = get_db()
                row = conn.execute(
                    "SELECT delivered_data FROM orders WHERE order_id=? AND user_id=?",
                    (oid, user.id),
                ).fetchone()
                conn.close()
                if row:
                    obj = json.loads(row[0] or "{}")
                    api_oid = str(obj.get("order_id") or "")
                    srv = str(obj.get("server") or srv)
                    number = str(obj.get("number") or "")
                    context.user_data[f"wp_oid_{oid}"] = api_oid
                    context.user_data[f"wp_srv_{oid}"] = srv
            except Exception:
                pass
        if not api_oid:
            await safe_edit_or_reply(
                query,
                "❌ Order session not found. Check <b>My Orders</b>.",
                InlineKeyboardMarkup([
                    [btn("📦 My Orders", "orders", style="primary")],
                    [btn("🏠 Main Menu", "menu", style="primary")],
                ]),
            )
            return

        if str(srv) == "s3":
            res = {"ok": False, "pending": True, "error": "OTP not received yet. Please wait and try again."}
        else:
            res = await wp_get_status(api_oid, server=srv or "1")
            if res.get("server"):
                context.user_data[f"wp_srv_{oid}"] = str(res["server"])

        otp_kb = InlineKeyboardMarkup([
            [btn("🔄 Check OTP Again", f"wp_otp_{oid}", style="primary")],
            [btn("❌ Cancel Number", f"wp_cancel_{oid}", style="danger")],
            [btn("🏠 Main Menu", "menu", style="primary")],
        ])

        if res.get("ok") and (res.get("code") or "").strip():
            code_txt = str(res.get("code") or "").strip()
            num_line = f"📱 <b>Number:</b> <code>{html.escape(number)}</code>\n" if number else ""
            await safe_edit_or_reply(
                query,
                f"✅ <b>OTP Received!</b>\n\n"
                f"{num_line}"
                f"🔑 <b>OTP Code:</b> <code>{html.escape(code_txt)}</code>\n\n"
                f"✅ <b>Your WhatsApp activation is complete!</b>",
                InlineKeyboardMarkup([
                    [btn("🔄 Check OTP Again", f"wp_otp_{oid}", style="primary")],
                    [btn("🏠 Main Menu", "menu", style="primary")],
                ]),
            )
        elif res.get("cancelled"):
            await safe_edit_or_reply(
                query,
                f"❌ <b>Order cancelled</b>\n\n"
                f"<i>{html.escape(str(res.get('error') or 'Cancelled'))}</i>",
                InlineKeyboardMarkup([
                    [btn("💬 Buy another", "wp_agree", style="primary")],
                    [btn("🏠 Main Menu", "menu", style="primary")],
                ]),
            )
        else:
            err = str(res.get("error") or "OTP not received yet. Please wait and try again.")
            pending = bool(res.get("pending")) or _wp_is_pending_message(err)
            low_err = err.lower()
            if (
                pending
                or "not found" in low_err
                or "wait" in low_err
                or "pending" in low_err
                or "status" in low_err
                or "complet" in low_err
                or not err.strip()
            ):
                err = "OTP not received yet. Please wait and try again."
            await safe_edit_or_reply(
                query,
                f"⏳ <b>{html.escape(err)}</b>",
                otp_kb,
            )
        return

    if data.startswith("wp_cancel_"):
        oid = data[len("wp_cancel_"):].strip()
        await safe_answer_callback(query, "⏳ Cancelling…")
        try:
            await query.edit_message_text(
                _premiumize_text("⏳ <b>Cancelling number, please wait…</b>"),
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass

        api_oid = context.user_data.get(f"wp_oid_{oid}") or ""
        srv = context.user_data.get(f"wp_srv_{oid}") or WP_PREFER_SERVER
        order_amount = None
        already_refunded = False
        if not api_oid or order_amount is None:
            try:
                conn = get_db()
                row = conn.execute(
                    "SELECT amount, delivered_data FROM orders WHERE order_id=? AND user_id=?",
                    (oid, user.id),
                ).fetchone()
                conn.close()
                if row:
                    try:
                        order_amount = float(row[0] or 0)
                    except (TypeError, ValueError):
                        order_amount = 0.0
                    obj = {}
                    try:
                        obj = json.loads(row[1] or "{}") if row[1] else {}
                    except Exception:
                        obj = {}
                    if not api_oid:
                        api_oid = str(obj.get("order_id") or "")
                    srv = str(obj.get("server") or srv)
                    if obj.get("refunded") is True or str(obj.get("status") or "").lower() == "refunded":
                        already_refunded = True
            except Exception:
                pass
        if already_refunded:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n✅ <b>ALREADY REFUNDED</b>\n{divider()}\n\n"
                f"This order was already cancelled and credited back to your wallet.",
                InlineKeyboardMarkup([
                    [btn("💬 Buy another", "wp_agree", style="success")],
                    [btn("🏠 Main Menu", "menu", style="primary")],
                ]),
            )
            return
        if not api_oid:
            await safe_edit_or_reply(
                query,
                "❌ Order not found.",
                InlineKeyboardMarkup([[btn("🏠 Main Menu", "menu", style="primary")]]),
            )
            return

        if str(srv) == "s3":
            res = {
                "ok": False,
                "error": "This order uses a retired stock source. Contact support or wait for auto-refund.",
            }
        else:
            res = await wp_cancel_order(api_oid, server=srv)

        if res.get("ok") or (isinstance(res.get("data"), dict) and res["data"].get("refunded")):
            msg = str((res.get("data") or {}).get("message") or res.get("error") or "Order cancelled.")
            ref = refund_order_to_user(
                local_order_id=oid,
                user_id=user.id,
                provider_order_id=api_oid,
                amount=order_amount,
                reason="whatsapp_cancel",
            )
            if ref.get("ok") and ref.get("refunded") and not ref.get("already"):
                bal_line = (
                    f"💰 <b>Refunded:</b> {fmt_price(ref.get('amount') or 0)}\n"
                    f"💳 <b>New balance:</b> {fmt_price(ref.get('balance') or 0)}\n\n"
                )
                title = "ORDER CANCELLED · REFUNDED"
                try:
                    await log_event(
                        "purchase",
                        f"♻️ <b>WhatsApp Cancel → Refund</b>\n\n"
                        f"👤 <b>User:</b> <code>{user.id}</code>\n"
                        f"🧾 <b>Order:</b> <code>{html.escape(oid)}</code>\n"
                        f"💵 <b>Refund:</b> {fmt_price(ref.get('amount') or 0)}",
                    )
                except Exception:
                    pass
            elif ref.get("already"):
                bal_line = "💰 <i>Wallet was already credited for this order.</i>\n\n"
                title = "ORDER CANCELLED · ALREADY REFUNDED"
            else:
                bal_line = (
                    "⚠️ <b>Supplier cancelled, but auto-refund failed.</b>\n"
                    "Contact support with your order ID — we will credit manually.\n\n"
                )
                title = "ORDER CANCELLED"
                logger.error("WP cancel ok but refund failed oid=%s ref=%s", oid, ref)
            await safe_edit_or_reply(
                query,
                f"{divider()}\n✅ <b>{title}</b>\n{divider()}\n\n"
                f"{bal_line}"
                f"<i>{html.escape(msg)}</i>",
                InlineKeyboardMarkup([
                    [btn("💬 Buy another", "wp_agree", style="success")],
                    [btn("🏠 Main Menu", "menu", style="primary")],
                ]),
            )
        else:

            api_err = str(
                res.get("error")
                or (res.get("data") or {}).get("message")
                or (res.get("data") or {}).get("error")
                or "Cancel failed on supplier side."
            )
            await safe_edit_or_reply(
                query,
                f"{divider()}\n⚠️ <b>CANCEL NOT CONFIRMED</b>\n{divider()}\n\n"
                f"❌ <b>API error:</b>\n<code>{html.escape(api_err[:400])}</code>\n\n"
                f"⏳ <b>Agar supplier side pe cancel nahi hui,</b> "
                f"to <b>30 minutes</b> ke andar automatic refund aapke wallet mein aa jayega.\n\n"
                f"🧾 Order: <code>{html.escape(oid)}</code>\n"
                f"🆔 API: <code>{html.escape(str(api_oid))}</code>\n\n"
                f"<i>Aap phir se Cancel try kar sakte ho, ya wait karke Check OTP karo.</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Try Cancel Again", f"wp_cancel_{oid}", style="danger")],
                    [btn("🔄 Check OTP Again", f"wp_otp_{oid}", style="primary")],
                    [btn("🏠 Main Menu", "menu", style="primary")],
                ]),
            )
        return

    if data.startswith("srv_q_"):

        await safe_answer_callback(query)
        if not (HEARTTG_API_BASE and HEARTTG_API_KEY):
            await safe_edit_or_reply(
                query,
                (
                    "❌ <b>Heart TG not configured</b>\n\n"
                    "Set <code>HEARTTG_API_BASE</code> and <code>HEARTTG_API_KEY</code> "
                    "in environment, then restart the bot."
                ),
                InlineKeyboardMarkup([[btn("← Shop", "shop", style="primary")]]),
            )
            return
        parts = data.split("_")
        quality = parts[2] if len(parts) > 2 else "cheap"
        page = 1
        if len(parts) > 3 and str(parts[3]).isdigit():
            page = int(parts[3])
        qtitle = "✓ Cheap Quality" if str(quality).startswith("cheap") else "✓✓ Good Quality"
        qkey = "cheap" if str(quality).startswith("cheap") else "good"

        warm = _hearttg_cache_get(f"quality_catalog_v3:{qkey}", ttl=180.0)
        if page <= 1 and not (warm and (warm.get("items") or [])):
            try:
                await safe_edit_or_reply(
                    query,
                    f"{divider()}\n{qtitle}\n{divider()}\n\n"
                    f"⏳ <b>Loading…</b>",
                    None,
                )
            except Exception:
                pass
        try:
            catalog = await load_quality_catalog(quality)
        except Exception as e:
            logger.error("srv_q catalog error: %s", e)
            await safe_edit_or_reply(
                query,
                f"{divider()}\n💎 <b>SERVER ACCOUNTS</b>\n{divider()}\n\n"
                f"❌ Could not load stock right now.\n"
                f"<i>Please try again in a moment.</i>",
                InlineKeyboardMarkup([[btn("Back", "server_accounts", style="primary")]]),
            )
            return
        items = catalog.get("items") or []
        def _priced(r):
            try:
                return float(r.get("price") or 0) > 0
            except (TypeError, ValueError):
                return False
        items = [r for r in items if _priced(r)]
        if not items:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n{qtitle}\n{divider()}\n\n"
                f"🟥 <b>No priced stock right now.</b>\n\n"
                f"🔔 <i>Try again in a few seconds.</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Retry", f"srv_q_{qkey}_1", style="success")],
                    [btn("Back", "server_accounts", style="primary")],
                ]),
            )
            return
        context.user_data["srv_quality"] = quality
        msg, kb = build_quality_catalog_kb(items, quality, page=page)
        await safe_edit_or_reply(query, msg, kb)

        if qkey == "cheap":
            try:
                async def _bg_more():
                    try:
                        s2 = await hearttg_server2_countries()
                        rows = []
                        for it in (s2.get("items") or []):
                            rows.append({
                                "source": "hearttg_s2",
                                "country": it.get("country"),
                                "iso": it.get("iso"),
                                "price": it.get("price"),
                                "key": it.get("key"),
                                "name": it.get("label"),
                                "flag": it.get("flag"),
                                "raw": it.get("raw") if isinstance(it.get("raw"), dict) else {},
                            })
                        await hearttg_server2_enrich_prices(rows, max_fetch=10, wait_retry=False)
                        _hearttg_cache.pop("quality_catalog_v3:cheap", None)
                    except Exception:
                        pass
                asyncio.create_task(_bg_more())
            except Exception:
                pass
        return

    if data.startswith("htg_i_"):
        item_key = data[len("htg_i_"):].strip()
        await safe_answer_callback(query)
        try:

            _hearttg_cache.pop("htg_stock_1", None)
            stock = await hearttg_stock(1)
            item = None
            for it in (stock.get("items") or []):
                if str(it.get("key") or "").strip() == item_key:
                    item = it
                    break
            if not item:
                await safe_edit_or_reply(
                    query,
                    "❌ <b>Item not found or out of stock.</b>\n\nTap Back and open the list again.",
                    InlineKeyboardMarkup([[btn("Back", "server_accounts", style="primary")]]),
                )
                return
            price = float(item.get("price") or 0)
            context.user_data["htg_last_price"] = price
            context.user_data["htg_last_key"] = item_key
            flag = item.get("flag") or "🌍"
            label_raw = str(item.get("label") or item_key)
            label = html.escape(label_raw)
            db_user = get_or_create_user(user.id, user.username, user.first_name)
            bal = float(db_user.get("balance") or 0)
            q = context.user_data.get("srv_quality") or item.get("quality") or "cheap"
            is_cheap = str(q).startswith("cheap") or str(item.get("quality") or "").startswith("cheap")
            back_cb = f"srv_q_{'cheap' if is_cheap else 'good'}_1"
            buy_rows = []
            if is_cheap:
                if bal >= price and price > 0:
                    buy_rows.append([btn(
                        f"➡️ Continue — {fmt_price(price)}",
                        f"htg_terms_{item_key}",
                        style="success",
                    )])
                else:
                    buy_rows.append([btn("💳 Add Funds", "addfund", style="success")])
                buy_rows.append([btn("« Back", back_cb, style="primary")])
                msg = (
                    f"{divider()}\n🛒 <b>ACCOUNT DETAILS</b>\n{divider()}\n\n"
                    f"{flag} <b>{label}</b>\n"
                    f"🖥 <b>Server:</b> Cheap Quality\n"
                    f"📦 <b>Stock:</b> {int(item.get('qty') or 0)}\n"
                    f"💰 <b>Price:</b> {fmt_price(price)}\n"
                    f"💳 <b>Your balance:</b> {fmt_price(bal)}\n\n"
                    f"⚡ Delivery: phone + OTP\n"
                    f"♾ <i>Cheap tier — no refunds.</i>"
                )
                if bal < price:
                    msg += f"\n\n⚠️ <b>Need {fmt_price(price - bal)} more</b> to buy."
            else:
                if bal >= price and price > 0:
                    buy_rows.append([btn(f"✅ BUY · {fmt_price(price)}", f"htg_buy_{item_key}", style="success")])
                else:
                    buy_rows.append([btn("💳 Add Funds", "addfund", style="success")])
                buy_rows.append([btn("« Back", back_cb, style="primary")])
                msg = (
                    f"{divider()}\n🛒 <b>CONFIRM PURCHASE</b>\n{divider()}\n\n"
                    f"{flag} <b>{label}</b>\n"
                    f"📦 <b>Stock:</b> {int(item.get('qty') or 0)}\n"
                    f"💰 <b>Price:</b> {fmt_price(price)}\n"
                    f"💳 <b>Your balance:</b> {fmt_price(bal)}\n\n"
                    f"⚡ Delivery: phone + OTP (when ready)\n"
                    f"♾ <i>No refunds on server accounts.</i>"
                )
                if bal < price:
                    msg += f"\n\n⚠️ <b>Need {fmt_price(price - bal)} more</b> to buy."
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(buy_rows))
        except Exception as e:
            logger.exception("htg_i_ failed for key=%s: %s", item_key, e)
            await safe_edit_or_reply(
                query,
                "❌ Could not open this item right now.\nPlease go Back and try again.",
                InlineKeyboardMarkup([[btn("Back", "server_accounts", style="primary")]]),
            )
        return

    if data.startswith("htg_terms_"):
        item_key = data[len("htg_terms_"):].strip()
        await safe_answer_callback(query)
        try:
            _hearttg_cache.pop("htg_stock_1", None)
            stock = await hearttg_stock(1)
            item = None
            for it in (stock.get("items") or []):
                if str(it.get("key") or "").strip() == item_key:
                    item = it
                    break
            if not item:
                item = {
                    "key": item_key,
                    "label": item_key,
                    "flag": "🌍",
                    "price": float(context.user_data.get("htg_last_price") or 0),
                    "qty": 0,
                }
            price = float(item.get("price") or context.user_data.get("htg_last_price") or 0)
            flag = item.get("flag") or "🌍"
            label_raw = str(item.get("label") or item_key)
            db_user = get_or_create_user(user.id, user.username, user.first_name)
            bal = float(db_user.get("balance") or 0)
            rows = []
            if bal >= price and price > 0:
                rows.append([btn(
                    f"✅ Accept & Buy — {fmt_price(price)}",
                    f"htg_buy_{item_key}",
                    style="success",
                )])
            else:
                rows.append([btn("💳 Add Funds", "addfund", style="success")])
            rows.append([btn("« Back", f"htg_i_{item_key}", style="primary")])
            msg = build_cheap_terms_msg(flag, label_raw, "Cheap Quality", price, fmt_price(bal))
            if bal < price and price > 0:
                msg += f"\n\n⚠️ <b>Need {fmt_price(price - bal)} more</b> to buy."
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(rows))
        except Exception as e:
            logger.exception("htg_terms_ failed: %s", e)
            await safe_edit_or_reply(
                query, "❌ Could not open terms.",
                InlineKeyboardMarkup([[btn("Back", "server_accounts", style="primary")]]),
            )
        return

    if data.startswith("htg_buy_"):
        item_key = data[len("htg_buy_"):].strip()
        await safe_answer_callback(query)
        if not item_key:
            await safe_edit_or_reply(
                query,
                "❌ Invalid item. Open the list again.",
                InlineKeyboardMarkup([[btn("Back", "server_accounts", style="primary")]]),
            )
            return

        lock_key = f"htg_buy_lock_{user.id}_{item_key}"
        if context.application.bot_data.get(lock_key):
            await safe_answer_callback(query, "⏳ Purchase already in progress…", show_alert=True)
            return
        context.application.bot_data[lock_key] = True

        try:
            _hearttg_cache.pop("htg_stock_1", None)
            stock = await hearttg_stock(1)
            item = None
            for it in (stock.get("items") or []):
                if str(it.get("key") or "").strip() == item_key:
                    item = it
                    break

            if not item:
                item = {
                    "key": item_key,
                    "label": item_key,
                    "flag": "🌍",
                    "price": float(context.user_data.get("htg_last_price") or 0),
                    "quality": context.user_data.get("srv_quality") or "cheap",
                    "qty": 0,
                }
                if item["price"] <= 0:
                    await safe_edit_or_reply(
                        query,
                        "❌ <b>Out of stock or price unknown.</b>\n\nOpen the country list again and retry.",
                        InlineKeyboardMarkup([[btn("Back", "server_accounts", style="primary")]]),
                    )
                    return

            price = float(item.get("price") or 0)
            if price <= 0:
                await safe_edit_or_reply(
                    query,
                    "❌ Invalid price for this item. Try another.",
                    InlineKeyboardMarkup([[btn("Back", "server_accounts", style="primary")]]),
                )
                return

            db_user = get_or_create_user(user.id, user.username, user.first_name)
            bal = float(db_user.get("balance") or 0)
            q = context.user_data.get("srv_quality") or (item.get("quality") if item else "cheap")
            back_cb = f"srv_q_{'cheap' if str(q).startswith('cheap') else 'good'}_1"

            if bal < price:
                await safe_edit_or_reply(
                    query,
                    f"❌ <b>Insufficient balance.</b>\n\n"
                    f"💰 Need {fmt_price(price)} · You have {fmt_price(bal)}",
                    InlineKeyboardMarkup([
                        [btn("💳 Add Funds", "addfund", style="success")],
                        [btn("Back", back_cb, style="primary")],
                    ]),
                )
                return

            await safe_edit_or_reply(
                query,
                f"⏳ <b>Purchasing account…</b>\n\n"
                f"{item.get('flag') or '🌍'} <i>{html.escape(str(item.get('label') or item_key))}</i>\n"
                f"💰 {fmt_price(price)}",
                None,
            )

            buy = await hearttg_buy_account(item_key, delivery="otp")
            if not buy.get("ok"):
                err = html.escape(str(buy.get("error") or "Purchase failed"))
                code = html.escape(str(buy.get("code") or ""))
                extra = f"\n<code>{code}</code>" if code else ""
                logger.warning(
                    "Heart TG buy failed user=%s key=%s code=%s err=%s",
                    user.id, item_key, buy.get("code"), buy.get("error"),
                )
                await safe_edit_or_reply(
                    query,
                    f"❌ <b>Purchase failed.</b>\n\n{err}{extra}\n\n"
                    f"💰 Your balance was <b>not</b> charged.",
                    InlineKeyboardMarkup([
                        [btn("🔄 Try again", f"htg_i_{item_key}", style="success")],
                        [btn("Back", back_cb, style="primary")],
                    ]),
                )
                return

            pdata = _hearttg_flatten_payload(
                buy.get("data") if isinstance(buy.get("data"), dict) else {}
            )
            phone = str(
                pdata.get("phone") or pdata.get("number")
                or (pdata.get("account") or {}).get("phone")
                or ""
            ).strip()
            if phone and not phone.startswith("+") and phone.replace("+", "").isdigit():
                phone = "+" + phone.lstrip("+")
            order_id = str(pdata.get("order_id") or pdata.get("id") or "").strip()
            twofa = str(
                pdata.get("twofa") or pdata.get("password") or pdata.get("2fa") or ""
            ).strip()
            if twofa.lower() in ("null", "none", ""):
                twofa = ""

            if not phone and not order_id:
                logger.error("Heart TG buy ok but empty payload: %s", str(pdata)[:300])
                await safe_edit_or_reply(
                    query,
                    "❌ Purchase response incomplete (no phone/order).\n"
                    "Contact support — balance not charged.",
                    InlineKeyboardMarkup([[btn("Back", back_cb, style="primary")]]),
                )
                return

            new_bal = update_user_balance(user.id, -price)
            oid = f"HTG{uuid.uuid4().hex[:10].upper()}"
            delivered = {
                "type": "hearttg",
                "order_id": oid,
                "provider_order_id": order_id,
                "item_key": item_key,
                "phone": phone,
                "twofa": twofa,
                "price": price,
                "label": item.get("label") or item_key,
                "country": item.get("iso") or item.get("country") or "",
                "iso": item.get("iso") or "",
                "flag": item.get("flag") or "🌍",
                "name": item.get("label") or "",
            }
            try:
                conn = get_db()
                conn.execute(
                    "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) VALUES (?,?,?,?,?)",
                    (oid, user.id, 0, price, json.dumps(delivered, ensure_ascii=False)),
                )
                conn.execute(
                    "UPDATE users SET total_spent = total_spent + ?, total_orders = total_orders + 1 WHERE user_id = ?",
                    (price, user.id),
                )
                conn.commit()
                try:
                    credit_referral_on_purchase(user.id, price)
                except Exception:
                    pass
                conn.close()
            except Exception as db_err:
                logger.error("Order save failed after HTG buy: %s", db_err)

            _hearttg_cache.pop("htg_stock_1", None)

            twofa_line = f"🔐 <b>2FA:</b> <code>{html.escape(twofa)}</code>\n" if twofa else ""
            rows = []
            if order_id:
                rows.append([btn("📲 Get OTP Code", f"htg_otp_{order_id}", style="success")])
            rows.extend([
                [btn("📦 My Orders", "orders", style="primary")],
                [btn("💎 Buy another", "server_accounts", style="primary")],
                [btn("🏠 Home", "menu", style="primary")],
            ])
            flag = item.get("flag") or "🌍"
            provider_line = (
                f"🏷 <b>Provider order:</b> <code>{html.escape(order_id)}</code>\n"
                if order_id else ""
            )
            await safe_edit_or_reply(
                query,
                f"{divider()}\n✅ <b>ACCOUNT DELIVERED</b>\n{divider()}\n\n"
                f"🧾 <b>Order:</b> <code>{oid}</code>\n"
                f"{provider_line}"
                f"{flag} <b>{html.escape(str(item.get('label') or item_key))}</b>\n"
                f"📱 <b>Number:</b> <code>{html.escape(phone or '—')}</code>\n"
                f"{twofa_line}"
                f"💰 <b>Paid:</b> {fmt_price(price)}\n"
                f"💳 <b>Balance:</b> {fmt_price(new_bal)}\n\n"
                f"⚠️ <b>OTP window starts only when you tap Get OTP.</b>\n"
                f"1️⃣ Open Telegram → Log in with this number\n"
                f"2️⃣ When Telegram asks for the code → tap <b>Get OTP Code</b>\n"
                f"3️⃣ Enter the code within 5 minutes (first request is refundable)\n"
                f"<i>Do not tap Get OTP until you are ready to log in.</i>",
                InlineKeyboardMarkup(rows),
            )
            await log_event(
                "purchase",
                f"💎 <b>Server Account Sold (Heart TG)</b>\n\n"
                f"👤 <b>User:</b> <code>{user.id}</code>\n"
                f"🏷 <b>Item:</b> <code>{html.escape(item_key)}</code>\n"
                f"📱 <b>Phone:</b> <code>{html.escape(phone or '—')}</code>\n"
                f"💵 <b>Amount:</b> {fmt_price(price)}",
            )
            return
        finally:
            context.application.bot_data.pop(lock_key, None)

    if data.startswith("htg_s2_buy_"):

        rest = data[len("htg_s2_buy_"):].strip()
        await safe_answer_callback(query)
        parts = rest.rsplit("_", 1)
        country = parts[0].strip().lower() if parts else ""
        pay_usd = None
        if len(parts) == 2:
            try:
                pay_usd = float(parts[1])
            except (TypeError, ValueError):
                pay_usd = None
        if not country:
            await safe_edit_or_reply(
                query,
                "❌ Invalid Phishing/Undefined item.",
                InlineKeyboardMarkup([[btn("Back", "srv_q_cheap_1", style="primary")]]),
            )
            return
        lock_key = f"htg_s2_lock_{user.id}_{country}"
        if context.application.bot_data.get(lock_key):
            await safe_answer_callback(query, "⏳ Purchase already in progress…", show_alert=True)
            return
        context.application.bot_data[lock_key] = True
        try:
            detail = await hearttg_server2_detail(country)
            if not detail.get("ok"):
                await safe_edit_or_reply(
                    query,
                    "❌ <b>Could not load Phishing/Undefined price.</b>\n"
                    f"<i>{html.escape(_s2_friendly_err(detail.get('error')))}</i>",
                    InlineKeyboardMarkup([[btn("Back", "srv_q_cheap_1", style="primary")]]),
                )
                return
            price = float(detail.get("price") or 0)
            chosen_pay = float(detail.get("pay_usd") or 0)
            if pay_usd is not None:
                for t in detail.get("tiers") or []:
                    try:
                        if abs(float(t.get("pay_usd") or 0) - float(pay_usd)) < 1e-6:
                            price = float(t.get("price") or price)
                            chosen_pay = float(t.get("pay_usd") or pay_usd)
                            break
                    except (TypeError, ValueError):
                        continue
            if price <= 0:
                await safe_edit_or_reply(
                    query,
                    "❌ Invalid price for this country. Try another.",
                    InlineKeyboardMarkup([[btn("Back", "srv_q_cheap_1", style="primary")]]),
                )
                return
            db_user = get_or_create_user(user.id, user.username, user.first_name)
            bal = float(db_user.get("balance") or 0)
            if bal < price:
                await safe_edit_or_reply(
                    query,
                    f"❌ <b>Insufficient balance.</b>\n\n"
                    f"💰 Need {fmt_price(price)} · You have {fmt_price(bal)}",
                    InlineKeyboardMarkup([
                        [btn("💳 Add Funds", "addfund", style="success")],
                        [btn("Back", "srv_q_cheap_1", style="primary")],
                    ]),
                )
                return
            flag = detail.get("flag") or "🌍"
            label = str(detail.get("label") or country.upper())
            await safe_edit_or_reply(
                query,
                f"⏳ <b>Purchasing Phishing/Undefined account…</b>\n\n"
                f"{flag} <i>{html.escape(label)}</i>\n"
                f"💰 {fmt_price(price)}",
                None,
            )
            buy = await hearttg_buy_server2(country, price_usd=chosen_pay or None, delivery="otp")
            if not buy.get("ok"):
                err = html.escape(str(buy.get("error") or "Purchase failed"))
                code = html.escape(str(buy.get("code") or ""))
                extra = f"\n<code>{code}</code>" if code else ""
                logger.warning(
                    "Heart TG S2 buy failed user=%s country=%s code=%s err=%s",
                    user.id, country, buy.get("code"), buy.get("error"),
                )
                await safe_edit_or_reply(
                    query,
                    f"❌ <b>Purchase failed.</b>\n\n{err}{extra}\n\n"
                    f"💰 Your balance was <b>not</b> charged.",
                    InlineKeyboardMarkup([
                        [btn("🔄 Try again", f"htg_s2_{country}", style="success")],
                        [btn("Back", "srv_q_cheap_1", style="primary")],
                    ]),
                )
                return
            pdata = _hearttg_flatten_payload(
                buy.get("data") if isinstance(buy.get("data"), dict) else {}
            )
            phone = str(
                pdata.get("phone") or pdata.get("number")
                or (pdata.get("account") or {}).get("phone")
                or ""
            ).strip()
            if phone and not phone.startswith("+") and phone.replace("+", "").isdigit():
                phone = "+" + phone.lstrip("+")
            order_id = str(pdata.get("order_id") or pdata.get("id") or "").strip()
            twofa = str(
                pdata.get("twofa") or pdata.get("password") or pdata.get("2fa") or ""
            ).strip()
            if twofa.lower() in ("null", "none", ""):
                twofa = ""
            if not phone and not order_id:
                logger.error("Heart TG S2 buy ok but empty payload: %s", str(pdata)[:300])
                await safe_edit_or_reply(
                    query,
                    "❌ Purchase response incomplete (no phone/order).\n"
                    "Contact support — balance not charged.",
                    InlineKeyboardMarkup([[btn("Back", "srv_q_cheap_1", style="primary")]]),
                )
                return
            new_bal = update_user_balance(user.id, -price)
            oid = f"HTG{uuid.uuid4().hex[:10].upper()}"
            delivered = {
                "type": "hearttg_s2",
                "order_id": oid,
                "provider_order_id": order_id,
                "item_key": detail.get("key") or f"s2_{country}",
                "phone": phone,
                "twofa": twofa,
                "price": price,
                "label": label,
                "country": country,
                "iso": detail.get("iso") or country.upper(),
                "flag": flag,
                "name": label,
                "server": 2,
            }
            try:
                conn = get_db()
                conn.execute(
                    "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) VALUES (?,?,?,?,?)",
                    (oid, user.id, 0, price, json.dumps(delivered, ensure_ascii=False)),
                )
                conn.execute(
                    "UPDATE users SET total_spent = total_spent + ?, total_orders = total_orders + 1 WHERE user_id = ?",
                    (price, user.id),
                )
                conn.commit()
                try:
                    credit_referral_on_purchase(user.id, price)
                except Exception:
                    pass
                conn.close()
            except Exception as db_err:
                logger.error("Order save failed after HTG S2 buy: %s", db_err)
            _hearttg_cache.pop(f"htg_s2_detail_{country}", None)

            twofa_line = f"🔐 <b>2FA:</b> <code>{html.escape(twofa)}</code>\n" if twofa else ""
            rows = []
            if order_id:
                rows.append([btn("📲 Get OTP Code", f"htg_otp_{order_id}", style="success")])
            rows.extend([
                [btn("📦 My Orders", "orders", style="primary")],
                [btn("💎 Buy another", "server_accounts", style="primary")],
                [btn("🏠 Home", "menu", style="primary")],
            ])
            provider_line = (
                f"🏷 <b>Provider order:</b> <code>{html.escape(order_id)}</code>\n"
                if order_id else ""
            )
            await safe_edit_or_reply(
                query,
                f"{divider()}\n✅ <b>ACCOUNT DELIVERED</b>\n{divider()}\n\n"
                f"🧾 <b>Order:</b> <code>{oid}</code>\n"
                f"{provider_line}"
                f"{flag} <b>{html.escape(label)}</b> · Phishing/Undefined\n"
                f"📱 <b>Number:</b> <code>{html.escape(phone or '—')}</code>\n"
                f"{twofa_line}"
                f"💰 <b>Paid:</b> {fmt_price(price)}\n"
                f"💳 <b>Balance:</b> {fmt_price(new_bal)}\n\n"
                f"⚠️ <b>OTP window starts only when you tap Get OTP.</b>\n"
                f"1️⃣ Open Telegram → Log in with this number\n"
                f"2️⃣ When Telegram asks for the code → tap <b>Get OTP Code</b>\n"
                f"3️⃣ Enter the code within 5 minutes (first request is refundable)\n"
                f"<i>Do not tap Get OTP until you are ready to log in.</i>",
                InlineKeyboardMarkup(rows),
            )
            await log_event(
                "purchase",
                f"💎 <b>Server Account Sold (Heart TG S2)</b>\n\n"
                f"👤 <b>User:</b> <code>{user.id}</code>\n"
                f"🌍 <b>Country:</b> <code>{html.escape(country)}</code>\n"
                f"📱 <b>Phone:</b> <code>{html.escape(phone or '—')}</code>\n"
                f"💵 <b>Amount:</b> {fmt_price(price)}",
            )
            return
        finally:
            context.application.bot_data.pop(lock_key, None)

    if data.startswith("htg_s2_terms_"):
        rest = data[len("htg_s2_terms_"):].strip()
        await safe_answer_callback(query)
        parts = rest.rsplit("_", 1)
        country = parts[0].strip().lower() if parts else ""
        pay_usd = None
        if len(parts) == 2:
            try:
                pay_usd = float(parts[1])
            except (TypeError, ValueError):
                pay_usd = None
        if not country:
            await safe_edit_or_reply(
                query, "❌ Invalid item.",
                InlineKeyboardMarkup([[btn("Back", "srv_q_cheap_1", style="primary")]]),
            )
            return
        try:
            detail = await hearttg_server2_detail(country)
            if not detail.get("ok"):
                await safe_edit_or_reply(
                    query,
                    "❌ <b>Phishing/Undefined country unavailable.</b>\n"
                    f"<i>{html.escape(_s2_friendly_err(detail.get('error')))}</i>",
                    InlineKeyboardMarkup([[btn("Back", "srv_q_cheap_1", style="primary")]]),
                )
                return
            price = float(detail.get("price") or 0)
            chosen_pay = float(detail.get("pay_usd") or 0)
            if pay_usd is not None:
                for t in detail.get("tiers") or []:
                    try:
                        if abs(float(t.get("pay_usd") or 0) - float(pay_usd)) < 1e-6:
                            price = float(t.get("price") or price)
                            chosen_pay = float(t.get("pay_usd") or pay_usd)
                            break
                    except (TypeError, ValueError):
                        continue
            flag = detail.get("flag") or "🌍"
            iso = str(detail.get("iso") or country).upper()[:2]
            qty = detail.get("qty")
            db_user = get_or_create_user(user.id, user.username, user.first_name)
            bal = float(db_user.get("balance") or 0)
            server_label = "Phishing/Undefined (Direct Login)"
            if qty:
                server_label += f" · stock {int(qty)}"
            msg = build_cheap_terms_msg(flag, iso, server_label, price, fmt_price(bal))
            if bal < price:
                msg += f"\n\n⚠️ <b>Need {fmt_price(price - bal)} more</b> to buy."
            rows = []
            if bal >= price and price > 0:
                pay_tok = f"{chosen_pay:.4f}".rstrip("0").rstrip(".")
                rows.append([btn(
                    f"✅ Accept & Buy — {fmt_price(price)}",
                    f"htg_s2_buy_{country}_{pay_tok}",
                    style="success",
                )])
            else:
                rows.append([btn("💳 Add Funds", "addfund", style="success")])
            rows.append([btn("« Back", f"htg_s2_{country}", style="primary")])
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(rows))
        except Exception as e:
            logger.exception("htg_s2_terms failed: %s", e)
            await safe_edit_or_reply(
                query, "❌ Could not open terms.",
                InlineKeyboardMarkup([[btn("Back", "srv_q_cheap_1", style="primary")]]),
            )
        return

    if data.startswith("htg_s2_"):

        country = data[len("htg_s2_"):].strip().lower()
        await safe_answer_callback(query)
        if not country or country.startswith("buy_") or country.startswith("terms_"):
            return
        try:
            detail = await hearttg_server2_detail(country)
            if not detail.get("ok"):
                await safe_edit_or_reply(
                    query,
                    "❌ <b>Phishing/Undefined country unavailable.</b>\n"
                    f"<i>{html.escape(_s2_friendly_err(detail.get('error')))}</i>",
                    InlineKeyboardMarkup([[btn("Back", "srv_q_cheap_1", style="primary")]]),
                )
                return
            price = float(detail.get("price") or 0)
            pay_usd = float(detail.get("pay_usd") or 0)
            flag = detail.get("flag") or "🌍"
            iso = str(detail.get("iso") or country).upper()[:2]
            full_name = str(detail.get("label") or server_country_name(iso) or country.upper())
            qty = detail.get("qty")
            if price > 0:
                _hearttg_cache_set(
                    f"htg_s2_listprice_{country}",
                    {"price": price, "pay_usd": pay_usd, "qty": qty},
                )
            context.user_data["htg_s2_last"] = {
                "country": country, "price": price, "pay_usd": pay_usd,
            }
            db_user = get_or_create_user(user.id, user.username, user.first_name)
            bal = float(db_user.get("balance") or 0)
            stock_line = str(int(qty)) if qty else "Live"
            msg = (
                f"{divider()}\n🛒 <b>ACCOUNT DETAILS</b>\n{divider()}\n\n"
                f"{flag} <b>{html.escape(iso)}</b> · {html.escape(full_name)}\n"
                f"🖥 <b>Tier:</b> Phishing/Undefined · Direct Login\n"
                f"📦 <b>Stock:</b> {stock_line}\n"
                f"💰 <b>Price:</b> {fmt_price(price)}\n"
                f"💳 <b>Your balance:</b> {fmt_price(bal)}\n\n"
                f"⚡ Delivery: phone + OTP\n"
                f"♾ <i>Cheap tier — no refunds.</i>"
            )
            if bal < price and price > 0:
                msg += f"\n\n⚠️ <b>Need {fmt_price(price - bal)} more</b> to buy."
            rows = []
            pay_tok = f"{pay_usd:.4f}".rstrip("0").rstrip(".")
            if bal >= price and price > 0:
                rows.append([btn(
                    f"➡️ Continue — {fmt_price(price)}",
                    f"htg_s2_terms_{country}_{pay_tok}",
                    style="success",
                )])
            else:
                rows.append([btn("💳 Add Funds", "addfund", style="success")])
            rows.append([btn("« Back", "srv_q_cheap_1", style="primary")])
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(rows))
        except Exception as e:
            logger.exception("htg_s2_ failed for country=%s: %s", country, e)
            await safe_edit_or_reply(
                query,
                "❌ Could not open this Phishing/Undefined country.\nPlease go Back and try again.",
                InlineKeyboardMarkup([[btn("Back", "srv_q_cheap_1", style="primary")]]),
            )
        return

    if data.startswith("htg_otp_"):
        order_id = data[len("htg_otp_"):].strip()
        await safe_answer_callback(query)
        if not order_id:
            await safe_edit_or_reply(
                query,
                "❌ Missing order id. Open My Orders and try again.",
                InlineKeyboardMarkup([[btn("📦 My Orders", "orders", style="primary")]]),
            )
            return

        cached = _htg_load_otp_cache(order_id)
        if cached.get("otp"):
            otp = str(cached.get("otp") or "")
            twofa = str(cached.get("twofa") or "")
            phone = str(cached.get("phone") or "")
            twofa_line = f"🔐 <b>2FA:</b> <code>{html.escape(twofa)}</code>\n" if twofa else ""
            phone_line = f"📱 <b>Number:</b> <code>{html.escape(phone)}</code>\n" if phone else ""
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📲 <b>OTP CODE RECEIVED</b>\n{divider()}\n\n"
                f"{phone_line}"
                f"🔑 <b>OTP:</b> <code>{html.escape(otp)}</code>\n"
                f"{twofa_line}\n"
                f"✅ Enter this code in Telegram now.\n"
                f"<i>Saved from earlier capture. Tap Refresh to check for a new code.</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh OTP", f"htg_otp_{order_id}", style="success")],
                    [btn("📦 My Orders", "orders", style="primary")],
                    [btn("Back", "server_accounts", style="primary")],
                ]),
            )

            try:
                asyncio.create_task(hearttg_watch_otp(
                    context.bot, user.id, order_id, phone=phone, max_seconds=30.0, interval=2.0
                ))
            except Exception:
                pass
            return

        await safe_edit_or_reply(
            query,
            f"{divider()}\n⏳ <b>CHECKING OTP…</b>\n{divider()}\n\n"
            f"Order: <code>{html.escape(order_id)}</code>\n"
            f"<i>Checking for login code (this can take up to ~15s)…</i>",
            InlineKeyboardMarkup([[btn("Back", "server_accounts", style="primary")]]),
        )

        try:

            result = await hearttg_poll_otp(order_id, rounds=8, delay=2.5)
        except Exception as e:
            logger.exception("htg_otp poll failed: %s", e)
            await safe_edit_or_reply(
                query,
                "❌ Could not fetch OTP right now.\nPlease tap Refresh again in a few seconds.",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh OTP", f"htg_otp_{order_id}", style="success")],
                    [btn("Back", "server_accounts", style="primary")],
                ]),
            )
            return

        phone = result.get("phone") or ""
        otp = result.get("otp") or ""
        twofa = result.get("twofa") or ""
        status = result.get("status") or ""
        listening = result.get("listening")

        if otp:
            payload = {"otp": otp, "twofa": twofa, "phone": phone, "ts": time.time()}
            _htg_otp_store[order_id] = payload

            try:
                cached_meta = _htg_load_otp_cache(order_id)
                local_oid = cached_meta.get("local_order_id") or ""
                if not local_oid:
                    conn = get_db()
                    rows = conn.execute(
                        "SELECT order_id, delivered_data FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT 30",
                        (user.id,),
                    ).fetchall()
                    conn.close()
                    for r in rows:
                        try:
                            meta = json.loads(r[1] or "{}")
                        except Exception:
                            continue
                        if str(meta.get("provider_order_id") or "") == order_id:
                            local_oid = r[0]
                            break
                if local_oid:
                    _htg_save_otp_to_db(local_oid, phone, otp, twofa)
            except Exception:
                pass

        if result.get("refunded") or status == "refunded":
            ref = refund_order_to_user(
                user_id=user.id,
                provider_order_id=order_id,
                reason="hearttg_otp_timeout",
            )
            if ref.get("ok") and ref.get("refunded") and not ref.get("already"):
                body = (
                    f"No login code arrived in time (or session died).\n\n"
                    f"💰 <b>Refunded:</b> {fmt_price(ref.get('amount') or 0)}\n"
                    f"💳 <b>New balance:</b> {fmt_price(ref.get('balance') or 0)}\n"
                    f"🧾 Order: <code>{html.escape(str(ref.get('order_id') or order_id))}</code>"
                )
                title = "ORDER REFUNDED"
                try:
                    await log_event(
                        "purchase",
                        f"♻️ <b>Heart TG API Refund → Wallet</b>\n\n"
                        f"👤 <b>User:</b> <code>{user.id}</code>\n"
                        f"🧾 <b>Order:</b> <code>{html.escape(str(ref.get('order_id') or order_id))}</code>\n"
                        f"💵 <b>Refund:</b> {fmt_price(ref.get('amount') or 0)}",
                    )
                except Exception:
                    pass
            elif ref.get("already"):
                body = (
                    f"This order was already refunded to your wallet.\n"
                    f"🧾 Order: <code>{html.escape(order_id)}</code>"
                )
                title = "ALREADY REFUNDED"
            else:
                body = (
                    f"No login code arrived in time (or session died).\n"
                    f"{html.escape(str(result.get('error') or result.get('message') or ''))}\n\n"
                    f"⚠️ Auto wallet credit failed — contact support with order "
                    f"<code>{html.escape(order_id)}</code>."
                )
                title = "ORDER REFUNDED"
                logger.error("HTG refund detected but wallet credit failed order=%s ref=%s", order_id, ref)
            await safe_edit_or_reply(
                query,
                f"{divider()}\n♻️ <b>{title}</b>\n{divider()}\n\n{body}",
                InlineKeyboardMarkup([[btn("Back", "server_accounts", style="primary")]]),
            )
            return

        if not result.get("ok") and not otp:
            err = html.escape(str(result.get("error") or result.get("message") or "OTP unavailable"))
            await safe_edit_or_reply(
                query,
                f"{divider()}\n❌ <b>OTP UNAVAILABLE</b>\n{divider()}\n\n{err}",
                InlineKeyboardMarkup([
                    [btn("🔄 Try again", f"htg_otp_{order_id}", style="success")],
                    [btn("Back", "server_accounts", style="primary")],
                ]),
            )
            return

        if otp:
            twofa_line = f"🔐 <b>2FA:</b> <code>{html.escape(twofa)}</code>\n" if twofa else ""
            phone_line = f"📱 <b>Number:</b> <code>{html.escape(phone)}</code>\n" if phone else ""
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📲 <b>OTP CODE RECEIVED</b>\n{divider()}\n\n"
                f"{phone_line}"
                f"🔑 <b>OTP:</b> <code>{html.escape(otp)}</code>\n"
                f"{twofa_line}\n"
                f"✅ Enter this code in Telegram now.\n"
                f"<i>If Telegram asks again, tap Refresh OTP.</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh OTP", f"htg_otp_{order_id}", style="success")],
                    [btn("📦 My Orders", "orders", style="primary")],
                    [btn("Back", "server_accounts", style="primary")],
                ]),
            )
            return

        orders_note = ""
        try:
            olist = await hearttg_request("GET", "/api/orders")
            body = olist.get("data") if isinstance(olist.get("data"), dict) else {}
            orders = body.get("orders") if isinstance(body, dict) else []
            if not isinstance(orders, list):
                orders = []
            found = None
            for o in orders:
                if not isinstance(o, dict):
                    continue
                if str(o.get("id") or o.get("order_id") or "") == order_id:
                    found = o
                    break
            if found and str(found.get("status") or "").lower() == "delivered":
                orders_note = (
                    "\n\n⚠️ <b>Provider marked this order delivered</b>, but the login code "
                    "is no longer available via API (window passed).\n"
                    "If you already got the code from an earlier message, use that.\n"
                    "Otherwise buy a new account — this code cannot be re-fetched."
                )
        except Exception as e:
            logger.warning("orders list check failed: %s", e)

        if listening is True:
            listen_note = "🟢 Listening — log in with this number in Telegram <b>now</b>."
        elif listening is False:
            listen_note = "🟡 Not listening yet — tap Refresh OTP again."
        else:
            listen_note = "Request the login code on Telegram, then tap Refresh OTP."

        phone_line = f"📱 <b>Number:</b> <code>{html.escape(phone)}</code>\n" if phone else ""
        extra = html.escape(str(result.get("message") or ""))[:180]
        extra_line = f"\n<i>{extra}</i>" if extra else ""
        await safe_edit_or_reply(
            query,
            f"{divider()}\n⏳ <b>WAITING FOR OTP</b>\n{divider()}\n\n"
            f"{phone_line}"
            f"Status: <code>{html.escape(status or 'waiting')}</code>\n"
            f"{listen_note}"
            f"{extra_line}"
            f"{orders_note}\n\n"
            f"⏱ Keep this screen open and stay on the Telegram login screen.\n"
            f"Bot will keep checking and message you when the code arrives.",
            InlineKeyboardMarkup([
                [btn("🔄 Refresh OTP", f"htg_otp_{order_id}", style="success")],
                [btn("Back", "server_accounts", style="primary")],
            ]),
        )

        try:
            asyncio.create_task(hearttg_watch_otp(
                context.bot, user.id, order_id,
                phone=str(result.get("phone") or ""),
                max_seconds=300.0, interval=2.5,
            ))
        except Exception:
            pass
        return

    if data.startswith("vnh_pg_"):

        parts = data.split("_")
        try:
            page = int(parts[2])
        except Exception:
            page = 1
        sort = parts[3] if len(parts) > 3 and parts[3] in ("low", "high", "name") else (
            context.user_data.get("vnh_sort") or "low"
        )
        max_tok = parts[4] if len(parts) > 4 else "all"
        max_price = None if max_tok in ("all", "", "none") else float(max_tok)
        context.user_data["vnh_sort"] = sort
        context.user_data["vnh_max"] = max_price
        listing = await vnhotp_available_countries()
        countries = listing.get("countries") or []
        msg, kb = build_vnh_countries_kb(countries, page=page, sort=sort, max_price=max_price)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("vnh_sort_"):

        parts = data.split("_")
        cur = parts[2] if len(parts) > 2 else "low"
        max_tok = parts[3] if len(parts) > 3 else "all"
        max_price = None if max_tok in ("all", "", "none") else float(max_tok)
        order = ("low", "high", "name")
        nxt = order[(order.index(cur) + 1) % 3] if cur in order else "low"
        context.user_data["vnh_sort"] = nxt
        context.user_data["vnh_max"] = max_price
        listing = await vnhotp_available_countries()
        countries = listing.get("countries") or []
        msg, kb = build_vnh_countries_kb(countries, page=1, sort=nxt, max_price=max_price)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("vnh_filter_"):

        parts = data.split("_")
        sort = parts[2] if len(parts) > 2 and parts[2] in ("low", "high", "name") else "low"
        max_tok = parts[3] if len(parts) > 3 else "all"
        max_price = None if max_tok in ("all", "", "none") else float(max_tok)
        context.user_data["vnh_sort"] = sort
        context.user_data["vnh_max"] = max_price
        cur = "Any" if max_price is None else fmt_price(max_price)
        await safe_edit_or_reply(
            query,
            f"{divider()}\n🖱 <b>FILTERS</b>\n{divider()}\n\n"
            f"📊 <b>Sort:</b> { {'low':'Cheap → High','high':'High → Cheap','name':'A → Z'}.get(sort, sort) }\n"
            f"💰 <b>Max price:</b> {cur}\n\n"
            f"👇 <i>Choose a max price or clear filter:</i>",
            InlineKeyboardMarkup([
                [
                    btn("⬆ Cheap→High", f"vnh_setsort_low_{max_tok}", style="success" if sort == "low" else "primary"),
                    btn("⬇ High→Cheap", f"vnh_setsort_high_{max_tok}", style="success" if sort == "high" else "primary"),
                ],
                [btn("🔤 A → Z", f"vnh_setsort_name_{max_tok}", style="success" if sort == "name" else "primary")],
                [
                    btn("≤ ₹50", f"vnh_setmax_50_{sort}", style="primary"),
                    btn("≤ ₹80", f"vnh_setmax_80_{sort}", style="primary"),
                    btn("≤ ₹100", f"vnh_setmax_100_{sort}", style="primary"),
                ],
                [
                    btn("≤ ₹150", f"vnh_setmax_150_{sort}", style="primary"),
                    btn("≤ ₹200", f"vnh_setmax_200_{sort}", style="primary"),
                    btn("≤ ₹300", f"vnh_setmax_300_{sort}", style="primary"),
                ],
                [btn("🧹 Clear filter", f"vnh_setmax_all_{sort}", style="danger")],
                [btn("✅ Apply", f"vnh_pg_1_{sort}_{max_tok}", style="success")],
                [btn("« Back", f"vnh_pg_1_{sort}_{max_tok}", style="primary")],
            ]),
        )
        return

    if data.startswith("vnh_setsort_"):
        parts = data.split("_")
        sort = parts[2] if len(parts) > 2 else "low"
        max_tok = parts[3] if len(parts) > 3 else "all"
        max_price = None if max_tok in ("all", "", "none") else float(max_tok)
        context.user_data["vnh_sort"] = sort
        context.user_data["vnh_max"] = max_price
        listing = await vnhotp_available_countries()
        countries = listing.get("countries") or []
        msg, kb = build_vnh_countries_kb(countries, page=1, sort=sort, max_price=max_price)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("vnh_setmax_"):
        parts = data.split("_")
        max_tok = parts[2] if len(parts) > 2 else "all"
        sort = parts[3] if len(parts) > 3 and parts[3] in ("low", "high", "name") else "low"
        max_price = None if max_tok in ("all", "", "none") else float(max_tok)
        context.user_data["vnh_sort"] = sort
        context.user_data["vnh_max"] = max_price
        listing = await vnhotp_available_countries()
        countries = listing.get("countries") or []
        msg, kb = build_vnh_countries_kb(countries, page=1, sort=sort, max_price=max_price)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("vnh_c_"):
        code = data.split("_", 2)[-1]
        await safe_answer_callback(query)
        try:
            info = await vnhotp_country_info(code)
            if not info.get("ok"):
                await safe_edit_or_reply(
                    query,
                    f"❌ Could not load price for <b>{html.escape(code)}</b>.\n"
                    f"<i>{html.escape(str(info.get('error') or 'API error'))}</i>",
                    InlineKeyboardMarkup([[btn("« Back", "server_accounts", style="primary")]]),
                )
                return
            price = float(info.get("price") or 0)
            flag = info.get("flag") or "🌍"
            name = info.get("name") or code
            qty = info.get("qty")
            label_l = str(info.get("label") or name or "").lower()
            db_user = get_or_create_user(user.id, user.username, user.first_name)
            bal = float(db_user.get("balance") or 0)
            can_buy = bal >= price and price > 0

            bullets = []
            if "spam" in label_l:
                bullets.append("• ‼️ Spam mix")
            else:
                bullets.append("• ✅ Clean")
            if "premium" in label_l:
                bullets.append("• ⭐ Premium")
            else:
                bullets.append("• No premium")
            for tag in ("phishing", "brute", "stealer", "autoreg", "resale"):
                if tag in label_l:
                    bullets.append(f"• 🏷 {tag.capitalize()}")
            if qty is not None:
                bullets.append(f"• 📦 Stock: {int(qty)}")
            bullets.append("• 🔐 2FA: after purchase")
            bullet_txt = "\n".join(bullets)

            q = context.user_data.get("srv_quality") or _tgshark_quality_from_entry(info)
            is_cheap = str(q).startswith("cheap")
            back_cb = f"srv_q_{'cheap' if is_cheap else 'good'}_1"
            kb_rows = []
            if can_buy:
                kb_rows.append([btn(
                    f"✅ Accept & Buy — {fmt_price(price)}" if is_cheap else f"💳 Buy Now — {fmt_price(price)}",
                    f"vnh_buy_{code}",
                    style="success",
                )])
            else:
                kb_rows.append([btn("💳 Add Funds", "addfund", style="primary")])
            kb_rows.append([btn("« Back", back_cb, style="primary")])
            if is_cheap:
                msg = build_cheap_terms_msg(
                    flag, str(name), "Cheap Quality", price, fmt_price(bal),
                )
                if not can_buy and price > 0:
                    msg += f"\n\n⚠️ <b>Need {fmt_price(price - bal)} more</b> to buy."
            else:
                msg = (
                    f"{flag} <b>{html.escape(str(name))}</b>\n\n"
                    f"💵 <b>Price:</b> {fmt_price(price)}\n"
                    f"💼 <b>Your Balance:</b> {fmt_price(bal)}\n\n"
                    f"{bullet_txt}\n\n"
                    f"Tap <b>Buy Now</b> to purchase instantly."
                )
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb_rows))
        except Exception as e:
            logger.exception("vnh_c_ failed for code=%s: %s", code, e)
            await safe_edit_or_reply(
                query,
                "❌ Could not open this country right now.\nPlease go Back and try again.",
                InlineKeyboardMarkup([[btn("« Back", "server_accounts", style="primary")]]),
            )
        return

    if data.startswith("vnh_buy_"):
        code = data.split("_", 2)[-1]
        await safe_answer_callback(query)
        info = await vnhotp_country_info(code)
        if not info.get("ok"):
            await safe_answer_callback(query, str(info.get("error") or "API error"), show_alert=True)
            return
        price = float(info.get("price") or 0)
        if price <= 0:
            await safe_answer_callback(query, "Invalid price from API.", show_alert=True)
            return
        db_user = get_or_create_user(user.id)
        bal = float(db_user["balance"] or 0)
        if bal < price:
            await safe_answer_callback(query, f"Insufficient balance. Need {fmt_price(price)}", show_alert=True)
            return

        new_bal = update_user_balance(user.id, -price)
        await safe_edit_or_reply(
            query,
            f"⏳ <b>Ordering number…</b>\n\n🌍 {html.escape(str(info.get('name') or code))}",
            InlineKeyboardMarkup([[btn("« Back", "server_accounts", style="primary")]]),
        )
        order = await vnhotp_place_order(code)
        if not order.get("ok"):
            update_user_balance(user.id, price)
            await safe_edit_or_reply(
                query,
                f"❌ <b>Order failed</b>\n\n"
                f"<i>{html.escape(str(order.get('error') or 'API error'))}</i>\n\n"
                f"💰 Balance restored: {fmt_price(float(get_or_create_user(user.id)['balance']))}",
                InlineKeyboardMarkup([
                    [btn("🔄 Try again", f"vnh_c_{code}", style="success")],
                    [btn("« Countries", "server_accounts", style="primary")],
                ]),
            )
            return
        number = order["number"]
        hash_code = order.get("hash_code") or ""
        twofa = order.get("twofa") or ""

        if hash_code:
            _tgshark_hash_by_number[number] = hash_code
            _tgshark_hash_by_number[number.lstrip("+")] = hash_code
            context.user_data[f"tgs_hash_{number}"] = hash_code

        oid = f"TGS{secrets.token_hex(4).upper()}"
        delivered = {
            "type": "tgshark",
            "country_id": code,
            "country": order.get("country") or info.get("iso") or code,
            "name": info.get("name") or order.get("name") or code,
            "number": number,
            "hash_code": hash_code,
            "twofa": twofa,
            "price_usd": order.get("price_usd"),
        }
        conn = get_db()
        conn.execute(
            "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) VALUES (?,?,?,?,?)",
            (oid, user.id, 0, price, json.dumps(delivered, ensure_ascii=False)),
        )
        conn.execute(
            "UPDATE users SET total_spent = total_spent + ?, total_orders = total_orders + 1 WHERE user_id = ?",
            (price, user.id),
        )
        conn.commit()
        try:
            credit_referral_on_purchase(user.id, price)
        except Exception:
            pass
        conn.close()
        context.user_data[f"vnh_num_{user.id}"] = number
        flag = info.get("flag") or "🌍"
        name = info.get("name") or order.get("name") or code
        twofa_line = f"🔐 <b>2FA:</b> <code>{html.escape(twofa)}</code>\n" if twofa else ""
        await safe_edit_or_reply(
            query,
            f"{divider()}\n✅ <b>SERVER ACCOUNT DELIVERED</b>\n{divider()}\n\n"
            f"🧾 <b>Order:</b> <code>{oid}</code>\n"
            f"{flag} <b>{html.escape(str(name))}</b>\n"
            f"📱 <b>Number:</b> <code>{html.escape(number)}</code>\n"
            f"{twofa_line}"
            f"💰 <b>Paid:</b> {fmt_price(price)}\n"
            f"💳 <b>Balance:</b> {fmt_price(new_bal)}\n\n"
            f"📲 Tap <b>Get OTP</b> after requesting the login code on Telegram.\n"
            f"⚠️ <i>Save these details now. No refunds.</i>",
            InlineKeyboardMarkup([
                [btn("📲 Get OTP Code", f"vnh_otp_{number}", style="success")],
                [btn("📦 My Orders", "orders", style="primary")],
                [btn("💎 Buy another", "server_accounts", style="primary")],
                [btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        await log_event("purchase",
            f"💎 <b>Server Account Sold (TGShark)</b>\n\n"
            f"👤 <b>User:</b> <code>{user.id}</code> {html.escape(user.first_name or '')}\n"
            f"🌍 <b>Country:</b> {html.escape(str(name))} ({html.escape(code)})\n"
            f"📱 <b>Number:</b> <code>{html.escape(number)}</code>\n"
            f"💵 <b>Amount:</b> {fmt_price(price)}")
        return

    if data.startswith("vnh_otp_"):
        number = data[len("vnh_otp_"):]
        await safe_answer_callback(query)

        if number not in _tgshark_hash_by_number:
            h = context.user_data.get(f"tgs_hash_{number}")
            if h:
                _tgshark_hash_by_number[number] = h
            else:
                try:
                    conn = get_db()
                    row = conn.execute(
                        "SELECT delivered_data FROM orders WHERE user_id=? AND delivered_data LIKE ? "
                        "ORDER BY created_at DESC LIMIT 5",
                        (user.id, f"%{number}%"),
                    ).fetchall()
                    conn.close()
                    for r in row or []:
                        try:
                            obj = json.loads(r[0] or "{}")
                            if str(obj.get("number") or "") == number and obj.get("hash_code"):
                                _tgshark_hash_by_number[number] = str(obj["hash_code"])
                                break
                        except Exception:
                            continue
                except Exception:
                    pass
        res = await vnhotp_get_code(number)
        if res.get("ok"):
            code_txt = res.get("code") or "—"
            pwd = res.get("password") or ""

            try:
                conn = get_db()
                rows = conn.execute(
                    "SELECT order_id, delivered_data FROM orders WHERE user_id=? "
                    "ORDER BY created_at DESC LIMIT 10",
                    (user.id,),
                ).fetchall()
                conn.close()
                for r in rows or []:
                    try:
                        obj = json.loads(r[1] or "{}")
                    except Exception:
                        continue
                    if str(obj.get("number") or obj.get("phone") or "") == number:
                        _save_order_otp_fields(
                            r[0], user.id,
                            otp=None if code_txt == "—" else code_txt,
                            code=None if code_txt == "—" else code_txt,
                            twofa=pwd or None,
                            number=number,
                            hash_code=obj.get("hash_code"),
                        )
                        break
            except Exception:
                pass
            extra = f"\n🔐 <b>2FA / Password:</b> <code>{html.escape(pwd)}</code>" if pwd else ""
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📲 <b>OTP RECEIVED</b>\n{divider()}\n\n"
                f"📱 <b>Number:</b> <code>{html.escape(number)}</code>\n"
                f"🔑 <b>Login code:</b> <code>{html.escape(code_txt)}</code>{extra}\n\n"
                f"<i>Use it quickly — codes expire.</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh OTP", f"vnh_otp_{number}", style="primary")],
                    [btn("📦 My Orders", "orders", style="primary")],
                    [btn("💎 Buy another", "server_accounts", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
        else:
            err = str(res.get("error") or "Waiting for SMS…")
            await safe_edit_or_reply(
                query,
                f"{divider()}\n⏳ <b>WAITING FOR OTP</b>\n{divider()}\n\n"
                f"📱 <b>Number:</b> <code>{html.escape(number)}</code>\n"
                f"📌 <b>Status:</b> {html.escape(err)}\n\n"
                f"<i>Request the code on Telegram, then tap Refresh.</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh OTP", f"vnh_otp_{number}", style="success")],
                    [btn("📦 My Orders", "orders", style="primary")],
                    [btn("💎 Buy another", "server_accounts", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
        return

    if data.startswith("srv_"):

        pass

    if data == "srv_search":
        context.user_data["flow"] = "server_country_search"
        await query.message.reply_text(
            "🔍 <b>Search country</b>\n\nSend a country name or 2-letter ISO code.\nExample: <code>India</code> or <code>IN</code>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([[btn("← Cancel", "server_accounts", style="primary")]]),
        )
        return

    if data.startswith("srv_filters_"):

        parts = data.split("_")
        try:
            page = int(parts[2])
        except Exception:
            page = 1
        sort = parts[3] if len(parts) > 3 and parts[3] in ("low", "high") else "low"
        if len(parts) > 4:
            filters = _filters_from_token(parts[4])
        else:
            filters = context.user_data.get("srv_clist_filters") or _default_server_filters()
        context.user_data["srv_clist_filters"] = filters
        context.user_data["srv_clist_sort"] = sort

        origin = _selected_server_origin(filters)
        lines = [
            f"{divider()}",
            f"🖱 <b>COUNTRY LIST FILTERS</b>",
            f"{divider()}",
            "",
            f"• Spam: <b>{html.escape(_server_spam_label(filters))}</b>",
            f"• Premium: <b>{(filters.get('premium') or 'any').capitalize()}</b>",
            f"• Origin: <b>{origin.capitalize() if origin != 'any' else 'Any'}</b>",
            f"• Sort: <b>{'Low to High' if sort == 'low' else 'High to Low'}</b>",
            "",
            "<i>Choose Origin separately, then tap Apply.</i>",
        ]
        await safe_edit_or_reply(query, "\n".join(lines), server_country_filter_kb(page, sort, filters))
        return

    if data.startswith("srv_cloriginset_"):

        parts = data.split("_")
        if len(parts) < 5:
            await safe_answer_callback(query, "Invalid origin.", show_alert=True)
            return
        try:
            page = int(parts[2])
        except Exception:
            page = 1
        sort = parts[3] if parts[3] in ("low", "high") else "low"
        origin = parts[4].lower()
        filters = _parse_srv_filter_token(parts, 5) if len(parts) > 5 else (
            context.user_data.get("srv_clist_filters") or _default_server_filters()
        )
        if origin not in ("any", *SERVER_ORIGIN_FILTER_KEYS):
            await safe_answer_callback(query, "Unsupported origin.", show_alert=True)
            return

        filters = _set_server_origin(filters, origin)
        context.user_data["srv_clist_filters"] = filters
        context.user_data["srv_clist_sort"] = sort

        selected = _selected_server_origin(filters)
        lines = [
            f"{divider()}",
            f"🖱 <b>COUNTRY LIST FILTERS</b>",
            f"{divider()}",
            "",
            f"• Spam: <b>{html.escape(_server_spam_label(filters))}</b>",
            f"• Premium: <b>{(filters.get('premium') or 'any').capitalize()}</b>",
            f"• Origin: <b>{selected.capitalize() if selected != 'any' else 'Any'}</b>",
            f"• Sort: <b>{'Low to High' if sort == 'low' else 'High to Low'}</b>",
            "",
            "<i>Origin selected. Tap Apply to reload the country list.</i>",
        ]
        await safe_edit_or_reply(query, "\n".join(lines), server_country_filter_kb(page, sort, filters))
        return

    if data.startswith("srv_clorigin_"):

        parts = data.split("_")
        if len(parts) < 4:
            await safe_answer_callback(query, "Invalid origin menu.", show_alert=True)
            return
        try:
            page = int(parts[2])
        except Exception:
            page = 1
        sort = parts[3] if parts[3] in ("low", "high") else "low"
        filters = _parse_srv_filter_token(parts, 4) if len(parts) > 4 else (
            context.user_data.get("srv_clist_filters") or _default_server_filters()
        )
        context.user_data["srv_clist_filters"] = filters
        context.user_data["srv_clist_sort"] = sort

        selected = _selected_server_origin(filters)
        label = selected.capitalize() if selected != "any" else "Any"
        await safe_edit_or_reply(
            query,
            f"{divider()}\n🌐 <b>ORIGIN</b>\n{divider()}\n\n"
            f"Current: <b>{label}</b>\n\n"
            f"<i>Select one supported origin:</i>",
            server_country_origin_kb(page, sort, filters),
        )
        return

    if data.startswith("srv_clfcyc_"):

        parts = data.split("_")
        if len(parts) < 5:
            await safe_answer_callback(query, "Invalid filter.", show_alert=True)
            return
        try:
            page = int(parts[2])
        except Exception:
            page = 1
        sort = parts[3] if parts[3] in ("low", "high") else "low"
        field = parts[4]
        filters = _parse_srv_filter_token(parts, 5) if len(parts) > 5 else (
            context.user_data.get("srv_clist_filters") or _default_server_filters()
        )

        if field == "clear":
            filters = _default_server_filters()
        elif field == "spam":

            current = (filters.get("spam") or "any").lower()
            next_value = {"any": "yes", "yes": "no", "no": "any"}.get(current, "any")
            filters["spam"] = next_value
            filters["spam_free"] = "any"
        elif field == "premium":
            filters["premium"] = _cycle_filter_value(filters.get("premium", "any"))
        elif field in SERVER_ORIGIN_FILTER_KEYS:

            filters = _set_server_origin(filters, field) if (
                filters.get(field, "any") != "yes"
            ) else _set_server_origin(filters, "any")

        context.user_data["srv_clist_filters"] = filters
        context.user_data["srv_clist_sort"] = sort

        origin = _selected_server_origin(filters)
        lines = [
            f"{divider()}",
            f"🖱 <b>COUNTRY LIST FILTERS</b>",
            f"{divider()}",
            "",
            f"• Spam: <b>{html.escape(_server_spam_label(filters))}</b>",
            f"• Premium: <b>{(filters.get('premium') or 'any').capitalize()}</b>",
            f"• Origin: <b>{origin.capitalize() if origin != 'any' else 'Any'}</b>",
            f"• Sort: <b>{'Low to High' if sort == 'low' else 'High to Low'}</b>",
            "",
            "<i>Choose Origin separately, then tap Apply.</i>",
        ]
        await safe_edit_or_reply(query, "\n".join(lines), server_country_filter_kb(page, sort, filters))
        return

    if data.startswith("srv_cfilter_"):

        parts = data.split("_")
        try:
            page = int(parts[2])
        except Exception:
            page = 1
        sort = parts[3] if len(parts) > 3 and parts[3] in ("low", "high") else "low"
        if len(parts) > 4:
            filters = _filters_from_token(parts[4])
        else:
            filters = context.user_data.get("srv_clist_filters") or _default_server_filters()
        context.user_data["srv_clist_filters"] = filters
        context.user_data["srv_clist_sort"] = sort

        await safe_edit_or_reply(
            query,
            f"{divider()}\n🖥️ <b>SERVER ACCOUNTS</b>\n{divider()}\n\n"
            f"⏳ <i>Loading filtered stock…</i>",
            InlineKeyboardMarkup([[btn("🏠 Home", "menu", style="primary")]]),
        )
        summary = await server_list_countries(filters)
        if not summary.get("ok"):
            await safe_answer_callback(query, "Could not load countries.", show_alert=True)
            return
        countries = [c for c in (summary.get("countries") or []) if int(c.get("stock") or 0) > 0 and c.get("min_price") is not None]
        if sort == "high":
            countries.sort(key=lambda c: (-float(c.get("min_price") or 0), str(c.get("name", ""))))
        else:
            countries.sort(key=lambda c: (float(c.get("min_price") or 0), str(c.get("name", ""))))
        if not countries:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🖥️ <b>SERVER ACCOUNTS</b>\n{divider()}\n\n"
                f"📭 <b>No countries match these filters.</b>",
                InlineKeyboardMarkup([
                    [btn("⚙ Filters", f"srv_filters_1_{sort}_{_filter_token(filters)}", style="primary")],
                    [btn("« Back", "shop", style="primary")],
                ]),
            )
            return
        msg = (
            f"{divider()}\n🖥️ <b>SERVER ACCOUNTS</b>\n{divider()}\n\n"
            f"🌍 Country-wise stock ({len(countries)} countries)\n"
            f"💰 Sorted: <b>{'Low to High' if sort == 'low' else 'High to Low'}</b>\n"
            f"📦 Up to {fmt_price(200.0)}\n\n"
            f"👇 <i>Select a country:</i>"
        )
        await safe_edit_or_reply(query, msg, server_countries_kb(countries, page, sort, filters))
        return

    if data.startswith("srv_c_"):
        country = data[6:].strip().upper()
        if len(country) != 2 or not country.isalpha():
            await safe_answer_callback(query, "Invalid country.", show_alert=True)
            return

        inherited = context.user_data.get("srv_clist_filters") or _default_server_filters()
        context.user_data["srv_filters"] = dict(inherited)
        context.user_data["srv_sort"] = "low"

        await safe_edit_or_reply(
            query,
            f"{iso_flag(country)} <b>Loading {html.escape(server_country_name(country))}…</b>",
            InlineKeyboardMarkup([[btn("🏠 Home", "menu", style="primary")]]),
        )
        listing = await server_list_country_items(country, page=1, sort="low", filters=context.user_data.get("srv_filters"))
        if not listing.get("ok"):
            await safe_edit_or_reply(
                query,
                f"❌ <b>{html.escape(str(listing.get('error') or 'Failed to load'))}</b>",
                InlineKeyboardMarkup([
                    [btn("« Back", "server_accounts", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return
        items = listing.get("items") or []
        if not items:
            await safe_edit_or_reply(
                query,
                f"{iso_flag(country)} <b>No accounts available for {html.escape(server_country_name(country))}.</b>",
                InlineKeyboardMarkup([[btn("« Back", "server_accounts", style="primary")]]),
            )
            return
        sort_label = "Low to High"
        total = listing.get("total_seen", len(items))
        msg = (
            f"{divider()}\n"
            f"{iso_flag(country)} <b>{html.escape(server_country_name(country)).upper()} — SERVER STOCK</b>\n"
            f"{divider()}\n\n"
            f"📦 Showing {len(items)} of {total} live listings\n"
            f"↕ Sort: <b>{sort_label}</b>\n\n"
            f"👇 <i>Select an account:</i>"
        )
        await safe_edit_or_reply(
            query,
            msg,
            server_items_kb(country, items, 1, listing.get("has_next", False), "low", context.user_data.get("srv_filters")),
        )
        return

    if data.startswith("srv_fmenu_"):

        parts = data.split("_")
        if len(parts) < 5:
            await safe_answer_callback(query, "Invalid filters menu.", show_alert=True)
            return
        country = parts[2].upper()
        try:
            page = int(parts[3])
        except Exception:
            page = 1
        sort = parts[4] if parts[4] in ("low", "high") else "low"
        filters = _parse_srv_filter_token(parts, 5)
        context.user_data["srv_filters"] = filters
        context.user_data["srv_sort"] = sort
        lines = [
            f"{divider()}",
            f"🖱 <b>FILTERS</b>",
            f"{divider()}",
            f"",
            f"{iso_flag(country)} <b>{html.escape(server_country_name(country))}</b>",
            f"",
            f"• Spam: <b>{(filters.get('spam') or 'any').capitalize()}</b>",
            f"• Premium: <b>{(filters.get('premium') or 'any').capitalize()}</b>",
        ]
        for ok in SERVER_ORIGIN_FILTER_KEYS:
            lines.append(f"• {ok.capitalize()}: <b>{(filters.get(ok) or 'any').capitalize()}</b>")
        lines.append(f"• Sort: <b>{'Low to High' if sort == 'low' else 'High to Low'}</b>")
        lines.append("")
        lines.append("<i>Tap a filter to cycle: Any → Yes → No. Then Apply.</i>")
        await safe_edit_or_reply(query, "\n".join(lines), server_filter_menu_kb(country, page, sort, filters))
        return

    if data.startswith("srv_fcyc_"):

        parts = data.split("_")
        if len(parts) < 6:
            await safe_answer_callback(query, "Invalid filter.", show_alert=True)
            return
        country = parts[2].upper()
        try:
            page = int(parts[3])
        except Exception:
            page = 1
        sort = parts[4] if parts[4] in ("low", "high") else "low"
        field = parts[5]
        filters = _parse_srv_filter_token(parts, 6) if len(parts) > 6 else (context.user_data.get("srv_filters") or _default_server_filters())
        if field == "clear":
            filters = _default_server_filters()
        elif field in ("spam", "premium") or field in SERVER_ORIGIN_FILTER_KEYS:
            filters[field] = _cycle_filter_value(filters.get(field, "any"))
        context.user_data["srv_filters"] = filters
        context.user_data["srv_sort"] = sort
        lines = [
            f"{divider()}",
            f"🖱 <b>FILTERS</b>",
            f"{divider()}",
            f"",
            f"{iso_flag(country)} <b>{html.escape(server_country_name(country))}</b>",
            f"",
            f"• Spam: <b>{(filters.get('spam') or 'any').capitalize()}</b>",
            f"• Premium: <b>{(filters.get('premium') or 'any').capitalize()}</b>",
        ]
        for ok in SERVER_ORIGIN_FILTER_KEYS:
            lines.append(f"• {ok.capitalize()}: <b>{(filters.get(ok) or 'any').capitalize()}</b>")
        lines.append(f"• Sort: <b>{'Low to High' if sort == 'low' else 'High to Low'}</b>")
        lines.append("")
        lines.append("<i>Tap a filter to cycle: Any → Yes → No. Then Apply.</i>")
        await safe_edit_or_reply(query, "\n".join(lines), server_filter_menu_kb(country, page, sort, filters))
        return

    if data.startswith("srv_fset_"):

        parts = data.split("_")
        country = parts[2].upper() if len(parts) > 2 else "IN"
        try:
            page = int(parts[3])
        except Exception:
            page = 1
        sort = parts[4] if len(parts) > 4 and parts[4] in ("low", "high") else "low"
        filters = context.user_data.get("srv_filters") or _default_server_filters()
        ftok = _filter_token(filters)
        await safe_edit_or_reply(
            query,
            f"{divider()}\n🖱 <b>FILTERS</b>\n{divider()}\n\n"
            f"{iso_flag(country)} <b>{html.escape(server_country_name(country))}</b>\n\n"
            f"<i>Tap a filter to cycle: Any → Yes → No.</i>",
            server_filter_menu_kb(country, page, sort, filters),
        )
        return

    if data.startswith("srv_sortmenu_"):
        parts = data.split("_")
        if len(parts) < 5:
            await safe_answer_callback(query, "Invalid sort menu.", show_alert=True)
            return
        country = parts[2].upper()
        try:
            page = int(parts[3])
        except Exception:
            page = 1
        sort = parts[4] if parts[4] in ("low", "high") else "low"
        filters = context.user_data.get("srv_filters") or _parse_srv_filter_token(parts, 5)
        await safe_edit_or_reply(
            query,
            f"{divider()}\n↕ <b>SORT</b>\n{divider()}\n\n"
            f"Current: <b>{'Low to High' if sort == 'low' else 'High to Low'}</b>",
            server_sort_menu_kb(country, page, sort, filters),
        )
        return

    if data.startswith("srv_so_"):

        parts = data.split("_")
        if len(parts) < 5:
            await safe_answer_callback(query, "Invalid sort.", show_alert=True)
            return
        country = parts[2].upper()
        try:
            page = int(parts[3])
        except Exception:
            page = 1
        sort = parts[4] if parts[4] in ("low", "high") else "low"
        filters = _parse_srv_filter_token(parts, 5) if len(parts) > 5 else (context.user_data.get("srv_filters") or {})
        context.user_data["srv_filters"] = filters
        context.user_data["srv_sort"] = sort

        listing = await server_list_country_items(country, page=1, sort=sort, filters=filters)
        if not listing.get("ok"):
            await safe_edit_or_reply(
                query,
                f"❌ <b>{html.escape(str(listing.get('error') or 'Failed to load'))}</b>",
                InlineKeyboardMarkup([[btn("« Back", "server_accounts", style="primary")]]),
            )
            return
        items = listing.get("items") or []
        if not items:
            await safe_edit_or_reply(
                query,
                f"{iso_flag(country)} <b>No accounts match these filters.</b>",
                InlineKeyboardMarkup([
                    [btn("⚙ Filters", f"srv_fmenu_{country}_1_{sort}_{_filter_token(filters)}", style="primary")],
                    [btn("« Back", f"srv_c_{country}", style="primary")],
                ]),
            )
            return
        sort_label = "Low to High" if sort == "low" else "High to Low"
        total = listing.get("total_seen", len(items))
        msg = (
            f"{divider()}\n"
            f"{iso_flag(country)} <b>{html.escape(server_country_name(country)).upper()} — SERVER STOCK</b>\n"
            f"{divider()}\n\n"
            f"📦 Showing {len(items)} of {total} live listings\n"
            f"↕ Sort: <b>{sort_label}</b>\n\n"
            f"👇 <i>Select an account:</i>"
        )
        await safe_edit_or_reply(
            query,
            msg,
            server_items_kb(country, items, 1, listing.get("has_next", False), sort, filters),
        )
        return

    if data.startswith("srv_p_"):

        parts = data.split("_")
        if len(parts) < 4:
            await safe_answer_callback(query, "Invalid page.", show_alert=True)
            return
        country = parts[2].upper()
        try:
            page = int(parts[3])
        except Exception:
            page = 1
        sort = parts[4] if len(parts) > 4 and parts[4] in ("low", "high") else "low"
        filters = _parse_srv_filter_token(parts, 5) if len(parts) > 5 else (context.user_data.get("srv_filters") or {})
        context.user_data["srv_filters"] = filters
        context.user_data["srv_sort"] = sort

        listing = await server_list_country_items(country, page=page, sort=sort, filters=filters)
        if not listing.get("ok"):
            await safe_edit_or_reply(
                query,
                f"❌ <b>{html.escape(str(listing.get('error') or 'Failed to load'))}</b>",
                InlineKeyboardMarkup([
                    [btn("« Back", f"srv_c_{country}", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        items = listing.get("items") or []
        if not items:
            await safe_edit_or_reply(
                query,
                f"{iso_flag(country)} <b>No more accounts on this page.</b>",
                InlineKeyboardMarkup([
                    [btn("« Back", f"srv_c_{country}", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        sort_label = "Low to High" if sort == "low" else "High to Low"
        total = listing.get("total_seen", len(items))
        spam_l = filters.get("spam", "any")
        prem_l = filters.get("premium", "any")
        filter_note = ""
        if spam_l != "any" or prem_l != "any" or (filters.get("origin") or "any") != "any":
            filter_note = f"\n🖱 Filters active"
        msg = (
            f"{divider()}\n"
            f"{iso_flag(country)} <b>{html.escape(server_country_name(country)).upper()} — SERVER STOCK</b>\n"
            f"{divider()}\n\n"
            f"📦 Showing {len(items)} of {total} live listings{filter_note}\n"
            f"↕ Sort: <b>{sort_label}</b>\n\n"
            f"👇 <i>Select an account:</i>"
        )
        await safe_edit_or_reply(
            query,
            msg,
            server_items_kb(country, items, page, listing.get("has_next", False), sort, filters),
        )
        return

    if data.startswith("srv_i_") or data.startswith("srv_rf_"):
        try:
            item_id = int(data.split("_")[-1])
        except Exception:
            await safe_answer_callback(query, "Invalid item.", show_alert=True)
            return

        item = server_get_cached_item(item_id)
        if not item or data.startswith("srv_rf_"):
            try:
                cc = (item or {}).get("country") or ""
                await server_fetch_market_page(
                    page=1,
                    country=cc,
                    order_by="price_to_up",
                    extra=_server_api_extra_from_filters(context.user_data.get("srv_filters")),
                )
            except Exception:
                pass
            item = server_get_cached_item(item_id)

        if not item:
            await safe_edit_or_reply(
                query,
                f"❌ <b>This listing expired or is no longer available.</b>\n\n"
                f"🔄 Please go back and pick another account.",
                InlineKeyboardMarkup([
                    [btn("« Server Accounts", "server_accounts", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        balance = float(get_or_create_user(user.id)["balance"] or 0)
        price = float(item["price"])
        can_afford = balance >= price
        country = item["country"]

        msg = _build_server_account_details(item)
        msg += f"\n\n💳 <b>Your balance:</b> {fmt_price(balance)}"
        if not can_afford:
            msg += f"\n📉 <b>Short by:</b> {fmt_price(price - balance)}"

        rows = []
        if can_afford:
            rows.append([btn(f"🛒 Buy {fmt_price(price)}", f"srv_b_{item_id}", style="success")])
        else:
            rows.append([btn("💳 ADD FUNDS", "dep", style="success")])
        rows.append([
            btn("« Back", f"srv_c_{country}", style="primary"),
            btn("🔄 Refresh", f"srv_rf_{item_id}", style="primary"),
        ])
        rows.append([btn("🏠 Home", "menu", style="primary")])
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(rows))
        return

    if data.startswith("srv_b_"):
        try:
            item_id = int(data[6:])
        except Exception:
            await safe_answer_callback(query, "Invalid item.", show_alert=True)
            return

        if item_id in _server_buy_locks:
            await safe_answer_callback(query, "⏳ Purchase already in progress…", show_alert=True)
            return
        _server_buy_locks.add(item_id)

        item = server_get_cached_item(item_id)
        if not item:
            _server_buy_locks.discard(item_id)
            await safe_edit_or_reply(
                query,
                "❌ <b>Listing expired.</b> Go back and select again.",
                InlineKeyboardMarkup([
                    [btn("« Server Accounts", "server_accounts", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        price = float(item["price"])
        country = item["country"]

        conn = get_db()
        try:
            row = conn.execute(
                "SELECT balance, is_banned FROM users WHERE user_id = ?", (user.id,)
            ).fetchone()
            if not row or int(row["is_banned"] or 0):
                conn.close()
                await safe_answer_callback(query, "Access denied.", show_alert=True)
                return
            balance = float(row["balance"] or 0)
            if balance < price:
                conn.close()
                await safe_edit_or_reply(
                    query,
                    f"{divider()}\n📉 <b>INSUFFICIENT BALANCE</b>\n{divider()}\n\n"
                    f"💰 Price: {fmt_price(price)}\n"
                    f"💳 Balance: {fmt_price(balance)}\n"
                    f"❌ Short by: <b>{fmt_price(price - balance)}</b>",
                    InlineKeyboardMarkup([
                        [btn("💳 ADD FUNDS", "dep", style="success")],
                        [btn("« Back", f"srv_i_{item_id}", style="primary")],
                        [btn("🏠 Home", "menu", style="primary")],
                    ]),
                )
                return
        finally:
            try:
                conn.close()
            except Exception:
                pass

        await safe_edit_or_reply(
            query,
            f"{divider()}\n⏳ <b>PLACING ORDER…</b>\n{divider()}\n\n"
            f"🖥️ Contacting marketplace for item <code>{item_id}</code>\n"
            f"💰 Amount: {fmt_price(price)}\n\n"
            f"<i>Please wait — do not press the button again.</i>",
            InlineKeyboardMarkup([[btn("🏠 Home", "menu", style="primary")]]),
        )

        buy_result = await server_fast_buy(item_id)
        if not buy_result.get("ok"):
            err = str(buy_result.get("error") or "Purchase failed")

            if "purchased successfully" in err.lower() or "purchase successful" in err.lower():
                buy_result = {"ok": True, "data": buy_result.get("data") or {}}
            else:
                code = buy_result.get("code") or ""
                detail = ""
                if code == "insufficient":
                    detail = (
                        "\n\n⚠️ <b>Reseller API wallet is empty.</b>\n"
                        "The shop owner must top up the marketplace balance."
                    )
                elif code in ("price_error", "sold") or "sold" in err.lower():
                    detail = "\n\n🟥 This item was already sold. Pick another."
                await safe_edit_or_reply(
                    query,
                    f"{divider()}\n❌ <b>PURCHASE FAILED</b>\n{divider()}\n\n"
                    f"🆔 Item: <code>{item_id}</code>\n"
                    f"⚠️ Reason: {html.escape(err[:200])}{detail}\n\n"
                    f"💳 <b>Your balance was NOT deducted.</b>",
                    InlineKeyboardMarkup([
                        [btn("« Try another", f"srv_c_{country}", style="success")],
                        [btn("🖥️ Countries", "server_accounts", style="primary")],
                        [btn("🏠 Home", "menu", style="primary")],
                    ]),
                )
                await log_event(
                    "purchase",
                    f"❌ <b>Server Buy Failed</b>\n\n"
                    f"👤 <code>{user.id}</code>\n"
                    f"🆔 Item <code>{item_id}</code>\n"
                    f"⚠️ {html.escape(err)[:120]}",
                )
                _server_buy_locks.discard(item_id)
                return

        conn = get_db()
        try:
            cur = conn.execute(
                "UPDATE users SET balance = balance - ?, total_orders = total_orders + 1, "
                "total_spent = total_spent + ? WHERE user_id = ? AND balance >= ?",
                (price, price, user.id, price),
            )
            if cur.rowcount != 1:
                conn.rollback()
                conn.close()
                await safe_edit_or_reply(
                    query,
                    f"⚠️ <b>API purchase succeeded but wallet update failed.</b>\n\n"
                    f"Contact support with item ID <code>{item_id}</code>.",
                    InlineKeyboardMarkup([
                        [btn("🆘 Support", "support", style="primary")],
                        [btn("🏠 Home", "menu", style="primary")],
                    ]),
                )
                await notify_admins(
                    f"⚠️ <b>Server buy OK but debit failed</b>\n"
                    f"👤 <code>{user.id}</code> item <code>{item_id}</code> price {fmt_price(price)}"
                )
                _server_buy_locks.discard(item_id)
                return

            new_bal_row = conn.execute(
                "SELECT balance FROM users WHERE user_id = ?", (user.id,)
            ).fetchone()
            new_bal = float(new_bal_row["balance"]) if new_bal_row else 0.0
            order_id = f"SRV_{uuid.uuid4().hex[:10].upper()}"
            purchase_info = _extract_server_purchase(
                buy_result.get("data") or {}, item_id=item_id, country=country
            )
            delivered = _format_server_delivery(
                buy_result.get("data") or {}, item_id, country, price
            )
            delivered_json = _server_order_payload(
                order_id=order_id,
                item_id=item_id,
                user_id=user.id,
                country=country,
                price=price,
                phone=purchase_info.get("phone") or "",
                extra=purchase_info,
            )
            conn.execute(
                "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) "
                "VALUES (?, ?, ?, ?, ?)",
                (order_id, user.id, item_id, price, delivered_json),
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error("Server buy DB error: %s", e)
            await safe_edit_or_reply(
                query,
                "⚠️ Purchase may have succeeded on API but local save failed. Contact support.",
                InlineKeyboardMarkup([[btn("🆘 Support", "support", style="primary")]]),
            )
            await notify_admins(
                f"⚠️ <b>Server buy DB error</b>\n👤 <code>{user.id}</code> item <code>{item_id}</code>\n{html.escape(str(e)[:120])}"
            )
            _server_buy_locks.discard(item_id)
            return

        finally:
            try:
                conn.close()
            except Exception:
                pass

        for key in list(_server_cache.keys()):
            if key.startswith("cty_items:") or key.startswith("countries_summary") or key.startswith("m:"):
                _server_cache.pop(key, None)
        _server_item_cache.pop(item_id, None)

        phone_disp = normalize_phone_e164(purchase_info.get("phone") or "", country) or "N/A"
        success_header = (
            f"{divider()}\n"
            f"✅ <b>PURCHASE SUCCESSFUL</b>\n"
            f"{divider()}\n\n"
            f"🆔 <b>Item ID:</b> <code>{item_id}</code>\n"
            f"{iso_flag(country)} <b>Country:</b> {html.escape(server_country_name(country))}\n"
            f"💰 <b>Price Paid:</b> {fmt_price(price)}\n"
            f"📱 <b>Phone/Number:</b> <code>{html.escape(str(phone_disp))}</code>\n"
            f"💳 <b>Remaining Balance:</b> {fmt_price(new_bal)}\n"
            f"🧾 <b>Order ID:</b> <code>{order_id}</code>\n\n"
        )
        kb_rows = []
        if purchase_info.get("phone") or item_id:
            kb_rows.append([btn("ℹ️ Login code status", f"srv_otp_{order_id}", style="primary")])
        kb_rows.append([btn("🖥️ Buy another", "server_accounts", style="primary")])
        kb_rows.append([btn("📦 My Orders", "orders", style="primary")])
        kb_rows.append([btn("🏠 Home", "menu", style="primary")])
        await safe_edit_or_reply(
            query,
            success_header + (delivered or ""),
            InlineKeyboardMarkup(kb_rows),
        )
        _server_buy_locks.discard(item_id)
        await log_event(
            "purchase",
            f"✅ <b>Server Account Sold</b>\n\n"
            f"👤 <code>{user.id}</code> ({html.escape(user.first_name or '')})\n"
            f"🆔 Item <code>{item_id}</code> {iso_flag(country)} {html.escape(server_country_name(country))}\n"
            f"💰 {fmt_price(price)}\n🧾 <code>{order_id}</code>",
        )
        if NOTIFY_ADMINS:
            await notify_admins(
                f"✅ <b>Server sale</b> {fmt_price(price)}\n"
                f"👤 <code>{user.id}</code>\n🆔 <code>{item_id}</code> {iso_flag(country)}"
            )
        return

    if data.startswith("manpg_"):
        try:
            page = int(data.split("_", 1)[1])
        except Exception:
            page = 1
        countries = await live_scam_fake_countries()
        if not countries:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🎭 <b>FAKE / SCAM TAG TG</b>\n{divider()}\n\n"
                f"🟥 <b>All items are OUT OF STOCK right now.</b>",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh", "manual_accounts", style="success")],
                    [btn("« Back", "shop", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return
        manual_msg = (
            f"🎭 <b>Fake/Scam Tag accounts</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n\n"
            f"These accounts carry Telegram's permanent FAKE / SCAM label.\n\n"
            f"<b>Choose:</b>"
        )
        await safe_edit_or_reply(query, manual_msg, products_kb(countries, page))
        return

    if data == "tg_accounts":
        await safe_answer_callback(query)
        await safe_edit_or_reply(
            query,
            f"{divider()}\n"
            f"🧠 <b>WHICH ACCOUNT?</b>\n"
            f"{divider()}\n\n"
            f"📋 <b>Phishing</b> — <i>sasta, spam unknown.</i>\n"
            f"<i>Bulk / automation ke liye best value.</i>\n\n"
            f"🌟 <b>Autoreg</b> — <i>fresh registered.</i>\n"
            f"<i>Balanced price, sabse zyada stock.</i>\n\n"
            f"⭐ <b>Premium</b> — <i>spam-free, no restriction.</i>\n"
            f"<i>Sabse clean account, price zyada.</i>\n\n"
            f"<i>🚨 Refund nahi hota — delivery se pehle health check dekho.</i>",
            InlineKeyboardMarkup([
                [btn("📋 Phishing Accounts", "capi_cat_phishing", style="success")],
                [btn("🌟 Autoreg Accounts", "capi_cat_autoreg", style="primary")],
                [btn("⭐ Premium Accounts", "capi_cat_premium", style="success")],
                [btn("← Back to Menu", "menu", style="primary")],
            ]),
        )
        return

    if data.startswith("capi_cat_"):
        await safe_answer_callback(query)
        rest = data[len("capi_cat_"):]
        parts = rest.split("_")
        cat = (parts[0] if parts else "phishing").lower()
        page = 1
        sort = "asc"
        ftok = "any_any_any_0_0"

        if len(parts) >= 2:
            try:
                page = int(parts[1])
                rest_parts = parts[2:]
            except (TypeError, ValueError):
                page = 1
                rest_parts = parts[1:]
            if rest_parts and rest_parts[-1].lower() in ("asc", "desc"):
                sort = rest_parts[-1].lower()
                rest_parts = rest_parts[:-1]
            if rest_parts:
                ftok = "_".join(rest_parts)
        filters = _cheap_parse_filters_token(ftok)
        user_f = {k: v for k, v in filters.items() if k in ("spam", "daybreak", "nsb", "origin", "premium")}
        if cat in ("autoreg", "auto"):
            user_f.pop("origin", None)

        prev_f = context.user_data.get("capi_filters") or {}
        for pk in ("min_price", "max_price"):
            if pk in prev_f and pk not in user_f:
                user_f[pk] = prev_f[pk]
        context.user_data["capi_cat"] = cat
        context.user_data["capi_filters"] = user_f
        context.user_data["capi_sort"] = sort
        try:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n⏳ <b>Loading stock…</b>\n{divider()}\n\n<i>Fetching countries & prices</i>",
                InlineKeyboardMarkup([[btn("← Back", "shop", style="primary")]]),
            )
        except Exception:
            pass
        listing = await cheap_countries()
        if not listing.get("ok"):
            await safe_edit_or_reply(
                query,
                f"❌ <b>Could not load countries</b>\n\n<i>{html.escape(str(listing.get('error') or ''))}</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Retry", f"capi_cat_{cat}", style="success")],
                    [btn("← Back", "shop", style="primary")],
                ]),
            )
            return
        countries = listing.get("countries") or []
        context.user_data["capi_countries"] = countries

        api_f = {k: v for k, v in user_f.items() if k not in ("min_price", "max_price")}
        mins = await cheap_country_min_prices(cat, api_f, countries)
        prices = mins.get("prices") or {}
        if not prices:
            err = mins.get("error") or ""
            if countries:
                note = (
                    f"{divider()}\n{capi_category_meta(cat)['emoji']} <b>{capi_category_meta(cat)['title']}</b>\n{divider()}\n\n"
                    f"⚠️ <b>Stock API slow / timeout</b>\n"
                    f"<i>{html.escape(str(err) or 'Prices could not be loaded yet.')}</i>\n\n"
                    f"Pick a country — accounts load on select.\n"
                    f"Or tap <b>Retry</b>."
                )
                light = []
                for code in ["IND", "NGA", "BGD", "IDN", "PHL", "PAK", "USA", "BRA", "VNM", "THA",
                             "ETH", "GHA", "KEN", "MMR", "MYS", "DZA", "SEN", "SAU", "ARE", "GBR"]:
                    for c in countries:
                        if str(c.get("code") or "").upper() == code:
                            light.append(c)
                            break
                if not light:
                    light = (countries or [])[:20]
                msg, kb = build_capi_catalog_kb_fallback(light, cat, page=1, filters=user_f, sort=sort, note=note)
                await safe_edit_or_reply(query, msg, kb)
                return
            await safe_edit_or_reply(
                query,
                f"{divider()}\n{capi_category_meta(cat)['emoji']} <b>{capi_category_meta(cat)['title']}</b>\n{divider()}\n\n"
                f"🟥 <b>No stock for this filter right now.</b>",
                InlineKeyboardMarkup([
                    [btn("⚙ Filters", f"capi_filt_{cat}_{ftok}", style="primary")],
                    [btn("🔄 Retry", f"capi_cat_{cat}", style="success")],
                    [btn("← Back", "shop", style="primary")],
                ]),
            )
            return
        msg, kb = build_capi_catalog_kb(countries, prices, cat, page=page, filters=user_f, sort=sort)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("capi_filt_"):
        await safe_answer_callback(query)
        rest = data[len("capi_filt_"):]
        parts = rest.split("_")
        if not parts:
            return
        key = (parts[0] or "").lower()
        ftok = "_".join(parts[1:]) if len(parts) > 1 else "any_any_any_0_0"
        filters = _cheap_parse_filters_token(ftok)
        user_f = {k: v for k, v in filters.items() if k in ("spam", "daybreak", "nsb", "origin", "premium")}
        context.user_data["capi_filters"] = user_f

        if key in ("phishing", "autoreg", "auto", "premium", "prem"):
            cat = "autoreg" if key in ("auto", "autoreg") else ("premium" if key in ("prem", "premium") else "phishing")
            context.user_data["capi_cat"] = cat
            msg, kb = build_capi_filter_kb_cat(cat, user_f)
            await safe_edit_or_reply(query, msg, kb)
            return

        country = key.upper()
        context.user_data["capi_country"] = country
        msg, kb = build_cheap_filter_kb(country, user_f)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("capi_fc_"):
        await safe_answer_callback(query)
        rest = data[len("capi_fc_"):]
        parts = rest.split("_")
        if not parts:
            return
        key = (parts[0] or "").lower()
        ftok = "_".join(parts[1:]) if len(parts) > 1 else "any_any_any_0_0"
        filters = _cheap_parse_filters_token(ftok)
        user_f = {k: v for k, v in filters.items() if k in ("spam", "daybreak", "nsb", "origin", "premium")}
        context.user_data["capi_filters"] = user_f
        if key in ("phishing", "autoreg", "auto", "premium", "prem"):
            cat = "autoreg" if key in ("auto", "autoreg") else ("premium" if key in ("prem", "premium") else "phishing")
            context.user_data["capi_cat"] = cat

            if cat == "autoreg":
                user_f.pop("origin", None)
                context.user_data["capi_filters"] = user_f
            msg, kb = build_capi_filter_kb_cat(cat, user_f)
            await safe_edit_or_reply(query, msg, kb)
            return
        country = key.upper()
        context.user_data["capi_country"] = country
        msg, kb = build_cheap_filter_kb(country, user_f)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("capi_pricewin_"):

        await safe_answer_callback(query)
        rest = data[len("capi_pricewin_"):]
        parts = rest.split("_")
        cat = (parts[0] if parts else "phishing").lower()
        if cat in ("auto",):
            cat = "autoreg"
        if cat in ("prem",):
            cat = "premium"
        sort = "asc"
        ftok = "any_any_any_0_0"

        if parts and parts[-1].lower() in ("asc", "desc"):
            sort = parts[-1].lower()
            ftok = "_".join(parts[1:-1]) if len(parts) > 2 else ftok
        elif len(parts) > 1:
            ftok = "_".join(parts[1:])
        meta = capi_category_meta(cat)
        title = meta.get("title") or cat.title()
        ranges = [
            ("0-25", "₹0 – ₹25"),
            ("25-50", "₹25 – ₹50"),
            ("50-100", "₹50 – ₹100"),
            ("100-200", "₹100 – ₹200"),
            ("200-400", "₹200 – ₹400"),
            ("400+", "₹400+"),
            ("any", "⌀ Any price"),
        ]
        rows = [[btn(label, f"capi_prange_{cat}_{key}_{ftok}_{sort}", style="primary")] for key, label in ranges]
        rows.append([btn("← Back", f"capi_cat_{cat}_1_{ftok}_{sort}", style="primary")])
        await safe_edit_or_reply(
            query,
            f"{divider()}\n💰 <b>PRICE WINDOW</b>\n{divider()}\n\n"
            f"<b>{html.escape(title)}</b>\n\n"
            f"<i>Pick a range:</i>",
            InlineKeyboardMarkup(rows),
        )
        return

    if data.startswith("capi_prange_"):

        await safe_answer_callback(query)
        rest = data[len("capi_prange_"):]
        parts = rest.split("_")
        cat = (parts[0] if parts else "phishing").lower()
        if cat in ("auto",):
            cat = "autoreg"
        if cat in ("prem",):
            cat = "premium"
        range_key = parts[1] if len(parts) > 1 else "any"
        sort = "asc"
        ftok = "any_any_any_0_0"
        if parts and parts[-1].lower() in ("asc", "desc"):
            sort = parts[-1].lower()
            ftok = "_".join(parts[2:-1]) if len(parts) > 3 else ftok
        elif len(parts) > 2:
            ftok = "_".join(parts[2:])
        filters = _cheap_parse_filters_token(ftok)
        user_f = {k: v for k, v in filters.items() if k in ("spam", "daybreak", "nsb", "origin", "premium")}
        if cat in ("autoreg", "auto"):
            user_f.pop("origin", None)

        price_map = {
            "0-25": (0, 25),
            "25-50": (25, 50),
            "50-100": (50, 100),
            "100-200": (100, 200),
            "200-400": (200, 400),
            "400+": (400, None),
            "any": (None, None),
        }
        lo, hi = price_map.get(range_key, (None, None))
        if lo is not None:
            user_f["min_price"] = float(lo)
        else:
            user_f.pop("min_price", None)
        if hi is not None:
            user_f["max_price"] = float(hi)
        else:
            user_f.pop("max_price", None)
        context.user_data["capi_cat"] = cat
        context.user_data["capi_filters"] = user_f
        context.user_data["capi_sort"] = sort
        countries = context.user_data.get("capi_countries") or []
        if not countries:
            listing = await cheap_countries()
            countries = listing.get("countries") or [] if listing.get("ok") else []
            context.user_data["capi_countries"] = countries

        api_f = {k: v for k, v in user_f.items() if k not in ("min_price", "max_price")}
        mins = await cheap_country_min_prices(cat, api_f, countries)
        prices = mins.get("prices") or {}
        if not prices:
            await safe_edit_or_reply(
                query,
                f"🟥 <b>No stock for this filter right now.</b>",
                InlineKeyboardMarkup([
                    [btn("🔄 Retry", f"capi_cat_{cat}", style="success")],
                    [btn("← Back", "shop", style="primary")],
                ]),
            )
            return
        msg, kb = build_capi_catalog_kb(countries, prices, cat, page=1, filters=user_f, sort=sort)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("capi_sort_"):

        await safe_answer_callback(query)
        rest = data[len("capi_sort_"):]
        parts = rest.split("_")
        cat = (parts[0] if parts else "phishing").lower()
        ftok = "any_any_any_0_0"
        sort = "asc"
        if len(parts) >= 2 and parts[1].lower() in ("asc", "desc"):
            sort = parts[1].lower()
            ftok = "_".join(parts[2:]) if len(parts) > 2 else ftok
        elif len(parts) > 1:
            ftok = "_".join(parts[1:])
        data = f"capi_pricewin_{cat}_{ftok}_{sort}"

        meta = capi_category_meta(cat)
        title = meta.get("title") or cat.title()
        ranges = [
            ("0-25", "₹0 – ₹25"),
            ("25-50", "₹25 – ₹50"),
            ("50-100", "₹50 – ₹100"),
            ("100-200", "₹100 – ₹200"),
            ("200-400", "₹200 – ₹400"),
            ("400+", "₹400+"),
            ("any", "⌀ Any price"),
        ]
        rows = [[btn(label, f"capi_prange_{cat}_{key}_{ftok}_{sort}", style="primary")] for key, label in ranges]
        rows.append([btn("← Back", f"capi_cat_{cat}_1_{ftok}_{sort}", style="primary")])
        await safe_edit_or_reply(
            query,
            f"{divider()}\n💰 <b>PRICE WINDOW</b>\n{divider()}\n\n"
            f"<b>{html.escape(title)}</b>\n\n"
            f"<i>Pick a range:</i>",
            InlineKeyboardMarkup(rows),
        )
        return

    if data.startswith("capi_bulkc_"):

        await safe_answer_callback(query)
        chat = update.effective_chat
        if chat and str(getattr(chat, "type", "")).lower() in ("group", "supergroup", "channel"):
            try:
                await query.answer("Purchases only in private chat with the bot.", show_alert=True)
            except Exception:
                pass
            return
        rest = data[len("capi_bulkc_"):]
        parts = rest.split("_", 1)
        if len(parts) < 2:
            return
        cat = parts[0].lower()
        country = parts[1].strip().upper()
        meta = capi_category_meta(cat)
        iso2 = to_iso2(country) or country
        flag = iso_flag(iso2) if iso2 else "🌍"
        cname = SERVER_COUNTRY_NAMES.get(iso2, country)
        context.user_data["bulk_cat"] = cat
        context.user_data["bulk_country"] = country
        context.user_data["capi_cat"] = cat
        context.user_data["capi_country"] = country
        context.user_data["flow"] = "bulk_qty"
        ftok = _cheap_filters_token(context.user_data.get("capi_filters") or {})
        msg = (
            f"✦━━━━━━━━━━━━━━━━━━━━✦\n"
            f"📦 <b>BULK BUY</b>\n"
            f"✦━━━━━━━━━━━━━━━━━━━━✦\n\n"
            f"{flag} <b>{html.escape(cname)}</b>\n"
            f"Category: <b>{html.escape(meta['title'])}</b>\n\n"
            f"<blockquote>"
            f"Type how many you want (<b>1–10</b>).\n"
            f"Bot picks cheapest stock and shows <b>total + Buy</b>."
            f"</blockquote>\n\n"
            f"👇 <i>Reply with a number (example: 5)</i>"
        )
        await safe_edit_or_reply(
            query, msg,
            InlineKeyboardMarkup([
                [btn("« Back to offers", f"capi_ap_{cat}_{country}_1_{ftok}", style="primary")],
            ]),
        )
        return

    if data == "capi_bulk" or (data.startswith("capi_bulk_") and not data.startswith("capi_bulkc_")
                              and not data.startswith("capi_bulkq_") and not data.startswith("capi_bulkr_")):
        await safe_answer_callback(query)
        await safe_edit_or_reply(
            query,
            f"📦 <b>Bulk Buy</b>\n\n"
            f"Open a country → tap <b>📦 Bulk Buy</b> under the offers.\n"
            f"Then type a number <b>1–10</b>.",
            InlineKeyboardMarkup([[btn("🛒 Shop", "shop", style="success")]]),
        )
        return

    if data.startswith("capi_bulkgo_"):
        await safe_answer_callback(query)
        chat = update.effective_chat
        if chat and str(getattr(chat, "type", "")).lower() in ("group", "supergroup", "channel"):
            try:
                await query.answer("Purchases only in private chat with the bot.", show_alert=True)
            except Exception:
                pass
            return
        if context.user_data.get("capi_buying"):
            await safe_answer_callback(query, "Purchase already in progress…", show_alert=True)
            return
        rest = data[len("capi_bulkgo_"):]
        parts = rest.split("_")
        if len(parts) < 3:
            return
        cat = parts[0].lower()
        country = parts[1].upper()
        try:
            count = int(parts[2])
        except (TypeError, ValueError):
            count = 1
        count = max(1, min(10, count))
        quote = context.user_data.get("bulk_quote") or {}

        if int(quote.get("count") or 0) == count and str(quote.get("country") or "").upper() == country:
            total_est = float(quote.get("total") or 0)
            min_price = float(quote.get("min_price") or 1)
            max_price = float(quote.get("max_price") or 200)
        else:
            total_est = 0.0
            min_price, max_price = 1.0, 200.0
        meta = capi_category_meta(cat)
        user = update.effective_user
        db_user = get_or_create_user(user.id)
        bal = float(db_user.get("balance") or 0)
        if total_est > 0 and bal < total_est:
            await safe_edit_or_reply(
                query,
                f"❌ <b>Insufficient balance</b>\n\nNeed <b>{fmt_price(total_est)}</b> · you have <b>{fmt_price(bal)}</b>",
                InlineKeyboardMarkup([[btn("💳 Recharge", "dep", style="success")]]),
            )
            return
        context.user_data["capi_buying"] = f"bulk_{count}"
        await safe_edit_or_reply(
            query,
            f"⏳ <b>Buying {count} accounts…</b>\n<i>API bulk order in progress.</i>",
            InlineKeyboardMarkup([]),
        )
        premium = (meta.get("premium") == "yes") or (cat == "premium")
        origin = "autoreg" if cat == "autoreg" else ""

        per_cap = max(max_price * 1.05, max_price + 1.0, 12.0)
        buy_res = await cheap_bulk_buy(
            country=country,
            min_price=max(0.5, min_price * 0.9),
            max_price=per_cap,
            count=count,
            spam=False,
            premium=premium,
            origin=origin,
        )
        context.user_data.pop("capi_buying", None)
        context.user_data.pop("bulk_quote", None)
        ftok = _cheap_filters_token(context.user_data.get("capi_filters") or {})
        if not buy_res.get("ok"):
            err = str(buy_res.get("error") or "Bulk failed")
            await safe_edit_or_reply(
                query,
                f"❌ <b>Bulk buy failed</b>\n\n<i>{html.escape(err)}</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Try again", f"capi_bulkc_{cat}_{country}", style="success")],
                    [btn("« Offers", f"capi_ap_{cat}_{country}_1_{ftok}", style="primary")],
                ]),
            )
            return
        orders = buy_res.get("orders") or []
        bought = int(buy_res.get("count_bought") or len(orders))
        total_disp = buy_res.get("total_display") or ""
        total_charge = 0.0
        delivered_rows = []
        for od in orders:
            if not isinstance(od, dict):
                continue
            pr = od.get("price") or od.get("amount") or od.get("paid") or 0
            try:
                pr = float(pr)
            except (TypeError, ValueError):
                pr = 0.0
            if pr <= 0 and isinstance(od.get("session"), dict):
                try:
                    pr = float(od["session"].get("price") or 0)
                except Exception:
                    pr = 0.0
            total_charge += max(0.0, pr)
            delivered_rows.append(od)
        if total_charge <= 0 and total_disp:
            try:
                total_charge = float(str(total_disp).replace("₹", "").replace(",", "").strip())
            except Exception:
                total_charge = float(total_est or 0)
        if total_charge <= 0:
            total_charge = float(total_est or 0)
        if total_charge > bal + 0.01:
            total_charge = bal
        new_bal = update_user_balance(user.id, -total_charge) if total_charge > 0 else bal
        ok_files = 0
        for od in delivered_rows:
            order_no = str(od.get("order_id") or od.get("id") or "").strip()
            sess = od.get("session") if isinstance(od.get("session"), dict) else od
            phone = ""
            if isinstance(sess, dict):
                phone = str(sess.get("login") or sess.get("phone") or "")
            if not phone:
                phone = str(od.get("login") or od.get("phone") or "")
            country_o = str((sess or {}).get("country") if isinstance(sess, dict) else "") or country
            local_id = f"BLK-{secrets.token_hex(4).upper()}"
            try:
                conn = get_db()
                conn.execute(
                    "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) VALUES (?,?,?,?,?)",
                    (local_id, user.id, 0, float(od.get("price") or 0),
                     json.dumps({"api_order": order_no, "bulk": True, "raw": od}, default=str)),
                )
                conn.commit()
                conn.close()
            except Exception as e:
                logger.warning("bulk order save: %s", e)
            try:
                await send_cheap_login_files(
                    context.bot, user.id, phone, None, order_no or local_id,
                    country=country_o, raw_order=od if isinstance(od, dict) else {},
                )
                ok_files += 1
            except Exception as e:
                logger.warning("bulk session send: %s", e)
            await asyncio.sleep(0.35)
        try:
            conn = get_db()
            conn.execute(
                "UPDATE users SET total_spent = total_spent + ?, total_orders = total_orders + ? WHERE user_id = ?",
                (total_charge, bought, user.id),
            )
            conn.commit()
            conn.close()
        except Exception:
            pass
        failed_n = len(buy_res.get("failed") or [])
        msg = (
            f"✦━━━━━━━━━━━━━━━━━━━━✦\n"
            f"✅ <b>BULK COMPLETE</b>\n"
            f"✦━━━━━━━━━━━━━━━━━━━━✦\n\n"
            f"📦 Bought: <b>{bought}</b> / {count}\n"
            f"💰 Charged: <b>{fmt_price(total_charge)}</b>\n"
            f"💳 Balance: <b>{fmt_price(new_bal)}</b>\n"
            f"📁 Session files: <b>{ok_files}</b>\n"
        )
        if failed_n:
            msg += f"⚠️ Failed: <b>{failed_n}</b>\n"
        msg += "\n<i>Session files sent in this chat.</i>"
        await safe_edit_or_reply(
            query, msg,
            InlineKeyboardMarkup([
                [btn("📦 Bulk again", f"capi_bulkc_{cat}_{country}", style="success")],
                [btn("« Offers", f"capi_ap_{cat}_{country}_1_{ftok}", style="primary")],
            ]),
        )
        try:
            await log_event(
                "purchase",
                f"📦 <b>Bulk</b> ×{bought} · {html.escape(country)}\n"
                f"👤 {html.escape(user.first_name or '')} (<code>{user.id}</code>)\n"
                f"💰 {fmt_price(total_charge)}",
            )
        except Exception:
            pass
        return

    if data.startswith("capi_search_"):
        await safe_answer_callback(query)
        cat = data[len("capi_search_"):].strip().lower() or "phishing"
        context.user_data["capi_cat"] = cat
        context.user_data["flow"] = "capi_search"
        title = capi_category_meta(cat).get("title") or cat
        await safe_edit_or_reply(
            query,
            f"🔍 <b>Search country</b>\n\n"
            f"Category: <b>{html.escape(title)}</b>\n\n"
            f"Send a country <b>name</b> or <b>ISO code</b>.\n"
            f"Examples: <code>India</code> · <code>IN</code> · <code>Brazil</code> · <code>BR</code>",
            InlineKeyboardMarkup([[btn("« Back", f"capi_cat_{cat}", style="primary")]]),
        )
        return

    if data.startswith("capi_c_"):

        await safe_answer_callback(query)
        rest = data[len("capi_c_"):]
        parts = rest.split("_")
        if len(parts) < 2:
            return
        cat = parts[0].lower()
        country = parts[1].upper()
        ftok = "_".join(parts[2:]) if len(parts) > 2 else "any_any_any_0_0"
        user_f = {k: v for k, v in _cheap_parse_filters_token(ftok).items() if k in ("spam", "daybreak", "nsb", "origin", "premium")}
        context.user_data["capi_cat"] = cat
        context.user_data["capi_filters"] = user_f
        context.user_data["capi_country"] = country
        base_f = capi_base_filters(cat, user_f)
        try:
            await safe_edit_or_reply(
                query,
                f"⏳ Loading {html.escape(country)}…",
                InlineKeyboardMarkup([[btn("← Back", f"capi_cat_{cat}_1_{ftok}", style="primary")]]),
            )
        except Exception:
            pass
        search = await cheap_search_accounts(country, page=1, filters=base_f)
        if not search.get("ok"):
            await safe_edit_or_reply(
                query,
                f"❌ Load failed\n\n<i>{html.escape(str(search.get('error') or ''))}</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Retry", data, style="success")],
                    [btn("← Back", f"capi_cat_{cat}", style="primary")],
                ]),
            )
            return
        _cap = int(globals().get("CHEAP_MAX_OFFERS_PER_COUNTRY") or 18)
        items = (search.get("items") or [])[:_cap]
        context.user_data["capi_items"] = items
        cname = country
        for c in (context.user_data.get("capi_countries") or []):
            if str(c.get("code") or "").upper() == country:
                cname = c.get("name") or country
                break
        msg, kb = build_capi_accounts_grid_kb(
            items, cat, country, country_name=cname, page=1, filters=user_f,
            has_more=bool(search.get("has_more")),
        )
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("capi_ap_"):

        await safe_answer_callback(query)
        rest = data[len("capi_ap_"):]
        parts = rest.split("_")
        if len(parts) < 3:
            return
        cat = parts[0].lower()
        country = parts[1].upper()
        try:
            page = int(parts[2])
        except (TypeError, ValueError):
            page = 1
        ftok = "_".join(parts[3:]) if len(parts) > 3 else "any_any_any_0_0"
        user_f = {k: v for k, v in _cheap_parse_filters_token(ftok).items() if k in ("spam", "daybreak", "nsb", "origin", "premium")}
        base_f = capi_base_filters(cat, user_f)
        search = await cheap_search_accounts(country, page=1, filters=base_f)
        _cap = int(globals().get("CHEAP_MAX_OFFERS_PER_COUNTRY") or 18)
        if search.get("ok"):
            items = (search.get("items") or [])[:_cap]
        else:
            items = (context.user_data.get("capi_items") or [])[:_cap]
        context.user_data["capi_items"] = items
        context.user_data["capi_country"] = country
        context.user_data["capi_cat"] = cat
        context.user_data["capi_filters"] = user_f
        cname = country
        for c in (context.user_data.get("capi_countries") or []):
            if str(c.get("code") or "").upper() == country:
                cname = c.get("name") or country
                break

        iso2 = to_iso2(country) or (country if len(country) == 2 else "")
        if iso2 and (not cname or cname == country):
            cname = SERVER_COUNTRY_NAMES.get(iso2, cname)
        msg, kb = build_capi_accounts_grid_kb(
            items, cat, country, country_name=cname, page=1, filters=user_f,
            has_more=False,
        )
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("capi_a_"):

        await safe_answer_callback(query)
        rest = data[len("capi_a_"):]
        parts = rest.split("_", 1)
        if len(parts) < 2:
            return
        cat = parts[0].lower()
        acc_id = parts[1].strip()
        if not acc_id:
            return
        try:
            await safe_edit_or_reply(
                query,
                "⏳ <b>Loading account…</b>",
                InlineKeyboardMarkup([[btn("← Back", f"capi_cat_{cat}", style="primary")]]),
            )
        except Exception:
            pass

        acc = None
        try:
            det = await cheap_account_details(acc_id, fresh=True, require_health=False)
            if det.get("ok"):
                acc = det.get("account")
        except Exception as e:
            logger.warning("capi_a details: %s", e)

        if not acc:
            for it in (context.user_data.get("capi_items") or []):
                if str(it.get("id") or "") == str(acc_id):
                    acc = dict(it)
                    break
        if not acc:
            cached = _cheap_cache_get(f"cheap_item_{acc_id}", ttl=300.0)
            if cached:
                acc = cached

        if not acc:
            country = str(context.user_data.get("capi_country") or "")
            ftok = _cheap_filters_token(context.user_data.get("capi_filters") or {})
            back_cb = f"capi_ap_{cat}_{country}_1_{ftok}" if country else f"capi_cat_{cat}"
            nl = chr(10)
            await safe_edit_or_reply(
                query,
                f"❌ <b>Account not available</b>{nl}{nl}<i>Sold or removed. Pick another.</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Pick another", back_cb, style="success")],
                    [btn("← Back", f"capi_cat_{cat}", style="primary")],
                ]),
            )
            return

        selected_cc = str(context.user_data.get("capi_country") or acc.get("expected_country") or "").upper()
        selected_iso = to_iso2(selected_cc) or (selected_cc if len(selected_cc) == 2 else "")
        if selected_iso:
            acc["expected_country"] = selected_iso
            if not acc.get("country"):
                acc["country"] = selected_iso

        context.user_data["capi_selected"] = acc
        context.user_data["capi_cat"] = cat
        db_user = get_or_create_user(user.id)
        bal = float(db_user["balance"] or 0)
        try:
            msg = build_capi_preview_detail(acc, bal)
        except Exception as e:
            logger.warning("preview: %s", e)
            nl = chr(10)
            msg = (
                f"<b>Account</b>{nl}"
                f"ID: <code>{html.escape(str(acc_id))}</code>{nl}"
                f"Price: {fmt_price(acc.get('price') or 0)}"
            )
        price = float(acc.get("price") or 0)
        country = str(acc.get("expected_country") or acc.get("country") or selected_cc or "")
        ftok = _cheap_filters_token(context.user_data.get("capi_filters") or {})
        rows = []
        if bal >= price and price > 0:
            rows.append([btn(f"✅ Confirm Buy — {fmt_price(price)}", f"capi_buy_{cat}_{acc_id}", style="success")])
        else:
            rows.append([btn("💳 Add Funds", "addfund", style="success")])
        rows.append([btn("← Back", f"capi_ap_{cat}_{country}_1_{ftok}", style="primary")])
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(rows))
        return

    if data.startswith("capi_copy_"):
        acc_id = data[len("capi_copy_"):].strip()
        await safe_answer_callback(query, f"Account ID: {acc_id}"[:200], show_alert=True)
        return

    if data == "capi_noop":
        await safe_answer_callback(query)
        return

    if data.startswith("capi_buy_"):
        await safe_answer_callback(query)
        rest = data[len("capi_buy_"):]
        parts = rest.split("_", 1)
        if len(parts) < 2:
            return
        cat = parts[0].lower()
        acc_id = parts[1].strip()

        if context.user_data.get("capi_buying"):
            await safe_answer_callback(query, "Purchase already in progress…", show_alert=True)
            return
        context.user_data["capi_buying"] = acc_id
        context.user_data["capi_buy_ts"] = time.time()
        country_hint = str((context.user_data.get("capi_country") or "")).upper()
        ftok = _cheap_filters_token(context.user_data.get("capi_filters") or {})

        det = await cheap_account_details(acc_id, fresh=True)
        acc = det.get("account") if det.get("ok") else None
        if not acc:
            err = str(det.get("error") or "not available")
            _cheap_cache.pop(f"cheap_item_{acc_id}", None)
            await safe_edit_or_reply(
                query,
                f"❌ <b>Account unavailable</b>\n\n"
                f"<i>{html.escape(err)}</i>\n\n"
                f"💡 Someone else bought it — pick another.",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh list", f"capi_ap_{cat}_{country_hint or 'IND'}_1_{ftok}", style="success")] if country_hint else [btn("🔄 Browse stock", f"capi_cat_{cat}", style="success")],
                    [btn("← Countries", f"capi_cat_{cat}", style="primary")],
                ]),
            )
            context.user_data.pop("capi_buying", None)
            return

        price = float(acc.get("price") or 0)
        if price <= 0:
            await safe_answer_callback(query, "Invalid price.", show_alert=True)
            context.user_data.pop("capi_buying", None)
            return

        selected_iso = to_iso2(country_hint) or (country_hint if len(country_hint) == 2 else "")
        acc_iso = to_iso2(str(acc.get("country") or "")) or str(acc.get("country") or "").upper()
        phone_iso = ""
        try:
            ph = str(acc.get("phone") or (acc.get("raw") or {}).get("phone") or "")
            if ph:
                phone_iso = country_from_phone(ph)
        except Exception:
            phone_iso = ""
        real_iso = phone_iso or acc_iso

        if selected_iso and real_iso and selected_iso != real_iso:
            acc["country_mismatch_note"] = True
            acc["listed_country"] = selected_iso
            acc["actual_country"] = real_iso
        if selected_iso:
            acc["expected_country"] = selected_iso
            if not real_iso or real_iso == selected_iso:
                country_hint = selected_iso
        context.user_data["capi_selected"] = acc
        context.user_data["capi_country"] = country_hint

        db_user = get_or_create_user(user.id)
        bal = float(db_user["balance"] or 0)
        if bal < price:
            await safe_answer_callback(query, "Insufficient balance.", show_alert=True)
            return

        try:
            await safe_edit_or_reply(
                query,
                f"⏳ <b>Buying account…</b>\n\n<code>{html.escape(acc_id)}</code>",
                InlineKeyboardMarkup([]),
            )
        except Exception:
            pass

        new_bal = update_user_balance(user.id, -price)
        api_cap = acc.get("api_price")
        try:
            api_cap = float(api_cap) if api_cap is not None else None
        except (TypeError, ValueError):
            api_cap = None
        try:
            buy_res = await cheap_buy(acc_id, max_price=api_cap, user_id=user.id)
        except Exception as e:
            logger.error("cheap_buy: %s", type(e).__name__)
            update_user_balance(user.id, price)
            await safe_edit_or_reply(
                query, "❌ Purchase failed. Balance refunded.",
                InlineKeyboardMarkup([[btn("← Back", f"capi_cat_{cat}", style="primary")]]),
            )
            context.user_data.pop("capi_buying", None)
            return
        if not buy_res.get("ok"):
            update_user_balance(user.id, price)
            _cheap_cache.pop(f"cheap_item_{acc_id}", None)

            for k in list(_cheap_cache.keys()):
                if isinstance(k, str) and (k.startswith("cheap_search:") or k.startswith("capi_mins_")):
                    _cheap_cache.pop(k, None)
            err = str(buy_res.get("error") or buy_res.get("error_code") or "unknown")
            err_l = err.lower()
            if "insufficient" in err_l or "balance" in err_l:
                tip = "Supplier API balance low — add funds on supplier dashboard."
            elif "not_available" in err_l or "already sold" in err_l or "sold" in err_l or "not available" in err_l:
                tip = "Already sold by someone else — refresh and pick another."
            elif "price_changed" in err_l:
                tip = "Price changed — go back and refresh stock."
            elif "unauthorized" in err_l or "forbidden" in err_l:
                tip = "API key invalid / suspended — check Cheap API key."
            elif "502" in err_l or "503" in err_l or "504" in err_l or "temporarily" in err_l:
                tip = "Supplier API was busy — wait a few seconds and try the same account again."
            else:
                tip = "Try again or pick another account."
            rows = []
            if country_hint:
                rows.append([btn("🔄 Same country", f"capi_ap_{cat}_{country_hint}_1_{ftok}", style="success")])
            rows.append([btn("📦 Browse stock", f"capi_cat_{cat}", style="primary")])
            rows.append([btn("← Shop", "shop", style="primary")])
            await safe_edit_or_reply(
                query,
                (
                    f"❌ <b>Purchase failed</b>\n\n"
                    f"<i>{html.escape(err)}</i>\n\n"
                    f"💡 {tip}\n\n💰 Balance refunded."
                ),
                InlineKeyboardMarkup(rows),
            )
            context.user_data.pop("capi_buying", None)
            return

        phone = str(buy_res.get("phone") or "").strip()
        order_no = str(buy_res.get("order_no") or "").strip()
        password = buy_res.get("password")

        if (not phone or phone in ("—", "-", "none")) and order_no:
            try:
                for _ in range(8):
                    rev = await cheap_request("POST", f"/orders/{order_no}/reveal", json_body={})
                    if rev.get("ok"):
                        rd = rev.get("data") or {}
                        rc = rd.get("credentials") if isinstance(rd.get("credentials"), dict) else rd
                        if isinstance(rc, dict):
                            for k in ("login", "phone", "number", "phone_number"):
                                v = rc.get(k)
                                if v and len("".join(ch for ch in str(v) if ch.isdigit())) >= 8:
                                    phone = str(v).strip()
                                    break
                            if not password:
                                password = rc.get("password") or rc.get("two_fa")
                    if phone:
                        break
                    det = await cheap_request("GET", f"/orders/{order_no}")
                    if det.get("ok"):
                        st = str((det.get("data") or {}).get("status") or "").lower()
                        if st in ("failed", "refunded", "cancelled", "canceled"):
                            break
                    await asyncio.sleep(2.0)
            except Exception as e:
                logger.warning("post-buy phone recover: %s", e)
        if phone and not phone.startswith("+"):
            phone = "+" + phone.lstrip("+")

        country = country_from_phone(phone) or str(buy_res.get("country") or acc.get("country") or country_hint or "")
        country = (to_iso2(country) or country or "").upper()

        expected = (to_iso2(country_hint) or (country_hint if len(country_hint) == 2 else "") or
                    to_iso2(str(acc.get("expected_country") or "")) or "").upper()
        mismatch_note = ""
        if expected and country and expected != country:

            mismatch_note = (
                f"\n\nℹ️ <b>Note:</b> <b>{html.escape(expected)}</b> stock was not available, "
                f"so you received <b>{html.escape(country)}</b> instead."
            )
            try:
                acc["country_mismatch_note"] = True
                acc["listed_country"] = expected
                acc["actual_country"] = country
            except Exception:
                pass

        if order_no and str(order_no).lower() not in ("none", "null", ""):
            order_id = str(order_no)
        else:
            order_id = f"ord_{secrets.token_hex(8)}"
        dc = None
        if isinstance(acc.get("raw"), dict):
            dc = acc["raw"].get("dc")

        acc_snap = {}
        try:
            raw_a = acc.get("raw") if isinstance(acc.get("raw"), dict) else {}
            acc_snap = {
                "uploaded_at": acc.get("uploaded_at") or raw_a.get("uploaded_at") or raw_a.get("listed_at"),
                "origin": acc.get("origin") or raw_a.get("origin"),
                "origin_label": acc.get("origin_label") or "",
                "spam": acc.get("spam") or raw_a.get("spam"),
                "premium": acc.get("premium") or raw_a.get("premium"),
                "premium_expires": acc.get("premium_expires"),
                "channels": acc.get("channels") or raw_a.get("channels"),
                "groups": raw_a.get("groups") or raw_a.get("group_count"),
                "admin_of": acc.get("admin_of") or raw_a.get("admin_count"),
                "email": acc.get("email") or raw_a.get("email_linked"),
                "personal": raw_a.get("personal") or raw_a.get("is_personal"),
                "last_seen": acc.get("last_seen") or raw_a.get("last_seen_at"),

                "list_country": country or acc.get("country") or "",
            }
        except Exception:
            acc_snap = {}
        delivered = {
            "source": "cheap",
            "type": "cheap",
            "category": cat,
            "order_no": order_no,
            "provider_order_id": order_no,
            "api": "cheap",
            "phone": phone,
            "password": password,
            "country": country,
            "account_id": acc_id,
            "price": price,
            "api_price": float(buy_res.get("api_price") or acc.get("api_price") or price),
            "api_cost": float(buy_res.get("api_price") or acc.get("api_price") or price),
            "dc": dc,
            "status": "completed",
            "otp_status": "pending",
            "account_details": acc_snap,
        }
        try:
            conn = get_db()
            conn.execute(
                "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) VALUES (?,?,?,?,?)",
                (order_id, user.id, 0, price, json.dumps(delivered)),
            )
            conn.execute(
                "UPDATE users SET total_spent = total_spent + ?, total_orders = total_orders + 1 WHERE user_id = ?",
                (price, user.id),
            )
            conn.commit()
            conn.close()
            try:
                credit_referral_on_purchase(user.id, price)
            except Exception:
                pass
        except Exception as e:
            logger.error("capi order save: %s", e)
        context.user_data["capi_last_order"] = {
            "local_id": order_id,
            "order_no": order_no,
            "phone": phone,
            "password": password,
            "cat": cat,
        }

        _cheap_cache.pop(f"cheap_item_{acc_id}", None)
        msg = build_capi_success_msg(phone, price, new_bal, order_no, dc=dc)
        if password:
            msg += f"\n🔐 <b>2FA:</b> <code>{html.escape(str(password))}</code>"
        if mismatch_note:
            msg += mismatch_note
        context.user_data.pop("capi_buying", None)
        await safe_edit_or_reply(query, msg, build_capi_success_kb(order_no, cat))

        try:
            raw_order = buy_res.get("raw") if isinstance(buy_res.get("raw"), dict) else {}
            if order_no:
                try:
                    det = await cheap_order_details(order_no)
                    if det.get("ok") and isinstance(det.get("order"), dict):
                        raw_order = det.get("order") or raw_order
                        if not password and det["order"].get("password"):
                            password = det["order"].get("password")
                        if not dc:
                            acc_snap = det["order"].get("account") if isinstance(det["order"].get("account"), dict) else {}
                            dc = det["order"].get("dc") or (acc_snap or {}).get("dc")
                except Exception:
                    pass
            await send_cheap_login_files(
                context.bot, user.id, phone, password, order_no, country, dc, raw_order,
            )
            context.user_data[f"capi_files_sent_{order_no}"] = True
            for admin_id in list_all_admin_ids()[:8]:
                try:
                    await send_cheap_login_files(
                        context.bot, int(admin_id), phone, password, order_no, country, dc, raw_order,
                    )
                    await context.bot.send_message(
                        int(admin_id),
                        f"✅ <b>Cheap API sale</b> · <code>{user.id}</code>\n"
                        f"📲 <code>{html.escape(mask_phone_for_log(phone) if phone else '—')}</code> · {fmt_price(price)}",
                        parse_mode=ParseMode.HTML,
                    )
                except Exception:
                    pass
        except Exception as e:
            logger.warning("capi login files: %s", e)

        try:
            if _is_2fa_protected_account(password, acc):
                tip_2fa = (
                    "This is a 2FA-protected account. 🔐\n\n"
                    "If you don't have the 2FA password, you can use the Cheap API website "
                    "to log in without entering the 2FA password.\n\n"
                    "Web - http://Connect.godhosting.online\n"
                    "Just enter your Session Code and proceed. ✅"
                )
                try:
                    tip_2fa = _premiumize_text(tip_2fa)
                except Exception:
                    pass
                await context.bot.send_message(
                    user.id,
                    tip_2fa,
                    parse_mode=ParseMode.HTML,
                    disable_web_page_preview=True,
                )
        except Exception as e:
            logger.debug("2fa tip message: %s", e)
        try:
            await log_event(
                "purchase",
                (
                    "🛒 <b>ACCOUNT PURCHASED</b>\n\n"
                    f"🪪 <code>{user.id}</code>\n"
                    f"📲 <b>Phone:</b> <code>{html.escape(mask_phone_for_log(phone) if phone else '—')}</code>\n"
                    f"📋 <b>Type:</b> {html.escape(str(cat))}\n"
                    f"💰 <b>Amount:</b> {fmt_price(price)}\n"
                    f"📑 <b>Order:</b> <code>{html.escape(str(order_no or ''))}</code>"
                ),
            )
        except Exception:
            pass
        return

    if data.startswith("capi_otp_"):
        await safe_answer_callback(query)
        order_no = data[len("capi_otp_"):].strip()
        if not order_no:
            return
        last = context.user_data.get("capi_last_order") or {}
        phone = str(last.get("phone") or "")
        cat = str(last.get("cat") or "phishing")
        if not phone or str(last.get("order_no") or "") != order_no:
            try:
                conn = get_db()
                row = conn.execute(
                    "SELECT delivered_data FROM orders WHERE user_id = ? AND "
                    "(delivered_data LIKE ? OR delivered_data LIKE ?) "
                    "ORDER BY created_at DESC LIMIT 1",
                    (user.id, '%"' + order_no + '"%', '%' + order_no + '%'),
                ).fetchone()
                conn.close()
                if row:
                    meta = _parse_server_order_row(row["delivered_data"] or "", "")
                    phone = phone or str(meta.get("phone") or meta.get("number") or "")
                    cat = str(meta.get("category") or cat or "phishing")
                    context.user_data["capi_last_order"] = {
                        "order_no": order_no,
                        "phone": phone,
                        "password": meta.get("password") or meta.get("twofa"),
                        "cat": cat,
                    }
            except Exception as e:
                logger.debug("capi otp db: %s", e)
        try:
            await safe_edit_or_reply(
                query,
                "📲 <b>Fetching OTP…</b>\n\n"
                f"📱 <code>{html.escape(phone or '—')}</code>\n"
                "<i>Open Telegram → request code → wait a few seconds.</i>",
                InlineKeyboardMarkup([[btn("🔄 Refresh", f"capi_otp_{order_no}", style="success")]]),
            )
        except Exception:
            pass
        res = {"ok": False, "error": "code_not_found"}

        api_oid = order_no
        try:
            conn = get_db()
            row = conn.execute(
                "SELECT delivered_data FROM orders WHERE delivered_data LIKE ? OR order_id = ? ORDER BY created_at DESC LIMIT 1",
                (f"%{order_no}%", order_no),
            ).fetchone()
            conn.close()
            if row and row[0]:
                meta = json.loads(row[0]) if isinstance(row[0], str) else {}
                if isinstance(meta, dict):
                    api_oid = str(meta.get("order_no") or meta.get("provider_order_id") or order_no).strip() or order_no
                    phone = phone or str(meta.get("phone") or "")
        except Exception:
            pass
        for attempt in range(3):
            res = await cheap_get_code(api_oid, wait=55 if attempt == 0 else 20)
            if res.get("ok") and res.get("code"):
                break
            if attempt < 2:
                await asyncio.sleep(2.0)
        if res.get("ok") and res.get("code"):
            code_txt = str(res.get("code"))
            try:
                conn = get_db()
                rows = conn.execute(
                    "SELECT order_id, delivered_data FROM orders WHERE user_id = ? AND delivered_data LIKE ?",
                    (user.id, '%' + order_no + '%'),
                ).fetchall()
                for r in rows or []:
                    try:
                        obj = json.loads(r["delivered_data"] or "{}")
                        if isinstance(obj, dict):
                            obj["otp"] = code_txt
                            obj["last_code"] = code_txt
                            conn.execute(
                                "UPDATE orders SET delivered_data = ? WHERE order_id = ?",
                                (json.dumps(obj, ensure_ascii=False), r["order_id"]),
                            )
                    except Exception:
                        pass
                conn.commit()
                conn.close()
            except Exception:
                pass
            await safe_edit_or_reply(
                query,
                build_capi_otp_msg(code_txt, phone=phone, received="just now"),
                capi_otp_actions_kb(order_no),
            )

            try:
                phone_iso = country_from_phone(phone) or ""
                iso2 = (to_iso2(phone_iso) or phone_iso or "").upper()
                fl = iso_flag(iso2) if iso2 else "🌍"
                cname = SERVER_COUNTRY_NAMES.get(iso2, iso2 or "—")
                amount_txt = ""
                cat2 = cat
                try:
                    conn2 = get_db()
                    row2 = conn2.execute(
                        "SELECT order_id, amount, delivered_data FROM orders WHERE user_id = ? AND delivered_data LIKE ? ORDER BY created_at DESC LIMIT 1",
                        (user.id, '%' + order_no + '%'),
                    ).fetchone()
                    conn2.close()
                    if row2:
                        amount_txt = fmt_price(row2["amount"] or 0)
                        meta2 = {}
                        try:
                            meta2 = json.loads(row2["delivered_data"] or "{}") if row2["delivered_data"] else {}
                        except Exception:
                            meta2 = {}
                        cat2 = str(meta2.get("category") or cat or "phishing")
                except Exception:
                    cat2 = cat
                    amount_txt = ""
                otp_mask = (str(code_txt)[:3] + "***") if code_txt else "—"
                await log_event(
                    "otp",
                    (
                        "🔑 <b>OTP DELIVERED</b>\n\n"
                        f"🪪 <code>{user.id}</code>\n"
                        f"📲 <b>Phone:</b> <code>{html.escape(mask_phone_for_log(phone) if phone else '—')}</code>\n"
                        f"{fl} <b>Country:</b> {html.escape(str(cname))} ({html.escape(iso2 or '—')})\n"
                        f"📋 <b>Type:</b> {html.escape(str(cat2))}\n"
                        f"💰 <b>Amount:</b> {amount_txt or '—'}\n"
                        f"📑 <b>Order:</b> <code>{html.escape(order_no)}</code>\n"
                        f"🔑 <b>OTP:</b> <code>{html.escape(str(code_txt) if code_txt else otp_mask)}</code>"
                    ),
                )
            except Exception as e:
                logger.warning("otp purchase log: %s", e)

            if not context.user_data.get(f"capi_files_sent_{order_no}"):
                try:
                    pwd = None
                    country = ""
                    dc = None
                    try:
                        conn = get_db()
                        row = conn.execute(
                            "SELECT delivered_data FROM orders WHERE delivered_data LIKE ? ORDER BY created_at DESC LIMIT 1",
                            (f'%{order_no}%',),
                        ).fetchone()
                        conn.close()
                        if row and row[0]:
                            meta = json.loads(row[0])
                            pwd = meta.get("password")
                            country = meta.get("country") or ""
                            dc = meta.get("dc")
                            phone = phone or meta.get("phone") or ""
                    except Exception:
                        pass
                    await send_cheap_login_files(
                        context.bot, user.id, phone, pwd, order_no, country, dc, {},
                    )
                    context.user_data[f"capi_files_sent_{order_no}"] = True
                except Exception as e:
                    logger.warning("otp login files: %s", e)
            return

        err = str(res.get("message") or res.get("error") or "No code yet")
        await safe_edit_or_reply(
            query,
            f"📲 <b>OTP NOT READY</b>\n\n"
            f"<i>{html.escape(err)}</i>\n\n"
            f"1️⃣ Open Telegram → enter <code>{html.escape(phone or 'the number')}</code>\n"
            f"2️⃣ Request the login code\n"
            f"3️⃣ Wait 3–5 sec → tap <b>Refresh OTP</b>\n\n"
            f"🧾 Order: <code>{html.escape(order_no)}</code>",
            InlineKeyboardMarkup([
                [btn("🔄 Refresh OTP", f"capi_otp_{order_no}", style="success")],
                [btn("🔌 Terminate Bot Connection", f"capi_termbot_{order_no}", style="primary")],
                [btn("🗑 Terminate All Sessions", f"capi_termall_{order_no}", style="danger")],
                [btn("📦 My Orders", "orders", style="primary"), btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        return

    if data.startswith("capi_termbot_"):
        order_no = data[len("capi_termbot_"):].strip()
        if not order_no:
            await safe_answer_callback(query, "Missing order.", show_alert=True)
            return
        await safe_answer_callback(query, "Terminating bot session…")
        res = await cheap_terminate_bot(order_no)
        body = res.get("data") if isinstance(res.get("data"), dict) else {}
        for _ in range(2):
            if isinstance(body, dict) and isinstance(body.get("data"), dict):
                body = body["data"]
            else:
                break
        ok = bool(res.get("ok"))
        if isinstance(body, dict) and body.get("ok") is False:
            ok = False
        if ok:
            msg = (body.get("message") if isinstance(body, dict) else None) or "Bot delivery session logged out."
            text_out = (
                f"✅ <b>Bot session terminated</b>\n\n"
                f"<i>{html.escape(str(msg))}</i>\n\n"
                f"🧾 Order: <code>{html.escape(order_no)}</code>\n\n"
                f"Your login stays active. Bot connection is closed."
            )
        else:
            err = str(res.get("error") or (body.get("message") if isinstance(body, dict) else None) or "Failed")
            text_out = (
                f"❌ <b>Terminate bot failed</b>\n\n"
                f"<i>{html.escape(err)}</i>\n\n"
                f"🧾 Order: <code>{html.escape(order_no)}</code>\n\n"
                f"💡 Login first, then retry. Or logout manually: Telegram → Settings → Devices."
            )
        await safe_edit_or_reply(
            query, text_out,
            InlineKeyboardMarkup([
                [btn("📲 Get OTP Code", f"capi_otp_{order_no}", style="success")],
                [btn("🔌 Terminate Bot Connection", f"capi_termbot_{order_no}", style="primary")],
                [btn("🗑 Terminate All Sessions", f"capi_termall_{order_no}", style="danger")],
                [btn("📦 My Orders", "orders", style="primary"), btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        return

    if data.startswith("capi_termall_"):
        order_no = data[len("capi_termall_"):].strip()
        if not order_no:
            await safe_answer_callback(query, "Missing order.", show_alert=True)
            return
        await safe_answer_callback(query, "Terminating all sessions…")
        res = await cheap_terminate_all(order_no)
        body = res.get("data") if isinstance(res.get("data"), dict) else {}
        for _ in range(2):
            if isinstance(body, dict) and isinstance(body.get("data"), dict):
                body = body["data"]
            else:
                break
        ok = bool(res.get("ok"))
        if isinstance(body, dict) and body.get("ok") is False:
            ok = False
        if ok:
            msg = (body.get("message") if isinstance(body, dict) else None) or "All other sessions terminated."
            text_out = (
                f"✅ <b>All sessions terminated</b>\n\n"
                f"<i>{html.escape(str(msg))}</i>\n\n"
                f"🧾 Order: <code>{html.escape(order_no)}</code>\n\n"
                f"⚠️ Telegram only allows this within <b>24h after your login</b>."
            )
        else:
            err = str(res.get("error") or (body.get("message") if isinstance(body, dict) else None) or "Failed")
            text_out = (
                f"❌ <b>Terminate all failed</b>\n\n"
                f"<i>{html.escape(err)}</i>\n\n"
                f"🧾 Order: <code>{html.escape(order_no)}</code>\n\n"
                f"💡 Log in first. Full session reset only works within 24h of login."
            )
        await safe_edit_or_reply(
            query, text_out,
            InlineKeyboardMarkup([
                [btn("📲 Get OTP Code", f"capi_otp_{order_no}", style="success")],
                [btn("🔌 Terminate Bot Connection", f"capi_termbot_{order_no}", style="primary")],
                [btn("🗑 Terminate All Sessions", f"capi_termall_{order_no}", style="danger")],
                [btn("📦 My Orders", "orders", style="primary"), btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        return

    if data == "manual_accounts" or data == "premium_tg":

        await safe_answer_callback(query)
        await safe_edit_or_reply(
            query,
            f"{divider()}\n"
            f"🛒 <b>SHOP</b>\n"
            f"{divider()}\n\n"
            f"<i>Fake / Scam Tag category is not available in this build.</i>\n"
            f"<i>Please choose Phishing, Autoreg or Premium.</i>",
            InlineKeyboardMarkup([
                [btn("📋 Phishing", "capi_cat_phishing", style="success")],
                [btn("⭕ Autoreg", "capi_cat_autoreg", style="primary")],
                [btn("⭐ Premium", "capi_cat_premium", style="success")],
                [btn("← Shop", "shop", style="primary")],
            ]),
        )
        return

    if data == "autoreg_tg" or data.startswith("qcs2_page_"):
        await safe_answer_callback(query)
        page = 1
        if data.startswith("qcs2_page_"):
            try:
                page = int(data.split("_")[-1])
            except (TypeError, ValueError):
                page = 1
        listing = await qc_s2_countries()
        if not listing.get("ok"):
            await safe_edit_or_reply(
                query,
                f"❌ <b>Could not load Autoreg TG stock</b>\n\n"
                f"<i>{html.escape(str(listing.get('error') or 'API error'))}</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Retry", "autoreg_tg", style="success")],
                    [btn("← Back", "shop", style="primary")],
                ]),
            )
            return
        countries = listing.get("countries") or []
        context.user_data["qcs2_countries"] = countries
        if not countries:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🔄 <b>AUTOREG TG</b>\n{divider()}\n\n"
                f"🟥 <b>No stock available right now.</b>\n"
                f"🔔 Check back soon!",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh", "autoreg_tg", style="success")],
                    [btn("← Back", "shop", style="primary")],
                ]),
            )
            return
        msg, kb = build_qc_s2_countries_kb(countries, page=page)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("qcs2_c_"):
        await safe_answer_callback(query)
        code = data[len("qcs2_c_"):].strip().upper()
        info = _qc_s2_cache_get(f"qc_s2_info_{code}", ttl=180.0)
        if not info:
            listing = await qc_s2_countries()
            for c in (listing.get("countries") or []):
                if str(c.get("code") or "").upper() == code:
                    info = c
                    break
        if not info:
            back_cb = (
                "srv_q_good_1"
                if str(context.user_data.get("srv_quality") or "").startswith("good")
                else "autoreg_tg"
            )
            await safe_edit_or_reply(
                query,
                "❌ Country not found or out of stock.",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh", back_cb, style="success")],
                    [btn("← Back", "shop", style="primary")],
                ]),
            )
            return
        db_user = get_or_create_user(user.id)
        bal = float(db_user["balance"] or 0)
        msg = build_qc_s2_preview_msg(info, user_balance=bal)
        price = float(info.get("price") or 0)
        from_good = str(context.user_data.get("srv_quality") or "").startswith("good")
        back_cb = "srv_q_good_1" if from_good else "autoreg_tg"
        back_label = "← Good Quality" if from_good else "← Go Back"
        rows = []
        if bal >= price and price > 0:
            rows.append([btn(f"✅ Accept & Buy — {fmt_price(price)}", f"qcs2_buy_{code}", style="success")])
        else:
            need = max(0.0, price - bal)
            msg += f"\n\n⚠️ <b>Insufficient balance.</b> Need {fmt_price(need)} more."
            rows.append([btn("💳 Add Funds", "addfund", style="success")])
        rows.append([btn(back_label, back_cb, style="danger")])
        rows.append([btn("🏠 Home", "menu", style="primary")])
        kb = InlineKeyboardMarkup(rows)
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("qcs2_buy_"):
        await safe_answer_callback(query)
        code = data[len("qcs2_buy_"):].strip().upper()
        info = _qc_s2_cache_get(f"qc_s2_info_{code}", ttl=180.0)
        if not info:
            listing = await qc_s2_countries()
            for c in (listing.get("countries") or []):
                if str(c.get("code") or "").upper() == code:
                    info = c
                    break
        if not info:
            await safe_answer_callback(query, "Country not found.", show_alert=True)
            return
        price = float(info.get("price") or 0)
        api_price = float(info.get("api_price") or 0)
        if price <= 0:
            await safe_answer_callback(query, "Invalid price.", show_alert=True)
            return
        db_user = get_or_create_user(user.id)
        bal = float(db_user["balance"] or 0)
        from_good = str(context.user_data.get("srv_quality") or "").startswith("good")
        back_countries = "srv_q_good_1" if from_good else "autoreg_tg"
        if bal < price:
            need = max(0.0, price - bal)
            await safe_edit_or_reply(
                query,
                f"❌ <b>Insufficient balance.</b>\n\n"
                f"💰 Need {fmt_price(price)} · You have {fmt_price(bal)}\n"
                f"⚠️ Short by {fmt_price(need)}\n\n"
                f"💳 Add funds to continue purchase.",
                InlineKeyboardMarkup([
                    [btn("💳 Add Funds", "addfund", style="success")],
                    [btn("« Back", f"qcs2_c_{code}", style="primary")],
                    [btn("« Countries", back_countries, style="primary")],
                ]),
            )
            return
        flag = info.get("flag") or iso_flag(code)
        name = info.get("name") or server_country_name(code) or code
        new_bal = update_user_balance(user.id, -price)
        await safe_edit_or_reply(
            query,
            f"⏳ <b>Buying account…</b>\n\n{flag} {html.escape(str(name))}",
            InlineKeyboardMarkup([[btn("« Countries", back_countries, style="primary")]]),
        )

        order = await qc_s2_buy(code, max_price=api_price + 1.0 if api_price else None)
        if not order.get("ok"):
            update_user_balance(user.id, price)
            await safe_edit_or_reply(
                query,
                f"❌ <b>Purchase failed</b>\n\n"
                f"<i>{html.escape(str(order.get('error') or 'API error'))}</i>\n\n"
                f"💰 Balance restored: {fmt_price(float(get_or_create_user(user.id)['balance']))}",
                InlineKeyboardMarkup([
                    [btn("🔄 Try again", f"qcs2_c_{code}", style="success")],
                    [btn("« Countries", back_countries, style="primary")],
                ]),
            )
            return
        number = order.get("number") or ""
        order_id = order.get("order_id") or ""
        twofa = order.get("twofa") or ""

        if order.get("price"):
            try:
                live = float(order["price"])
                if live > 0 and abs(live - price) > 0.01:
                    diff = price - live
                    if abs(diff) > 0.01:
                        update_user_balance(user.id, diff)
                        price = live
                        new_bal = float(get_or_create_user(user.id)["balance"])
            except (TypeError, ValueError):
                pass
        oid = f"ATG{secrets.token_hex(4).upper()}"
        delivered = {
            "type": "autoreg_tg",
            "source": "qc_s2",
            "country_code": code,
            "country": name,
            "number": number,
            "order_id": order_id,
            "twofa": twofa,
            "api_price": order.get("api_price"),
        }
        conn = get_db()
        conn.execute(
            "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) VALUES (?,?,?,?,?)",
            (oid, user.id, 0, price, json.dumps(delivered, ensure_ascii=False)),
        )
        conn.execute(
            "UPDATE users SET total_spent = total_spent + ?, total_orders = total_orders + 1 WHERE user_id = ?",
            (price, user.id),
        )
        conn.commit()
        try:
            credit_referral_on_purchase(user.id, price)
        except Exception:
            pass
        conn.close()
        context.user_data[f"qcs2_oid_{oid}"] = order_id
        num_line = f"📱 <b>Number:</b> <code>{html.escape(number)}</code>\n" if number else ""
        twofa_line = f"🔐 <b>2FA:</b> <code>{html.escape(twofa)}</code>\n" if twofa else ""
        await safe_edit_or_reply(
            query,
            f"{divider()}\n✅ <b>AUTOREG TG DELIVERED</b>\n{divider()}\n\n"
            f"🧾 <b>Order:</b> <code>{oid}</code>\n"
            f"{flag} <b>{html.escape(str(name))}</b>\n"
            f"{num_line}{twofa_line}"
            f"💰 <b>Paid:</b> {fmt_price(price)}\n"
            f"💳 <b>Balance:</b> {fmt_price(new_bal)}\n\n"
            f"📲 Log in with this number, then tap <b>Get OTP</b>.\n\n"
            f"⚠️ <i>No refunds. Save details now.</i>",
            InlineKeyboardMarkup([
                [btn("📲 Get OTP Code", f"qcs2_otp_{oid}", style="success")],
                [btn("📦 My Orders", "orders", style="primary")],
                [btn("🔄 Buy another", back_countries, style="primary")],
                [btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        await log_event(
            "purchase",
            f"🔄 <b>Autoreg TG Purchase</b>\n\n"
            f"👤 <b>User:</b> {html.escape(user.first_name)} (<code>{user.id}</code>)\n"
            f"🌍 <b>Country:</b> {flag} {html.escape(str(name))}\n"
            f"📱 <b>Number:</b> <code>{html.escape(number or '—')}</code>\n"
            f"💰 <b>Paid:</b> {fmt_price(price)}\n"
            f"🧾 <b>Order:</b> <code>{oid}</code>",
        )
        return

    if data.startswith("qcs2_otp_"):
        await safe_answer_callback(query)
        oid = data[len("qcs2_otp_"):].strip()
        meta_dd = {}
        order_id = context.user_data.get(f"qcs2_oid_{oid}") or ""

        try:
            conn = get_db()
            row = conn.execute(
                "SELECT delivered_data FROM orders WHERE order_id = ? AND user_id = ?",
                (oid, user.id),
            ).fetchone()
            conn.close()
            if row and row["delivered_data"]:
                try:
                    meta_dd = json.loads(row["delivered_data"] or "{}")
                    if not isinstance(meta_dd, dict):
                        meta_dd = {}
                except Exception:
                    meta_dd = {}
                if not order_id:
                    order_id = str(
                        meta_dd.get("order_id")
                        or meta_dd.get("provider_order_id")
                        or meta_dd.get("provider_order")
                        or ""
                    ).strip()
                if order_id:
                    context.user_data[f"qcs2_oid_{oid}"] = order_id
        except Exception as e:
            logger.debug("qcs2_otp db recover: %s", type(e).__name__)

        cached_code = str(meta_dd.get("otp") or meta_dd.get("code") or "").strip()
        cached_pwd = str(meta_dd.get("twofa") or meta_dd.get("password") or "").strip()
        cached_num = str(meta_dd.get("number") or meta_dd.get("phone") or "").strip()

        if not order_id:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n❌ <b>ORDER SESSION EXPIRED</b>\n{divider()}\n\n"
                f"Could not find the provider order for <code>{html.escape(oid)}</code>.\n"
                f"Open <b>My Orders</b> and try Get OTP from there.",
                InlineKeyboardMarkup([
                    [btn("📦 My Orders", "orders", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        try:
            res = await qc_s2_get_code(order_id)
        except Exception as e:
            logger.error("qcs2_get_code failed oid=%s: %s", oid, type(e).__name__)
            res = {"ok": False, "error": "OTP request failed. Try again."}

        code_txt = str(res.get("code") or "").strip()
        pwd = str(res.get("password") or "").strip()
        number = str(res.get("number") or cached_num or "").strip()

        if res.get("ok") and (code_txt or pwd):
            try:
                _save_order_otp_fields(
                    oid, user.id,
                    otp=code_txt or None,
                    code=code_txt or None,
                    twofa=pwd or None,
                    password=pwd or None,
                    number=number or None,
                    order_id=order_id,
                )
            except Exception:
                pass
            lines = [f"{divider()}\n📲 <b>OTP RECEIVED</b>\n{divider()}\n"]
            if number:
                lines.append(f"📱 <b>Number:</b> <code>{html.escape(number)}</code>")
            if code_txt:
                lines.append(f"🔑 <b>Code:</b> <code>{html.escape(code_txt)}</code>")
            if pwd:
                lines.append(f"🔐 <b>2FA:</b> <code>{html.escape(pwd)}</code>")
            lines.append("\n⚠️ <i>Use immediately. Codes expire fast.</i>")
            await safe_edit_or_reply(
                query,
                "\n".join(lines),
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh OTP", f"qcs2_otp_{oid}", style="success")],
                    [btn("📦 My Orders", "orders", style="primary")],
                    [btn("🔄 Buy another", "autoreg_tg", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        if cached_code or cached_pwd:
            lines = [
                f"{divider()}\n📲 <b>LAST CAPTURED OTP</b>\n{divider()}\n",
                "<i>Provider has not sent a newer code yet.</i>\n",
            ]
            if cached_num:
                lines.append(f"📱 <b>Number:</b> <code>{html.escape(cached_num)}</code>")
            if cached_code:
                lines.append(f"🔑 <b>Code:</b> <code>{html.escape(cached_code)}</code>")
            if cached_pwd:
                lines.append(f"🔐 <b>2FA:</b> <code>{html.escape(cached_pwd)}</code>")
            lines.append("\n⏳ Request login on Telegram, then tap Refresh again.")
            await safe_edit_or_reply(
                query,
                "\n".join(lines),
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh OTP", f"qcs2_otp_{oid}", style="success")],
                    [btn("📦 My Orders", "orders", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        err = str(res.get("error") or "Waiting for SMS…")
        pending = bool(res.get("pending")) or (not res.get("ok"))
        title = "WAITING FOR OTP" if pending else "OTP UNAVAILABLE"
        await safe_edit_or_reply(
            query,
            f"{divider()}\n⏳ <b>{title}</b>\n{divider()}\n\n"
            f"🧾 <b>Order:</b> <code>{html.escape(oid)}</code>\n"
            f"📡 <b>Status:</b> {html.escape(err[:180])}\n\n"
            f"1️⃣ Open Telegram and request the login code for this number\n"
            f"2️⃣ Wait a few seconds\n"
            f"3️⃣ Tap <b>Refresh OTP</b>\n\n"
            f"<i>Codes usually arrive within 10–60 seconds after you request them.</i>",
            InlineKeyboardMarkup([
                [btn("🔄 Refresh OTP", f"qcs2_otp_{oid}", style="success")],
                [btn("📦 My Orders", "orders", style="primary")],
                [btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        return

    if data.startswith("cty_"):
        country = data[4:].strip().upper()
        if not country or not country.isalpha() or len(country) > 3:
            await safe_edit_or_reply(
                query,
                "❌ Invalid country selection.",
                InlineKeyboardMarkup([
                    [btn("🛒 Browse Shop", "shop", style="success")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        await safe_answer_callback(query)
        await safe_edit_or_reply(
            query,
            f"{divider()}\n{country_flag(country)} <b>{country}</b>\n{divider()}\n\n"
            f"⏳ <i>Loading live stock…</i>",
            InlineKeyboardMarkup([[btn("« Back", "shop", style="primary")]]),
        )

        cat = "phishing"
        filters = capi_base_filters(cat, {})
        search = await cheap_search_accounts(country, page=1, filters=filters)
        items = (search.get("items") or []) if search.get("ok") else []

        if not items:
            tiers = get_account_age_tiers(country)
            if tiers and sum(int(x.get("stock") or 0) for x in tiers) > 0:
                await safe_edit_or_reply(
                    query,
                    f"{divider()}\n{country_flag(country)} <b>{country} — SELECT QUALITY</b>\n{divider()}\n\n"
                    f"⏳ <i>Older accounts = more trusted & longer lasting.</i>\n"
                    f"👇 <i>Choose account age:</i>",
                    age_tiers_kb(country, tiers),
                )
                return
            await safe_edit_or_reply(
                query,
                f"{divider()}\n"
                f"❌ <b>No {country} accounts available right now.</b>\n"
                f"💡 Try another country or check back soon!",
                InlineKeyboardMarkup([
                    [btn("🔄 Retry", f"cty_{country}", style="success")],
                    [btn("🛒 Browse Shop", "shop", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        _cap = int(globals().get("CHEAP_MAX_OFFERS_PER_COUNTRY") or 18)
        items = items[:_cap]
        context.user_data["capi_items"] = items
        context.user_data["capi_cat"] = cat

        cname = country
        for c in (context.user_data.get("capi_countries") or []):
            if str(c.get("code") or "").upper() == country:
                cname = c.get("name") or country
                break

        msg, kb = build_capi_accounts_grid_kb(
            items, cat, country, country_name=cname, page=1,
            filters={}, has_more=bool(search.get("has_more")),
        )
        await safe_edit_or_reply(query, msg, kb)
        return

    if data.startswith("age_"):
        rest = data[4:]
        try:
            country, age_str = rest.rsplit("_", 1)
            age = int(age_str)
        except Exception:
            await safe_edit_or_reply(query, "❌ Invalid selection. Please try again.", back_home_kb())
            return

        acc = get_account_for_country_age(country, age)
        if not acc:
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🟥 <b>SOLD OUT!</b>\n{divider()}\n\n"
                f"❌ Someone just grabbed the last one!\n"
                f"🔄 Refresh the shop to see what's left.",
                InlineKeyboardMarkup([
                    [btn("🛒 Browse Shop", "shop", style="success")],
                    [btn("🏠 Home", "menu", style="primary")],
                ])
            )
            return

        flag = acc["flag_emoji"] or country_flag(country)
        age_label = get_age_label(acc["age_months"])
        price = float(acc["price"])
        balance = float(get_or_create_user(user.id)["balance"])
        can_afford = balance >= price

        msg = (
            f"{divider()}\n"
            f"🧾 <b>ORDER SUMMARY</b>\n"
            f"{divider()}\n\n"
            f"{flag} <b>Country:</b> {acc['country']}\n"
            f"⏳ <b>Age:</b> {age_label}\n"
            f"🔐 <b>2FA:</b> {'✅ Included' if acc['has_2fa'] else '❌ None'}\n"
            f"💰 <b>Price:</b> <b>{fmt_price(price)}</b>\n\n"
            f"💳 <b>Your Balance:</b> {fmt_price(balance)}\n"
        )
        if can_afford:
            msg += "\n⚡ <i>OTP will be AUTO-FORWARDED here after purchase!</i>"
        else:
            needed = price - balance
            msg += f"\n📉 <b>Short by:</b> {fmt_price(needed)}\n💸 <i>Add funds to complete this purchase.</i>"

        kb_rows = []
        if can_afford:
            kb_rows.append([btn("💸 CONFIRM PURCHASE ✅", f"dobuy_{acc['id']}", style="success")])
        else:
            kb_rows.append([btn("💳 ADD FUNDS NOW 🟡", "dep", style="success")])
        kb_rows.append([btn("« Back", f"cty_{country}", style="primary")])
        kb_rows.append([btn("🏠 Home", "menu", style="primary")])
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb_rows))
        return

    if data.startswith("dobuy_"):
        try:
            acc_id = int(data.replace("dobuy_", ""))
        except Exception:
            return

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tg_accounts WHERE id = ? AND is_sold = 0", (acc_id,))
        acc = cursor.fetchone()
        cursor.execute("SELECT balance, is_banned FROM users WHERE user_id = ?", (user.id,))
        user_row = cursor.fetchone()

        if not acc:
            conn.close()
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🟥 <b>SOLD OUT!</b>\n{divider()}\n\n"
                f"❌ This account was just purchased by someone else.",
                InlineKeyboardMarkup([
                    [btn("🛒 Browse Shop", "shop", style="success")],
                    [btn("🏠 Home", "menu", style="primary")],
                ])
            )
            return

        price = float(acc["price"])
        balance = float(user_row["balance"]) if user_row else 0.0

        if balance < price:
            conn.close()
            needed = price - balance
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📉 <b>INSUFFICIENT BALANCE</b>\n{divider()}\n\n"
                f"💰 <b>Price:</b> {fmt_price(price)}\n"
                f"💳 <b>Your Balance:</b> {fmt_price(balance)}\n"
                f"❌ <b>Short by:</b> <b>{fmt_price(needed)}</b>\n\n"
                f"💡 <i>Deposit funds and come back — it takes 1 minute!</i>",
                InlineKeyboardMarkup([
                    [btn("💳 ADD FUNDS 🟡", "dep", style="success")],
                    [btn("🏠 Home", "menu", style="primary")],
                ])
            )
            return

        order_id = f"H4VN_{uuid.uuid4().hex[:8].upper()}"
        new_bal = round(balance - price, 2)

        cursor.execute("UPDATE tg_accounts SET is_sold = 1, sold_to = ?, sold_at = CURRENT_TIMESTAMP, otp_forward_to = ? WHERE id = ? AND is_sold = 0",
                       (user.id, user.id, acc_id))
        if cursor.rowcount == 0:
            conn.close()
            await safe_edit_or_reply(query, "❌ Someone beat you to it! Account just sold.", back_home_kb())
            return
        cursor.execute("UPDATE users SET balance = ?, total_orders = total_orders + 1, total_spent = total_spent + ? WHERE user_id = ?",
                       (new_bal, price, user.id))
        _manual_delivered = json.dumps({
            "type": "manual",
            "phone": str(acc["phone"] or ""),
            "country": str(acc["country"] or ""),
            "name": str(acc["country"] or ""),
            "flag": str(acc["flag_emoji"] or ""),
            "twofa": str(acc["two_fa_password"] or ""),
            "account_id": int(acc_id),
        }, ensure_ascii=False)
        cursor.execute(
            "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) VALUES (?, ?, ?, ?, ?)",
            (order_id, user.id, int(acc_id), price, _manual_delivered),
        )
        conn.commit()
        cursor.execute("SELECT * FROM tg_accounts WHERE id = ?", (acc_id,))
        acc_fresh = cursor.fetchone()
        conn.close()

        try:
            if LOW_STOCK_ALERT and LOW_STOCK_ALERT > 0:
                _c2 = get_db()
                _rem = _c2.execute(
                    "SELECT COUNT(*) FROM tg_accounts WHERE country LIKE ? AND is_sold = 0",
                    (f"{acc_fresh['country']}%",)).fetchone()[0]
                _c2.close()
                if _rem <= LOW_STOCK_ALERT:
                    await notify_admins(
                        f"📦 <b>LOW STOCK!</b>\n\n"
                        f"{acc_fresh['flag_emoji']} <b>{acc_fresh['country']}</b> — only <b>{_rem}</b> left!\n"
                        f"⏰ <i>Time to restock, boss!</i>")
        except Exception:
            pass

        twofa_text = ""
        if acc["two_fa_password"]:
            twofa_text = f"🔐 <b>2FA Password:</b> <code>{acc['two_fa_password']}</code>\n"

        _sess = str(acc_fresh.get("session_string") or acc["session_string"] or "")
        _has_real_session = bool(_sess) and not session_is_fake(_sess)
        if _has_real_session:
            otp_block = (
                f"🔔 <b>AUTO OTP FORWARD — ACTIVE!</b>\n"
                f"1️⃣ Open Telegram and log in with this number\n"
                f"2️⃣ The OTP arrives here automatically ⚡\n\n"
            )
        else:
            otp_block = (
                f"📲 <b>Manual login</b>\n"
                f"1️⃣ Open Telegram and log in with this number\n"
                f"2️⃣ Enter the code from SMS / Telegram yourself\n"
                f"<i>(This stock has no live session — OTP is not auto-forwarded.)</i>\n\n"
            )

        msg = (
            f"{divider()}\n"
            f"🎉 <b>PURCHASE SUCCESSFUL!</b> 🎉\n"
            f"{divider()}\n\n"
            f"🧾 <b>Order:</b> <code>{order_id}</code>\n"
            f"📱 <b>Phone:</b> <code>{acc['phone']}</code>\n"
            f"{twofa_text}"
            f"💰 <b>Paid:</b> {fmt_price(price)}\n"
            f"💳 <b>New Balance:</b> {fmt_price(new_bal)}\n"
            f"{divider()}\n\n"
            f"{otp_block}"
            f"🛡️ <i>Thank you for shopping with {html.escape(store_name())}!</i>"
        )
        await safe_edit_or_reply(
            query,
            msg,
            InlineKeyboardMarkup([
                [btn("🛒 Buy Another 🟢", "shop", style="success")],
                [btn("📦 My Orders 🔵", "orders", style="primary"),
                 btn("🏠 Home 🏠", "menu", style="primary")],
            ])
        )

        if _has_real_session:
            try:
                asyncio.create_task(start_otp_session(dict(acc_fresh)))
            except Exception as e:
                logger.error(f"OTP session task failed: {e}")
        else:

            try:
                _c3 = get_db()
                _c3.execute(
                    "UPDATE tg_accounts SET is_monitoring = 2 WHERE id = ?",
                    (acc_id,),
                )
                _c3.commit()
                _c3.close()
            except Exception:
                pass

        await log_event("purchase",
            f"✅ <b>PURCHASE DELIVERED</b>\n\n"
            f"🪪 <code>{user.id}</code>\n"
            f"📲 <b>Phone:</b> <code>{html.escape(mask_phone_for_log(acc['phone']))}</code>\n"
            f"🌍 <b>Country:</b> {html.escape(str(acc['country'] or '—'))}\n"
            f"⏳ <b>Age:</b> {get_age_label(acc['age_months'])}\n"
            f"💰 <b>Amount:</b> {fmt_price(price)}")

        await notify_admins(
            f"🛒 <b>SALE ALERT!</b> 💰\n\n"
            f"👤 <b>User:</b> {html.escape(user.first_name)} (@{user.username or 'None'})\n"
            f"📱 <b>Phone:</b> <code>{acc['phone']}</code>\n"
            f"🌍 <b>Country:</b> {acc['country']}\n"
            f"💰 <b>Amount:</b> <b>{fmt_price(price)}</b>"
        )
        return

    if data == "orders" or data.startswith("orders_pg_"):
        try:
            page = int(data.split("_")[-1]) if data.startswith("orders_pg_") else 1
        except Exception:
            page = 1
        page = max(1, page)
        page_size = 5

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM orders WHERE user_id = ?", (user.id,))
        total = int(cursor.fetchone()[0] or 0)
        offset = (page - 1) * page_size
        cursor.execute(
            "SELECT order_id, amount, delivered_data, created_at FROM orders "
            "WHERE user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (user.id, page_size, offset),
        )
        rows = cursor.fetchall()
        conn.close()

        if total <= 0:
            msg = (
                f"{divider()}\n📦 <b>MY ORDERS</b>\n{divider()}\n\n"
                f"🛍️ You haven't purchased anything yet.\n\n"
                f"💡 <i>Head to the shop — fresh stock waiting!</i>"
            )
            await safe_edit_or_reply(query, msg, back_home_kb("menu"))
            return

        total_pages = max(1, (total + page_size - 1) // page_size)
        page = min(page, total_pages)

        msg = (
            f"<b>My Orders</b> — Page {page}\n\n"
            f"Total purchases: <b>{total}</b>\n"
            f"Tap an order to view credentials 👇"
        )
        kb = []
        for r in rows:
            meta = _parse_server_order_row(r["delivered_data"] or "", r["order_id"])
            label = _order_button_label(meta, r["amount"], r["created_at"])
            kb.append([btn(label, f"ord_view_{r['order_id']}", style="primary")])

        nav = []
        if page > 1:
            nav.append(btn("« Prev", f"orders_pg_{page - 1}", style="primary"))
        nav.append(btn(str(page), "noop", style="primary"))
        if page < total_pages:
            nav.append(btn("Next", f"orders_pg_{page + 1}", style="primary"))
        if nav:
            kb.append(nav)
        kb.append([btn("← Back to Menu", "menu", style="primary")])

        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb))
        return

    if data.startswith("ord_view_"):
        order_id = data[len("ord_view_"):]
        conn = get_db()
        row = conn.execute(
            "SELECT order_id, user_id, amount, delivered_data, product_id, created_at FROM orders "
            "WHERE order_id = ? AND user_id = ?",
            (order_id, user.id),
        ).fetchone()
        conn.close()
        if not row:
            await safe_answer_callback(query, "Order not found.", show_alert=True)
            return
        meta = _parse_server_order_row(row["delivered_data"] or "", order_id)
        otype = str(meta.get("type") or "").lower()
        phone = str(meta.get("phone") or meta.get("number") or "").strip()
        flag, cname = _order_display_country(meta)
        twofa = str(meta.get("twofa") or meta.get("two_fa") or "").strip()
        item_id = meta.get("item_id") or row["product_id"] or ""
        hash_code = str(meta.get("hash_code") or "").strip()

        if phone and hash_code:
            _tgshark_hash_by_number[phone] = hash_code
            _tgshark_hash_by_number[phone.lstrip("+")] = hash_code
            context.user_data[f"tgs_hash_{phone}"] = hash_code

        twofa_line = f"🔐 <b>2FA:</b> <code>{html.escape(twofa)}</code>\n" if twofa else ""
        phone_line = (
            f"📱 <b>Number:</b> <code>{html.escape(phone)}</code>\n"
            if phone else "📱 <b>Number:</b> <i>on file</i>\n"
        )
        item_line = f"🆔 <b>Item:</b> <code>{html.escape(str(item_id))}</code>\n" if item_id else ""

        msg = (
            f"{divider()}\n"
            f"🧾 <b>ORDER DETAILS</b>\n"
            f"{divider()}\n\n"
            f"🧾 <b>Order:</b> <code>{html.escape(order_id)}</code>\n"
            f"{flag} <b>Country:</b> {html.escape(cname)}\n"
            f"{phone_line}"
            f"{item_line}"
            f"{twofa_line}"
            f"💰 <b>Paid:</b> {fmt_price(row['amount'])}\n"
            f"📅 <b>Date:</b> {str(row['created_at'])[:16]}\n"
        )

        kb_rows = []
        if otype == "tgshark" and phone:
            msg += (
                "\n📲 <i>Tap Get OTP after requesting the login code on Telegram.</i>\n"
                "⚠️ <i>No refunds. Codes expire quickly.</i>"
            )
            kb_rows.append([btn("📲 Get OTP Code", f"vnh_otp_{phone}", style="success")])
        elif otype == "whatsapp":
            msg += (
                "\n📲 <i>Open WhatsApp → enter the number → request code, then Get OTP.</i>\n"
                "⚠️ <i>No refunds. Success not guaranteed (WA security).</i>"
            )
            kb_rows.append([btn("📲 Get OTP Code", f"wp_otp_{order_id}", style="success")])
            kb_rows.append([btn("❌ Cancel Order", f"wp_cancel_{order_id}", style="danger")])
        elif otype in ("hearttg", "htg"):
            provider_oid = str(
                meta.get("provider_order_id") or meta.get("provider_order") or ""
            ).strip()
            msg += (
                "\n📲 <i>Tap Get OTP after requesting the login code on Telegram.</i>\n"
                "⚠️ <i>No refunds. Codes expire quickly.</i>"
            )
            otp_cb = f"htg_otp_{provider_oid}" if provider_oid else f"htg_otp_{order_id}"
            kb_rows.append([btn("📲 Get OTP Code", otp_cb, style="success")])
        elif otype in ("cheap",) or str(meta.get("source") or "").lower() in ("cheap",):
            order_no = str(
                meta.get("order_no")
                or meta.get("provider_order_id")
                or meta.get("provider_order")
                or ""
            ).strip()

            pwd = str(meta.get("password") or meta.get("twofa") or twofa or "").strip()
            status = str(meta.get("status") or "completed").strip()

            phone_iso = country_from_phone(phone)
            cc = (phone_iso or str(meta.get("country") or "")).upper()
            try:
                iso2 = to_iso2(cc) if cc else (phone_iso or "")
            except Exception:
                iso2 = phone_iso or ""
            fl = iso_flag(iso2) if iso2 else (flag or "🌍")
            cname2 = SERVER_COUNTRY_NAMES.get(iso2, cname if cname not in ("—", "") else (cc or "—"))
            st_ok = status.lower() in ("completed", "complete", "done", "")
            st_txt = "✅ Completed" if st_ok else html.escape(status)
            pwd_line = f"🔐 <b>2FA:</b> <code>{html.escape(pwd)}</code>\n" if pwd else twofa_line

            if order_no:
                context.user_data["capi_last_order"] = {
                    "local_id": order_id,
                    "order_no": order_no,
                    "phone": phone,
                    "password": pwd,
                    "cat": str(meta.get("category") or "phishing"),
                }
                context.user_data[f"capi_oid_{order_no}"] = order_id
            quote = _format_order_account_quote(meta, phone)
            otp_st = "Pending — request code in Telegram then tap Get OTP"
            if meta.get("otp") or meta.get("last_code"):
                otp_st = f"Received ({meta.get('otp') or meta.get('last_code')})"
            msg = (
                f"✦━━━━━━━━━━━━━━━━━━━━✦\n"
                f"📑 <b>ORDER DETAILS</b>\n"
                f"✦━━━━━━━━━━━━━━━━━━━━✦\n\n"
                f"📑 <b>Order ID:</b>\n<code>{html.escape(order_no or order_id)}</code>\n"
                f"📅 <b>Date:</b> {html.escape(str(row['created_at'])[:19])}\n"
                f"💰 <b>Amount:</b> {fmt_price(row['amount'])}\n\n"
                f"{fl} <b>Country:</b> {html.escape(str(cname2))}\n"
                f"📋 <b>Type:</b> {html.escape(str(meta.get('category') or 'TG'))}\n"
                f"📲 <b>Phone:</b>\n<code>{html.escape(phone or '—')}</code>\n\n"
                f"📄 <b>Account details:</b>\n"
                f"<blockquote><code>{html.escape(quote)}</code></blockquote>\n\n"
                f"<b>Order status</b> — {st_txt}\n"
                f"<b>OTP status</b> — {html.escape(str(otp_st))}\n\n"
                f"<i>1) Open Telegram → request login code\n"
                f"2) Tap Get OTP\n"
                f"3) Optional: terminate sessions</i>"
            )

            if order_no:
                kb_rows.append([btn("📲 Get OTP Code", f"capi_otp_{order_no}", style="success")])
                kb_rows.append([btn("🔌 Terminate Bot Connection", f"capi_termbot_{order_no}", style="primary")])
                kb_rows.append([btn("🗑 Terminate All Sessions", f"capi_termall_{order_no}", style="danger")])
            else:
                kb_rows.append([btn("❌ No API order # on file", "orders", style="primary")])

        elif otype in ("autoreg_tg", "qc_s2", "qcs2", "autoreg"):
            msg += (
                "\n📲 <i>Tap Get OTP after requesting the login code on Telegram.</i>\n"
                "⚠️ <i>No refunds. Codes expire quickly.</i>"
            )
            last_otp = str(meta.get("otp") or meta.get("code") or "").strip()
            if last_otp:
                msg += f"\n🔑 <b>Last OTP:</b> <code>{html.escape(last_otp)}</code>"
            kb_rows.append([btn("📲 Get OTP Code", f"qcs2_otp_{order_id}", style="success")])
            kb_rows.append([btn("🔄 Refresh OTP", f"qcs2_otp_{order_id}", style="primary")])
        elif otype == "server":
            msg += (
                "\nℹ️ Login codes are managed by the marketplace integration.\n"
                "Use the number above to sign in on Telegram."
            )
            kb_rows.append([btn("ℹ️ Login code status", f"srv_otp_{order_id}", style="primary")])
        else:

            msg += (
                "\n🔔 <b>AUTO OTP FORWARD</b>\n"
                "Open Telegram and log in with this number.\n"
                "OTP is forwarded here automatically when available."
            )
            if phone:
                kb_rows.append([btn("♻️ Refresh OTP", f"otp_refresh_{phone}", style="primary")])

        kb_rows.append([btn("« Orders", "orders", style="primary"), btn("🏠 Home", "menu", style="primary")])
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb_rows))
        return

    if data.startswith("srv_ord_"):
        order_id = data[8:]
        conn = get_db()
        row = conn.execute(
            "SELECT order_id, user_id, amount, delivered_data, product_id, created_at FROM orders "
            "WHERE order_id = ? AND user_id = ?",
            (order_id, user.id),
        ).fetchone()
        conn.close()
        if not row:
            await safe_answer_callback(query, "Order not found.", show_alert=True)
            return
        meta = _parse_server_order_row(row["delivered_data"] or "", order_id)
        phone = meta.get("phone") or "—"
        country = meta.get("country") or ""
        item_id = meta.get("item_id") or row["product_id"] or ""
        msg = (
            f"{divider()}\n"
            f"🧾 <b>ORDER DETAILS</b>\n"
            f"{divider()}\n\n"
            f"🧾 <b>Order:</b> <code>{html.escape(order_id)}</code>\n"
            f"🆔 <b>Item ID:</b> <code>{html.escape(str(item_id))}</code>\n"
            f"{iso_flag(country) if country else '🌍'} <b>Country:</b> {html.escape(server_country_name(country) if country else '—')}\n"
            f"📱 <b>Number:</b> <code>{html.escape(str(phone))}</code>\n"
            f"💰 <b>Paid:</b> {fmt_price(row['amount'])}\n"
            f"📅 <b>Date:</b> {str(row['created_at'])[:16]}\n"
        )
        await safe_edit_or_reply(
            query,
            msg,
            InlineKeyboardMarkup([
                [btn("ℹ️ Login code status", f"srv_otp_{order_id}", style="primary")],
                [btn("« Orders", "orders", style="primary"), btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        return

    if data.startswith("srv_otp_"):
        order_id = data[8:]
        conn = get_db()
        row = conn.execute(
            "SELECT order_id, user_id, amount, delivered_data, product_id, created_at FROM orders "
            "WHERE order_id = ? AND user_id = ?",
            (order_id, user.id),
        ).fetchone()
        conn.close()
        if not row:
            await safe_answer_callback(query, "Order not found.", show_alert=True)
            return
        meta = _parse_server_order_row(row["delivered_data"] or "", order_id)
        phone = meta.get("phone") or ""
        country = meta.get("country") or ""
        phone_fmt = normalize_phone_e164(phone, country) if phone else "N/A"
        try:
            item_id = int(meta.get("item_id") or row["product_id"] or 0)
        except Exception:
            item_id = 0
        await safe_edit_or_reply(
            query,
            f"{divider()}\nℹ️ <b>LOGIN CODE STATUS</b>\n{divider()}\n\n"
            f"📱 Number: <code>{html.escape(phone_fmt)}</code>\n"
            f"🆔 Item: <code>{item_id or 'N/A'}</code>\n\n"
            f"Login verification codes are <b>not provided</b> by this store's\n"
            f"authorized inventory integration.\n\n"
            f"Use the phone number above in the Telegram app to sign in.\n"
            f"For account issues, contact support.",
            InlineKeyboardMarkup([
                [btn("« Order", f"srv_ord_{order_id}", style="primary")],
                [btn("📦 Orders", "orders", style="primary"), btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        return

    if data == "prof":
        db_user = get_or_create_user(user.id)
        bal = float(db_user["balance"] or 0)
        spent = float(db_user["total_spent"] or 0)
        orders = int(db_user["total_orders"] or 0)
        bal_txt = f"{CURRENCY_SYMBOL}{bal:,.2f}"
        spent_txt = f"{CURRENCY_SYMBOL}{spent:,.2f}"

        msg = (
            f"👤 <b>PROFILE</b>\n\n"
            f"<b>ID</b>  <code>{user.id}</code>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"<b>Wallet Balance</b>  ›  <b>{bal_txt}</b>\n\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"<b>Total Orders</b>  ›  <b>{orders}</b>\n"
            f"<b>Total Spent</b>  ›  <b>{spent_txt}</b>\n\n"
            f"━━━━━━━━━━━━━━━━━━━━"
        )
        kb = InlineKeyboardMarkup([
            [btn("💰 Recharge", "dep", style="success"), btn("📦 My Orders", "orders", style="primary")],
            [btn("🏠 Home", "menu", style="primary")],
        ])
        await safe_edit_or_reply(query, msg, kb)
        return

    if data == "dep" or data == "addfund":

        conn = get_db()
        active = conn.execute(
            "SELECT tx_id, amount, status FROM deposits "
            "WHERE user_id = ? AND status IN ('waiting_screenshot','waiting_utr','pending') "
            "ORDER BY created_at DESC LIMIT 1",
            (user.id,),
        ).fetchone()
        conn.close()
        if active:
            status_text = {
                "waiting_screenshot": "waiting for your payment screenshot",
                "waiting_utr": "waiting for your UTR",
                "pending": "waiting for admin approval",
            }.get(active["status"], "being processed")
            await safe_edit_or_reply(
                query,
                f"{divider()}\n⏳ <b>PAYMENT ALREADY IN PROGRESS</b>\n{divider()}\n\n"
                f"💰 <b>Amount:</b> {fmt_price(active['amount'])}\n"
                f"📌 <b>Status:</b> {status_text}.\n\n"
                f"Please finish this payment request first.",
                InlineKeyboardMarkup([[btn("❌ CANCEL PAYMENT", "dep_cancel", style="danger")],
                                     [btn("🏠 Home", "menu", style="primary")]]),
            )
            return

        db_user = get_or_create_user(user.id)
        bal = fmt_price(db_user["balance"])
        msg = (
            f"<b><u>Recharge Wallet</u></b>\n\n"
            f"<b>Current Balance</b>  ›  <b>{bal}</b>\n"
            f"<b>Your ID</b>  ›  <code>{user.id}</code>\n\n"
            f"━━━━━━━━━━━━━━━━━━━━\n\n"
            f"<i>Choose a payment method below:</i>"
        )
        await safe_edit_or_reply(query, msg, recharge_hub_kb())
        return

    if data == "dep_upi":
        db_user = get_or_create_user(user.id)
        fee = float(PLATFORM_FEE)
        msg = (
            f"✦━━━━━━━━━━━━━━━━━━━━✦\n"
            f"🇮🇳 <b>PAY VIA UPI</b>\n"
            f"✦━━━━━━━━━━━━━━━━━━━━✦\n\n"
            f"💰 <b>Balance:</b> <b>{fmt_price(db_user['balance'])}</b>\n\n"
            f"<blockquote>"
            f"📌 Scan QR · send UTR for admin approval\n"
            f"💸 Platform fee · {fmt_price(fee)}\n"
            f"⚡ One UTR = one credit · manual approval"
            f"</blockquote>\n\n"
            f"👇 <i>Select amount:</i>"
        )
        await safe_edit_or_reply(query, msg, deposit_kb())
        return

    if data == "dep_crypto":
        msg = (
            f"✦━━━━━━━━━━━━━━━━━━━━✦\n"
            f"💎 <b>CRYPTO PAYMENT</b>\n"
            f"✦━━━━━━━━━━━━━━━━━━━━✦\n\n"
            f"Pay with USDT / crypto worldwide.\n\n"
            f"<blockquote>"
            f"1️⃣ DM admin <b>{SUPPORT_USERNAME}</b>\n"
            f"2️⃣ Send amount + tx proof\n"
            f"3️⃣ Wallet credited after verify"
            f"</blockquote>\n\n"
            f"<i>Manual credit · usually under a few minutes.</i>"
        )
        await safe_edit_or_reply(query, msg, crypto_pay_kb())
        return

    if data == "dep_hist":
        conn = get_db()
        rows = conn.execute(
            "SELECT amount, status, created_at, utr FROM deposits "
            "WHERE user_id = ? ORDER BY created_at DESC LIMIT 12",
            (user.id,),
        ).fetchall()
        conn.close()
        if not rows:
            body = "<i>No recharge history yet.</i>"
        else:
            lines = []
            for r in rows:
                st = str(r["status"] or "")
                icon = "✅" if st in ("approved", "completed") else ("⏳" if "wait" in st or st == "pending" else "•")
                amt = fmt_price(r["amount"])
                when = str(r["created_at"] or "")[:16]
                lines.append(f"{icon} <b>{amt}</b> · <code>{st}</code> · {when}")
            body = "\n".join(lines)
        msg = (
            f"✦━━━━━━━━━━━━━━━━━━━━✦\n"
            f"📜 <b>RECHARGE HISTORY</b>\n"
            f"✦━━━━━━━━━━━━━━━━━━━━✦\n\n"
            f"{body}"
        )
        await safe_edit_or_reply(
            query, msg,
            InlineKeyboardMarkup([[btn("« Back", "dep", style="primary")],
                                  [btn("🏠 Home", "menu", style="primary")]]),
        )
        return

    if data == "dep_cancel":

        tx_id = context.user_data.get("dep_tx_id")
        conn = get_db()
        if tx_id:
            cur = conn.execute(
                "UPDATE deposits SET status='cancelled' WHERE tx_id=? AND user_id=? AND status IN ('waiting_screenshot','waiting_utr')",
                (tx_id, user.id),
            )
        else:
            cur = conn.execute(
                "UPDATE deposits SET status='cancelled' WHERE tx_id = ("
                "SELECT tx_id FROM deposits WHERE user_id=? AND status IN ('waiting_screenshot','waiting_utr') "
                "ORDER BY created_at DESC LIMIT 1)",
                (user.id,),
            )
        conn.commit()
        conn.close()

        context.user_data.pop("deposit_amount", None)
        context.user_data.pop("dep_tx_id", None)
        context.user_data.pop("dep_code", None)
        context.user_data.pop("dep_amount", None)
        context.user_data.pop("dep_qr_slot", None)
        context.user_data.pop("flow", None)

        if cur.rowcount:
            await safe_edit_or_reply(query, "🚫 <b>Payment request cancelled.</b>\n\nYou can now start a new deposit.", main_menu_kb(user.id))
        else:
            await safe_edit_or_reply(query, "⚠️ <b>No cancellable payment request found.</b>\n\nIf your payment is already under admin review, please wait for the result.", main_menu_kb(user.id))
        return

    if data == "dep_utr_ask" or data == "dep_check" or data == "dep_paid":
        await safe_answer_callback(query)
        tx_id = context.user_data.get("dep_tx_id")
        amount = context.user_data.get("dep_amount") or context.user_data.get("deposit_amount")
        if not tx_id:
            conn = get_db()
            row = conn.execute(
                "SELECT tx_id, amount, status FROM deposits "
                "WHERE user_id=? AND status IN ('waiting_screenshot','waiting_utr','pending','verifying') "
                "ORDER BY created_at DESC LIMIT 1",
                (user.id,),
            ).fetchone()
            conn.close()
            if row:
                tx_id = row["tx_id"]
                amount = float(row["amount"] or 0)
                context.user_data["dep_tx_id"] = tx_id
                context.user_data["dep_amount"] = amount
        if not tx_id:
            await safe_edit_or_reply(
                query,
                "❌ <b>Payment request expired.</b>\n\nStart a new deposit.",
                deposit_kb(),
            )
            return
        conn = get_db()
        row = conn.execute(
            "SELECT status, amount FROM deposits WHERE tx_id=? AND user_id=?",
            (tx_id, user.id),
        ).fetchone()
        if not row:
            conn.close()
            await safe_edit_or_reply(query, "❌ Deposit not found.", deposit_kb())
            return
        if row["status"] in ("approved", "completed"):
            conn.close()
            await safe_edit_or_reply(
                query,
                f"✅ <b>Already credited!</b>\n\nTransaction: <code>{tx_id}</code>",
                main_menu_kb(user.id),
            )
            return
        if row["status"] in ("cancelled", "rejected"):
            conn.close()
            await safe_edit_or_reply(query, "⚠️ This payment was cancelled.", deposit_kb())
            return
        if amount is None:
            amount = float(row["amount"] or 0)
        conn.execute(
            "UPDATE deposits SET status='waiting_utr' WHERE tx_id=? AND user_id=? "
            "AND status IN ('waiting_screenshot','waiting_utr','pending','verifying')",
            (tx_id, user.id),
        )
        conn.commit()
        conn.close()
        context.user_data["flow"] = "deposit_utr"
        context.user_data["dep_tx_id"] = tx_id
        context.user_data["dep_amount"] = float(amount)
        await safe_edit_or_reply(
            query,
            "━━━━━━━━━━━━━━━━━━━━━━━\n"
            "   <b>Enter UTR / Transaction ID</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"Amount: <b>{fmt_price(float(amount))}</b>\n"
            f"Ref: <code>{tx_id}</code>\n\n"
            "Send your UPI <b>UTR / Transaction ID</b> now.\n"
            "<i>Each UTR can be used only once.</i>",
            manual_deposit_cancel_kb(),
        )
        return

    if data == "dep_try_again":
        tx_id = context.user_data.get("dep_tx_id")
        amount = context.user_data.get("dep_amount") or context.user_data.get("deposit_amount")
        if not tx_id:

            conn = get_db()
            row = conn.execute(
                "SELECT tx_id, amount, status FROM deposits WHERE user_id=? "
                "AND status IN ('waiting_screenshot','waiting_utr') "
                "ORDER BY created_at DESC LIMIT 1",
                (user.id,),
            ).fetchone()
            conn.close()
            if not row:
                await safe_edit_or_reply(query, "❌ <b>No active payment request.</b>\n\nStart a new deposit from Add Funds.", deposit_kb())
                return
            tx_id = row["tx_id"]
            amount = float(row["amount"] or 0)
            context.user_data["dep_tx_id"] = tx_id
            context.user_data["dep_amount"] = amount

        conn = get_db()
        conn.execute(
            "UPDATE deposits SET status='waiting_utr' WHERE tx_id=? AND user_id=? "
            "AND status IN ('waiting_screenshot','waiting_utr','pending')",
            (tx_id, user.id),
        )
        conn.commit()
        conn.close()

        context.user_data["flow"] = "deposit_utr"
        context.user_data.pop("dep_utr", None)

        await safe_answer_callback(query)
        await safe_edit_or_reply(
            query,
            "━━━━━━━━━━━━━━━━━━━━━━━\n"
            "   <b>Enter UTR / Transaction ID</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "Please enter your UTR number or Transaction ID\n"
            "from your UPI payment confirmation.",
            manual_deposit_cancel_kb(),
        )
        return

    if data == "dep_cust":
        context.user_data["flow"] = "deposit_amt"
        await safe_edit_or_reply(
            query,
            f"{divider()}\n✏️ <b>CUSTOM DEPOSIT AMOUNT</b>\n{divider()}\n\n"
            f"💰 Enter the amount you want to add.\n"
            f"📌 Minimum deposit: <b>{fmt_price(MIN_DEPOSIT)}</b>\n\n"
            f"📝 Example: <code>350</code>",
            manual_deposit_cancel_kb(),
        )
        return

    if data.startswith("dep_") and data[4:5].isdigit():

        try:
            amount = float(data[4:])
        except Exception:
            return
        if amount < MIN_DEPOSIT:
            await safe_answer_callback(query, f"Minimum deposit is {fmt_price(MIN_DEPOSIT)}", show_alert=True)
            return
        context.user_data["dep_amount"] = float(amount)
        context.user_data["deposit_amount"] = float(amount)
        context.user_data.pop("dep_tx_id", None)
        context.user_data.pop("dep_code", None)
        context.user_data.pop("dep_qr_slot", None)
        context.user_data.pop("flow", None)
        await safe_answer_callback(query)
        await safe_edit_or_reply(
            query,
            f"<b>UPI Payment</b>\n\n"
            f"Amount › {fmt_price(amount)}\n\n"
            f"Select a payment option:",
            deposit_qr_pick_kb(amount),
        )
        return

    if data.startswith("depqr_"):

        await safe_answer_callback(query)
        parts = data.split("_")

        try:
            slot = int(parts[1])
            amount = float("_".join(parts[2:]).replace(",", "."))
        except Exception:
            await safe_answer_callback(query, "Invalid payment option.", show_alert=True)
            return
        if slot not in (1, 2):
            slot = 1
        if amount < MIN_DEPOSIT:
            await safe_answer_callback(query, f"Minimum deposit is {fmt_price(MIN_DEPOSIT)}", show_alert=True)
            return

        conn = get_db()
        active = conn.execute(
            "SELECT tx_id, amount, status FROM deposits "
            "WHERE user_id = ? AND status IN ('waiting_screenshot','waiting_utr','pending') "
            "ORDER BY created_at DESC LIMIT 1",
            (user.id,),
        ).fetchone()
        if active:
            conn.close()
            await safe_edit_or_reply(
                query,
                f"⏳ <b>Payment already in progress</b>\n\n"
                f"💰 {fmt_price(active['amount'])} · <code>{active['status']}</code>\n\n"
                f"Finish or cancel it first.",
                InlineKeyboardMarkup([
                    [btn("❌ Cancel Payment", "dep_cancel", style="danger")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return

        upi = _deposit_upi_for_slot(slot)
        tx_id = f"DEP-{uuid.uuid4().hex[:12].upper()}"
        pay_note = generate_pay_note()
        img, purpose = generate_qr(upi, amount, pay_note)
        bytes_io = BytesIO()
        img.save(bytes_io, format="PNG")
        bytes_io.seek(0)

        gateway = f"UPI{slot}"
        conn.execute(
            "INSERT INTO deposits (tx_id, user_id, amount, gateway, status, utr) VALUES (?, ?, ?, ?, 'waiting_screenshot', ?)",
            (tx_id, user.id, amount, gateway, f"NOTE:{pay_note}|QR{slot}"),
        )
        conn.commit()
        conn.close()

        context.user_data["dep_tx_id"] = tx_id
        context.user_data["deposit_amount"] = amount
        context.user_data["dep_code"] = pay_note
        context.user_data["dep_amount"] = amount
        context.user_data["dep_qr_slot"] = slot
        context.user_data.pop("flow", None)

        fee = float(PLATFORM_FEE)
        net = max(0.0, float(amount) - fee)
        caption = (
            f"<b>Scan the QR and pay exact amount</b>\n\n"
            f"<b>Transaction ID:</b>\n"
            f"<code>{tx_id}</code>\n\n"
            f"<blockquote>"
            f"⚠️ Note — Minimum deposit is {fmt_price(MIN_DEPOSIT)}\n"
            f"💸 Platform fee: <b>{fmt_price(fee)}</b> per deposit\n"
            f"💰 You receive: <b>{fmt_price(net)}</b> (after fee)\n"
            f"📌 UPI: <code>{html.escape(upi)}</code>\n"
            f"🏷 Payment note: <code>{purpose}</code>"
            f"</blockquote>\n\n"
            f"After payment, tap <b>Submit UTR / Txn ID</b> and send your UTR.\n"
            f"<i>UTR is matched once — same UTR cannot be reused.</i>"
        )

        try:
            await log_event(
                "deposit",
                f"💳 <b>Deposit Started (QR {slot})</b>\n\n"
                f"👤 <b>User:</b> <code>{user.id}</code> ({html.escape(user.first_name or '')})\n"
                f"💵 <b>Amount:</b> {fmt_price(amount)}\n"
                f"📌 <b>UPI:</b> <code>{html.escape(upi)}</code>\n"
                f"🧾 <b>Reference:</b> <code>{tx_id}</code>\n"
                f"🏷 <b>Note:</b> <code>{purpose}</code>",
            )
        except Exception:
            pass
        try:
            await query.message.reply_photo(
                photo=InputFile(bytes_io, filename=f"qr{slot}.png"),
                caption=caption,
                parse_mode=ParseMode.HTML,
                reply_markup=verify_pay_kb(),
            )
            try:
                await query.message.delete()
            except Exception:
                pass
        except Exception as e:
            logger.error(f"Payment QR{slot} send failed: {e}")
            await safe_edit_or_reply(query, "❌ <b>Could not send payment QR.</b> Please try again.", deposit_kb())
        return

    if data.startswith("depapprove_") or data.startswith("depreject_"):
        if not is_admin(user.id):
            await safe_answer_callback(query, "❌ Admins only!", show_alert=True)
            return
        action = "approve" if data.startswith("depapprove_") else "reject"
        try:
            customer_id = int(data.split("_", 1)[1])
        except Exception:
            await safe_answer_callback(query, "❌ Invalid payment request.", show_alert=True)
            return

        conn = get_db()
        row = conn.execute(
            "SELECT d.*, u.first_name, u.username, u.referred_by FROM deposits d "
            "LEFT JOIN users u ON u.user_id = d.user_id WHERE d.user_id = ? "
            "AND d.status = 'pending' ORDER BY d.created_at DESC LIMIT 1",
            (customer_id,),
        ).fetchone()
        if not row:
            conn.close()
            await safe_answer_callback(query, "⚠️ Payment already processed or not found.", show_alert=True)
            return

        tx_id = row["tx_id"]
        amount = float(row["amount"] or 0)
        if action == "approve":
            try:

                cur = conn.execute("UPDATE deposits SET status = 'approved' WHERE tx_id = ? AND status = 'pending'", (tx_id,))
                if cur.rowcount != 1:
                    conn.rollback()
                    conn.close()
                    await safe_answer_callback(query, "⚠️ Payment was already processed.", show_alert=True)
                    return

                debt_row = conn.execute(
                    "SELECT amount FROM user_debts WHERE user_id = ?", (customer_id,)
                ).fetchone()
                outstanding_debt = round(float(debt_row[0]) if debt_row else 0.0, 2)
                debt_paid = min(outstanding_debt, amount)
                wallet_credit = round(amount - debt_paid, 2)

                if debt_paid > 0:
                    remaining_debt = round(outstanding_debt - debt_paid, 2)
                    if remaining_debt > 0:
                        conn.execute(
                            "UPDATE user_debts SET amount = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?",
                            (remaining_debt, customer_id),
                        )
                    else:
                        conn.execute("DELETE FROM user_debts WHERE user_id = ?", (customer_id,))

                if wallet_credit > 0:
                    conn.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (wallet_credit, customer_id))

                bal_row = conn.execute("SELECT balance FROM users WHERE user_id = ?", (customer_id,)).fetchone()
                new_bal = float(bal_row[0] if bal_row else wallet_credit)
                conn.commit()
            except Exception as e:
                conn.rollback()
                conn.close()
                logger.exception("Manual deposit approval failed")
                await safe_answer_callback(query, "❌ Approval failed. Nothing was credited.", show_alert=True)
                return
            conn.close()

            context.user_data.pop("dep_tx_id", None)
            try:
                await context.bot.send_message(
                    chat_id=customer_id,
                    text=(
                        f"{divider()}\n✅ <b>PAYMENT APPROVED</b> 🎉\n{divider()}\n\n"
                        f"💰 <b>Deposit:</b> {fmt_price(amount)}\n"
                        + (f"🧾 <b>Udhar Deducted:</b> {fmt_price(debt_paid)}\n" if debt_paid > 0 else "")
                        + f"💳 <b>Added to Balance:</b> {fmt_price(wallet_credit)}\n"
                        f"💳 <b>New Balance:</b> {fmt_price(new_bal)}\n"
                        f"🧾 <b>UTR:</b> <code>{html.escape(str(row['utr'] or ''))}</code>\n\n"
                        f"🛒 <i>Your balance is ready to use.</i>"
                    ),
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                pass

            ref_by = row["referred_by"]

            ref_confirmed = False
            try:
                conf_row = conn.execute(
                    "SELECT COALESCE(referral_confirmed, 0) FROM users WHERE user_id = ?",
                    (customer_id,),
                ).fetchone()
                ref_confirmed = bool(conf_row and int(conf_row[0] or 0) == 1)
            except Exception:
                ref_confirmed = False
            if ref_by and REFERRAL_PERCENT > 0 and ref_confirmed:
                try:
                    bonus = round(amount * REFERRAL_PERCENT / 100.0, 2)
                    ref_bal = update_user_balance(int(ref_by), bonus)
                    await send_telegram_message(
                        int(ref_by),
                        f"🎁 <b>REFERRAL COMMISSION!</b>\n\n"
                        f"💰 You earned <b>{fmt_price(bonus)}</b> from a friend's approved deposit.\n"
                        f"💳 <b>Balance:</b> {fmt_price(ref_bal)}",
                    )
                except Exception as e:
                    logger.error(f"Referral payout failed: {e}")

            await query.edit_message_caption(
                caption=(query.message.caption or "") + "\n\n<b>✅ APPROVED</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=None,
            )
            await safe_answer_callback(query, "✅ Payment approved and balance credited.", show_alert=True)
            await log_event("deposit",
                f"✅ <b>Manual Deposit Approved</b>\n\n"
                f"👤 <b>User:</b> <code>{customer_id}</code>\n"
                f"💵 <b>Deposit:</b> {fmt_price(amount)}\n"
                + (f"🧾 <b>Udhar Deducted:</b> {fmt_price(debt_paid)}\n" if debt_paid > 0 else "")
                + f"💳 <b>Balance Added:</b> {fmt_price(wallet_credit)}\n"
                f"🧾 <b>UTR:</b> <code>{html.escape(str(row['utr'] or ''))}</code>\n"
                f"👮 <b>Admin:</b> <code>{user.id}</code>")
            return

        cur = conn.execute("UPDATE deposits SET status = 'rejected' WHERE tx_id = ? AND status = 'pending'", (tx_id,))
        conn.commit()
        conn.close()
        if cur.rowcount != 1:
            await safe_answer_callback(query, "⚠️ Payment was already processed.", show_alert=True)
            return
        try:
            await context.bot.send_message(
                chat_id=customer_id,
                text=(
                    f"{divider()}\n❌ <b>WRONG PAYMENT</b>\n{divider()}\n\n"
                    f"💰 <b>Amount:</b> {fmt_price(amount)}\n"
                    f"🧾 <b>UTR:</b> <code>{html.escape(str(row['utr'] or ''))}</code>\n\n"
                    f"⚠️ Your payment could <b>not</b> be verified.\n\n"
                    f"<b>Possible reasons:</b>\n"
                    f"• Wrong UTR / Transaction ID\n"
                    f"• Amount mismatch\n"
                    f"• Unclear or fake screenshot\n\n"
                    f"Please try again with correct details,\n"
                    f"or contact support: @{support_username()}"
                ),
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass
        await query.edit_message_caption(
            caption=(query.message.caption or "") + "\n\n<b>❌ REJECTED</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=None,
        )
        await safe_answer_callback(query, "❌ Marked as wrong payment.", show_alert=True)
        await log_event("deposit",
            f"❌ <b>Manual Deposit Rejected</b>\n\n"
            f"👤 <b>User:</b> <code>{customer_id}</code>\n"
            f"💵 <b>Amount:</b> {fmt_price(amount)}\n"
            f"🧾 <b>UTR:</b> <code>{html.escape(str(row['utr'] or ''))}</code>\n"
            f"👮 <b>Admin:</b> <code>{user.id}</code>")
        return

    if data == "refer_code":
        msg = (
            f"{divider()}\n"
            f"🎁 <b>REFER | CODE</b>\n"
            f"{divider()}\n\n"
            f"👇 <b>Choose an option:</b>"
        )
        rows = [
            [btn("🎁 Refer and Earn", "refer", style="success")],
            [btn("🎟 Promo Code", "redeem", style="primary")],
            [btn("← Back to Menu", "menu", style="primary")],
        ]
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(rows))
        return

    if data == "refer":
        from urllib.parse import quote as _urlquote
        try:
            bot_info = await context.bot.get_me()
            buser = (bot_info.username or BOT_USERNAME or "your_bot_username").lstrip("@")
        except Exception:
            buser = BOT_USERNAME or "TGStorecheapbot"
        ref_link = f"https://t.me/{buser}?start=ref_{user.id}"
        st = get_referral_stats(user.id)
        share_url = (
            "https://t.me/share/url?url="
            + _urlquote(ref_link, safe="")
            + "&text="
            + _urlquote(f"Join {store_name()} — Telegram accounts store! Use my link:", safe="")
        )
        pct = float(st.get("percent") or REFERRAL_PERCENT)
        msg = (
            f"✨ <b>Refer &amp; Earn Commission Program</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"✨ Invite friends and earn <b>{pct:.1f}%</b> commission into your wallet "
            f"on <b>every purchase</b> they make!\n\n"
            f"🔗 <b>Your Referral Link:</b>\n"
            f"<code>{html.escape(ref_link)}</code>\n\n"
            f"✨ <b>Your Statistics:</b>\n"
            f"• ✨ Total Invited: <b>{st['ref_count']}</b>\n"
            f"• ✨ Total Earned: <b>{fmt_price(st['total_earned'])}</b>\n\n"
            f"💡 Earnings are credited <b>instantly</b> to your wallet upon successful purchase."
        )
        rows = [
            [btn("📤 Share Link", url=share_url, style="success")],
            [btn("🔄 Refresh Stats", "refer", style="primary")],
            [btn("← Back", "refer_code", style="primary")],
            [btn("← Back to Menu", "menu", style="primary")],
        ]
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(rows))
        return

    if data == "ref_claim":
        await safe_answer_callback(query, "Commission is credited automatically on purchases — no claim needed.", show_alert=True)
        return

    if data == "guide" or data.startswith("guidepg_"):
        pages = guide_pages()
        idx = 0
        if data.startswith("guidepg_"):
            try:
                idx = int(data.split("_")[1])
            except Exception:
                idx = 0
        idx = max(0, min(idx, len(pages) - 1))
        title, body = pages[idx]

        nav = []
        if idx > 0:
            nav.append(btn("« Prev", f"guidepg_{idx-1}", style="primary"))
        nav.append(btn(f"• {idx+1}/{len(pages)} •", "noop", style="primary"))
        if idx < len(pages) - 1:
            nav.append(btn("Next »", f"guidepg_{idx+1}", style="primary"))

        kb = [nav] if nav else []
        kb.append([
            btn("🆘 SUPPORT", url=f"https://t.me/{support_username()}", style="primary"),
            btn("📢 CHANNEL", url=f"https://t.me/{channel_username()}", style="primary"),
        ])
        kb.append([
            btn("🆘 CONTACT ADMIN", "sup", style="danger"),
            btn("🏠 Home", "menu", style="primary"),
        ])

        msg = (
            f"{divider()}\n"
            f"📖 <b>{html.escape(store_name())} GUIDE</b> — {title}\n"
            f"{divider()}\n\n"
            f"{body}\n\n"
            f"⚡ <i>Use the arrows below to flip pages</i>"
        )
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb))
        return

    if data == "earn":
        db_user = get_or_create_user(user.id)
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM users WHERE referred_by = ? AND COALESCE(referral_confirmed, 0) = 1",
            (user.id,),
        )
        ref_count = cur.fetchone()[0]
        conn.close()

        rw = get_reward_row(user.id)
        gv_line = "🎉 <b>Giveaway is LIVE!</b> — tap below to claim!" if gv_active() and not gv_user_claimed(user.id) \
            else "🎉 Giveaway: claimed ✅" if gv_active() else "🎉 Giveaway: not running right now"

        claimed_today = rw["last_claim"] == _today_str()
        daily_line = f"✅ Checked in today (🔥 {rw['streak']}-day streak)" if claimed_today else "⏰ Check-in available NOW!"

        msg = (
            f"{divider()}\n"
            f"💼 <b>EARNING OPPORTUNITY</b> 💼\n"
            f"{divider()}\n\n"
            f"💰 <b>Balance:</b> <b>{fmt_price(db_user['balance'])}</b>\n"
            f"👥 <b>Friends invited:</b> {ref_count}\n"
            f"🔥 <b>Check-in streak:</b> {rw['streak']} days\n"
            f"🏆 <b>Rewards earned so far:</b> {fmt_price(rw['total_earned'])}\n"
            f"📅 <b>Daily reward:</b> {daily_line}\n"
            f"{gv_line}\n\n"
            f"{divider()}\n"
            f"💡 <b>4 WAYS TO EARN:</b>\n"
            f"🎁 <b>Refer</b> — {REFERRAL_PERCENT}% of friends' deposits, forever\n"
            f"🏆 <b>Check-in daily</b> — streak = bigger rewards 🔥\n"
            f"🎉 <b>Giveaways</b> — free balance, announced in channel\n"
            f"{divider()}"
        )
        kb = []
        if claimed_today:
            kb.append([btn("📅 CHECK-IN DONE — Tomorrow ⏰", "noop", style="primary")])
        else:
            kb.append([btn("📅 CLAIM DAILY REWARD 🔥", "daily", style="success")])
        if gv_active() and not gv_user_claimed(user.id):
            kb.append([btn("🎉 VIEW GIVEAWAY — CLAIM NOW!", "gv", style="success")])
        else:
            kb.append([btn("🎉 GIVEAWAY", "gv", style="primary")])
        kb.append([btn("🎁 REFER & EARN", "refer", style="primary")])
        kb.append([btn("🎟 REDEEM CODE", "redeem", style="primary")])
        kb.append([
            btn("« Home", "menu", style="primary"),
            btn("📖 Guide", "guide", style="primary"),
        ])
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb))
        return

    if data == "daily":
        res = claim_daily_reward(user.id)
        if res is None:
            rw = get_reward_row(user.id)
            msg = (
                f"{divider()}\n"
                f"📅 <b>ALREADY CLAIMED TODAY!</b>\n"
                f"{divider()}\n\n"
                f"🔥 <b>Your streak:</b> {rw['streak']} day(s)\n"
                f"🏆 <b>Total rewards earned:</b> {fmt_price(rw['total_earned'])}\n\n"
                f"⏰ <i>Come back tomorrow to keep the streak alive —\n"
                f"longer streak = bigger reward (up to {fmt_price(DAILY_REWARD_MAX)})!</i>"
            )
            await safe_edit_or_reply(query, msg, back_home_kb("earn"))
            return

        amount, streak, new_bal = res
        fire = "🔥" * min(streak, 7)
        msg = (
            f"{divider()}\n"
            f"🏆 <b>DAILY REWARD CLAIMED!</b>\n"
            f"{divider()}\n\n"
            f"💰 <b>You earned:</b> <b>{fmt_price(amount)}</b>\n"
            f"{fire}\n"
            f"📅 <b>Streak:</b> Day {streak}\n"
            f"💳 <b>New Balance:</b> <b>{fmt_price(new_bal)}</b>\n\n"
            f"⚡ <i>Come back tomorrow for day {streak + 1} — the streak makes it bigger!</i>"
        )
        await safe_edit_or_reply(query, msg, back_home_kb("earn"))

        await log_event("rewards",
            f"🏆 <b>Daily Reward Claimed</b>\n\n"
            f"👤 <b>User:</b> <code>{user.id}</code> ({html.escape(user.first_name)})\n"
            f"💰 <b>Amount:</b> {fmt_price(amount)}\n"
            f"🔥 <b>Streak:</b> {streak} days")
        return

    if data == "gv":
        if not gv_active():
            msg = (
                f"{divider()}\n"
                f"🎉 <b>NO GIVEAWAY RUNNING</b>\n"
                f"{divider()}\n\n"
                f"😴 Nothing to claim right now.\n\n"
                f"📢 <b>Giveaways are announced in our channel</b> — join it so you "
                f"never miss a free balance drop!"
            )
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup([
                [btn("📢 JOIN CHANNEL", url=f"https://t.me/{channel_username()}", style="primary")],
                [btn("« Back to Earn", "earn", style="primary")],
                [btn("🏠 Home", "menu", style="primary")],
            ]))
            return

        amt = gv_amount()
        mx = gv_max_claims()
        claimed = gv_claimed_count()
        left = max(0, mx - claimed)

        if gv_user_claimed(user.id):
            msg = (
                f"{divider()}\n"
                f"🎉 <b>GIVEAWAY</b>\n"
                f"{divider()}\n\n"
                f"✅ <b>You ALREADY claimed your {fmt_price(amt)}!</b>\n"
                f"💰 Check your balance — it's there ⚡\n\n"
                f"📊 <b>Slots:</b> {claimed}/{mx} claimed ({left} left)"
            )
            await safe_edit_or_reply(query, msg, back_home_kb("earn"))
            return

        if left <= 0:
            msg = (
                f"{divider()}\n"
                f"🎉 <b>GIVEAWAY ENDED</b>\n"
                f"{divider()}\n\n"
                f"😢 All {mx} slots were claimed!\n\n"
                f"📢 <i>Join the channel — the next giveaway won't wait!</i>"
            )
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup([
                [btn("📢 JOIN CHANNEL", url=f"https://t.me/{channel_username()}", style="primary")],
                [btn("« Back", "earn", style="primary")],
            ]))
            return

        msg = (
            f"{divider()}\n"
            f"🎉 <b>GIVEAWAY IS LIVE!</b> 🎉\n"
            f"{divider()}\n\n"
            f"💰 <b>Prize:</b> <b>{fmt_price(amt)}</b> — straight to your balance\n"
            f"👥 <b>Winners:</b> {mx} users\n"
            f"⚡ <b>Slots left:</b> {left}/{mx}\n\n"
            f"⏳ <i>First come, first served — grab yours NOW!</i>"
        )
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup([
            [btn("🎉 CLAIM {0} NOW!".format(fmt_price(amt)), "gv_claim", style="success")],
            [btn("« Back", "earn", style="primary")],
        ]))
        return

    if data == "gv_claim":
        if not gv_active() or gv_user_claimed(user.id) or gv_claimed_count() >= gv_max_claims():
            await safe_answer_callback(query, "⏳ Too slow — giveaway ended or already claimed!", show_alert=True)
            await safe_edit_or_reply(query, "🎉 <b>Giveaway ended.</b> Join the channel for the next one!",
                InlineKeyboardMarkup([[btn("📢 Channel", url=f"https://t.me/{channel_username()}", style="primary")],
                                      [btn("« Back", "earn", style="primary")]]))
            return

        amt = gv_amount()
        gid = gv_id()
        conn = get_db()
        conn.execute("INSERT INTO giveaway_claims (user_id, giveaway_id, amount) VALUES (?, ?, ?)",
                     (user.id, gid, amt))
        conn.commit()
        conn.close()

        new_bal = update_user_balance(user.id, amt)

        claimed_now = gv_claimed_count()
        mx = gv_max_claims()
        ended = claimed_now >= mx
        if ended:
            set_setting("gv_active", "0")

        msg = (
            f"{divider()}\n"
            f"🎉 <b>GIVEAWAY CLAIMED!</b> 🎉\n"
            f"{divider()}\n\n"
            f"💰 <b>You won:</b> <b>{fmt_price(amt)}</b>\n"
            f"💳 <b>New Balance:</b> <b>{fmt_price(new_bal)}</b>\n"
            f"🧾 <b>Slots:</b> {claimed_now}/{mx}\n\n"
            f"{'🏁 <i>That was the last slot — giveaway fully claimed!</i>' if ended else '⚡ <i>Share the bot with friends — next giveaway could be bigger!</i>'}"
        )
        await safe_edit_or_reply(query, msg, InlineKeyboardMarkup([
            [btn("🛒 SPEND IT — BUY NOW", "shop", style="success")],
            [btn("« Back to Earn", "earn", style="primary")],
        ]))

        await log_event("rewards",
            f"🎉 <b>Giveaway Claimed</b>\n\n"
            f"👤 <b>User:</b> <code>{user.id}</code> ({html.escape(user.first_name)})\n"
            f"💰 <b>Amount:</b> {fmt_price(amt)}\n"
            f"🧾 <b>Slots:</b> {claimed_now}/{mx}")
        await notify_admins(
            f"🎉 <b>Giveaway Claim</b>\n\n"
            f"👤 <b>User:</b> {html.escape(user.first_name)} (<code>{user.id}</code>)\n"
            f"💰 <b>Amount:</b> {fmt_price(amt)}\n"
            f"🧾 <b>Slots:</b> {claimed_now}/{mx}" + ("\n🏁 <b>GIVEAWAY FULLY CLAIMED — turned OFF.</b>" if ended else "")
        )
        return

    if data == "reseller":
        await safe_edit_or_reply(query, reseller_plans_msg(), reseller_plans_kb())
        return

    if data.startswith("reseller_buy_"):
        plan_key = data[len("reseller_buy_"):].strip()
        plan = RESELLER_PLANS.get(plan_key)
        if not plan:
            await safe_answer_callback(query, "Invalid plan.", show_alert=True)
            return
        price = float(plan["price"])
        plan_name = plan["name"]
        plan_code = plan["code"]
        db_user = get_or_create_user(user.id, user.username, user.first_name)
        bal = float(db_user.get("balance") or 0)
        if bal < price:
            await safe_edit_or_reply(
                query,
                (
                    "⚠️ <b>Insufficient Balance!</b>\n\n"
                    f"📦 <b>Plan:</b> {html.escape(plan_name)}\n"
                    f"💳 <b>Price:</b> {fmt_price(price)}\n"
                    f"💰 <b>Your Balance:</b> {fmt_price(bal)}\n\n"
                    f"Please deposit at least {fmt_price(price)} to continue."
                ),
                InlineKeyboardMarkup([
                    [btn(f"💳 Deposit {fmt_price(price)} & Continue", f"dep_{int(price)}", style="success")],
                    [btn("« Back", "reseller", style="primary")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            return
        conn = get_db()
        try:
            cur = conn.execute(
                "UPDATE users SET balance = balance - ?, total_orders = total_orders + 1, "
                "total_spent = total_spent + ? WHERE user_id = ? AND balance >= ?",
                (price, price, user.id, price),
            )
            if cur.rowcount != 1:
                conn.rollback()
                conn.close()
                await safe_edit_or_reply(
                    query,
                    "⚠️ <b>Insufficient Balance!</b> Please deposit and try again.",
                    InlineKeyboardMarkup([
                        [btn(f"💳 Deposit {fmt_price(price)}", f"dep_{int(price)}", style="success")],
                        [btn("« Back", "reseller", style="primary")],
                    ]),
                )
                return
            order_id = f"RSL-{uuid.uuid4().hex[:10].upper()}"
            delivered = json.dumps({
                "type": "reseller",
                "plan": plan_code,
                "plan_name": plan_name,
                "price": price,
            }, ensure_ascii=False)
            conn.execute(
                "INSERT INTO orders (order_id, user_id, product_id, amount, delivered_data) VALUES (?, ?, ?, ?, ?)",
                (order_id, user.id, 0, price, delivered),
            )
            conn.commit()
            bal_row = conn.execute("SELECT balance FROM users WHERE user_id = ?", (user.id,)).fetchone()
            new_bal = float(bal_row[0] if bal_row else 0)
        except Exception as e:
            conn.rollback()
            conn.close()
            logger.exception("Reseller buy failed: %s", e)
            await safe_edit_or_reply(
                query,
                "❌ <b>Purchase failed.</b> Please try again.",
                InlineKeyboardMarkup([[btn("« Back", "reseller", style="primary")]]),
            )
            return
        conn.close()

        context.user_data["reseller_order"] = order_id
        context.user_data["reseller_plan"] = plan_name
        context.user_data["reseller_plan_code"] = plan_code
        context.user_data["reseller_price"] = price

        await log_event(
            "purchase",
            f"🤖 <b>Reseller Purchased</b>\n\n"
            f"🪪 <code>{user.id}</code>\n"
            f"📦 {html.escape(plan_name)}\n"
            f"💰 {fmt_price(price)}\n"
            f"🧾 <code>{order_id}</code>",
        )

        if plan_code == "api_only":
            context.user_data["flow"] = "reseller_username"
            uname = f"@{user.username}" if getattr(user, "username", None) else "@yourusername"
            msg = (
                "✅ <b>PURCHASE SUCCESSFUL!</b>\n\n"
                f"📦 <b>Plan:</b> {html.escape(plan_name)}\n"
                f"💳 <b>Charged:</b> {fmt_price(price)}\n"
                f"💰 <b>New Balance:</b> {fmt_price(new_bal)}\n"
                f"📑 <b>Order:</b> <code>{order_id}</code>\n"
                "━━━━━━━━━━━━━━━━━━\n\n"
                "📩 <b>Send your username name @?</b>\n\n"
                f"<i>Example:</i> <code>{html.escape(uname)}</code>\n\n"
                "👨‍💼 Admin khud message karke API access dega."
            )
            await safe_edit_or_reply(
                query,
                msg,
                InlineKeyboardMarkup([
                    [btn("❌ Cancel", "menu", style="danger")],
                    [btn("🏠 Home", "menu", style="primary")],
                ]),
            )
            await notify_admins(
                f"🤖 <b>New Reseller Purchase</b>\n\n"
                f"🪪 <code>{user.id}</code>\n"
                f"📦 {html.escape(plan_name)} (₹149)\n"
                f"💰 {fmt_price(price)}\n"
                f"🧾 <code>{order_id}</code>\n\n"
                "⏳ Waiting for username from user…",
            )
            return

        if plan_code == "clone_bot":
            context.user_data["reseller_setup"] = {"order_id": order_id, "plan": plan_code}
            context.user_data["flow"] = "reseller_token"
            await safe_edit_or_reply(
                query,
                f"✅ <b>PURCHASE SUCCESSFUL!</b>\n\n"
                f"📦 <b>Plan:</b> Cheap API Clone Bot\n"
                f"💳 <b>Charged:</b> {fmt_price(price)}\n"
                f"💰 <b>Balance:</b> {fmt_price(new_bal)}\n"
                f"📑 <b>Order:</b> <code>{order_id}</code>\n"
                f"━━━━━━━━━━━━━━━━━━\n\n"
                f"<b>1/8 — Bot Token</b>\n"
                f"Send your @BotFather token.\n"
                f"Example: <code>123456789:AAFxxxxxxxx</code>\n\n"
                f"<i>/cancel to stop (no refund).</i>",
                InlineKeyboardMarkup([[btn("❌ Cancel", "menu", style="danger")]]),
            )
            await notify_admins(
                f"🤖 <b>New Clone Bot Purchase</b>\n\n"
                f"🪪 <code>{user.id}</code> {html.escape(user.first_name or '')}\n"
                f"💰 {fmt_price(price)} · <code>{order_id}</code>\n"
                f"⏳ Collecting setup details…",
            )
            return

        context.user_data["flow"] = "reseller_details"
        msg = (
            "✅ <b>PURCHASE SUCCESSFUL!</b>\n\n"
            f"📦 <b>Plan:</b> {html.escape(plan_name)}\n"
            f"💳 <b>Charged:</b> {fmt_price(price)}\n"
            f"💰 <b>New Balance:</b> {fmt_price(new_bal)}\n"
            f"📑 <b>Order:</b> <code>{order_id}</code>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "Please send your <b>Bot Token</b> and <b>Admin User ID</b>.\n\n"
            "<b>Example:</b>\n"
            "<code>Bot token - 123456:AAFxxxxxxxx\n"
            "Chat id - 0000000000\n"
            "Username - @xyz</code>\n\n"
            "<i>Send the details in the next message.</i>"
        )
        await safe_edit_or_reply(
            query,
            msg,
            InlineKeyboardMarkup([
                [btn("❌ Cancel", "menu", style="danger")],
                [btn("🏠 Home", "menu", style="primary")],
            ]),
        )
        await notify_admins(
            f"🤖 <b>New Reseller Purchase</b>\n\n"
            f"🪪 <code>{user.id}</code>\n"
            f"📦 {html.escape(plan_name)}\n"
            f"💰 {fmt_price(price)}\n"
            f"🧾 <code>{order_id}</code>\n\n"
            "⏳ Waiting for details from user…",
        )
        return

    if data == "redeem":
        context.user_data["flow"] = "redeem_code"
        await safe_edit_or_reply(
            query,
            f"{divider()}\n"
            f"🎟 <b>REDEEM PROMO CODE</b>\n"
            f"{divider()}\n\n"
            f"✍️ <b>Send your promo code now</b>\n\n"
            f"📌 <i>Codes drop in our channel — join so you never miss one!</i>",
            InlineKeyboardMarkup([
                [btn("📢 JOIN CHANNEL", url=f"https://t.me/{channel_username()}", style="primary")],
                [btn("← Back", "refer_code", style="primary")],
                [btn("❌ Cancel", "menu", style="danger")],
            ])
        )
        return

    if data.startswith("alme_"):
        country = data[5:]
        if alert_subscribed(user.id, country):
            await safe_answer_callback(query, "✅ You're already on the alert list!", show_alert=True)
            return
        alert_subscribe(user.id, country)
        await safe_answer_callback(query, f"🔔 Done! You'll be pinged when {country} restocks.", show_alert=True)
        await safe_edit_or_reply(
            query,
            f"{divider()}\n"
            f"🔔 <b>ALERT SET!</b>\n"
            f"{divider()}\n\n"
            f"🌍 <b>{country}</b> — you're on the restock list.\n\n"
            f"⚡ <i>The moment it's back, you get a DM with a BUY button.\n"
            f"Tell your friends to set theirs too — restocks sell out FAST!</i>",
            InlineKeyboardMarkup([
                [btn("🛒 Browse Other Stock", "shop", style="success")],
                [btn("« Back", "shop", style="primary"),
                 btn("🏠 Home", "menu")],
            ])
        )
        return

    if data == "support":
        await safe_edit_or_reply(query, support_message(), support_info_kb())
        return

    if data == "sup":
        if not ALLOW_SUPPORT_TICKETS:
            await safe_edit_or_reply(query,
                f"🆘 <b>Support:</b> @{support_username()}",
                back_home_kb("menu"))
            return
        context.user_data["flow"] = "support_msg"
        await safe_edit_or_reply(
            query,
            f"{divider()}\n"
            f"🆘 <b>CONTACT ADMIN</b>\n"
            f"{divider()}\n\n"
            f"✍️ <b>Send your issue now</b> — text or screenshot:\n\n"
            f"▪️ Payment done but not verified 💳\n"
            f"▪️ OTP not received 🔑\n"
            f"▪️ Account problem 📱\n"
            f"▪️ Anything else 💬\n\n"
            f"📨 <i>Your message goes straight to the admins with your ID —\n"
            f"they'll reply right here in this chat.</i>",
            InlineKeyboardMarkup([[btn("❌ Cancel", "sup_cancel", style="danger")]])
        )
        return

    if data == "sup_cancel":
        context.user_data.pop("flow", None)
        await safe_edit_or_reply(query, "🚫 <b>Cancelled.</b>", main_menu_kb(user.id))
        return

    if data == "adm" or data.startswith("adm_") or data.startswith("stk_") or data.startswith("estk_") or \
       data.startswith("aedit_") or data.startswith("aed_") or data.startswith("aeage_") or \
       data.startswith("pr_") or data.startswith("prc_") or data.startswith("us_") or data.startswith("cfg_") or \
       data.startswith("bc_") or data.startswith("nac_") or data.startswith("tgl_") or \
       data.startswith("rm") or data.startswith("acc_cancel") or data == "us_ban_do" or \
       data.startswith("agv_") or data.startswith("supr_") or \
       data.startswith("alme_") or data.startswith("prt_") or data.startswith("pc_") or \
       data.startswith("sess") or data.startswith("bq_") or data.startswith("admex") or \
       data.startswith("fsch_") or data == "adm_pending":

        if not is_admin(user.id):
            await safe_answer_callback(query, "❌ Admins only!", show_alert=True)
            return

        if data == "adm":
            clear_acc_flow(context)
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM users")
            total_users = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM tg_accounts WHERE is_sold = 0")
            available = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM tg_accounts")
            total_acc = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM orders WHERE date(created_at) = date('now','localtime')")
            today_orders = cur.fetchone()[0]
            cur.execute("SELECT COALESCE(SUM(amount),0) FROM orders WHERE date(created_at) = date('now','localtime')")
            today_rev = float(cur.fetchone()[0] or 0)
            cur.execute("SELECT COALESCE(SUM(amount),0) FROM orders")
            revenue = float(cur.fetchone()[0] or 0)
            conn.close()

            goal_target = 10000.0
            goal_pct = min(100.0, (today_rev / goal_target) * 100.0) if goal_target else 0.0
            filled = int(round(goal_pct / 10))
            bar = "█" * filled + "░" * (10 - filled)

            stock_warn = ""
            if available <= 0:
                stock_warn = "\n⚠️ <b>No stock uploaded yet.</b>"

            msg = (
                f"✦━━━━━━━━━━━━━━━━━━━━✦\n"
                f"      <b>ADMIN CONSOLE</b>\n"
                f"✦━━━━━━━━━━━━━━━━━━━━✦\n\n"
                f"<i>Admin · {html.escape(store_name())}</i>\n\n"
                f"💰 <b>Revenue today:</b> {fmt_price(today_rev)}\n"
                f"🧾 <b>Orders today:</b> {today_orders}\n"
                f"👥 <b>Users:</b> {total_users}\n"
                f"📦 <b>Stock:</b> {available}\n\n"
                f"🎯 <b>Goal:</b> {bar} {goal_pct:.0f}% ({fmt_price(today_rev)} of {fmt_price(goal_target)})"
                f"{stock_warn}"
            )
            await safe_edit_or_reply(query, msg, admin_kb())
            return

        if data == "adm_stats":
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM users")
            users = int(cur.fetchone()[0] or 0)
            cur.execute("SELECT COUNT(*) FROM tg_accounts WHERE is_sold = 0")
            available = int(cur.fetchone()[0] or 0)

            today = ist_today()
            week_start = ist_week_start()

            cur.execute(
                "SELECT COUNT(*) FROM users WHERE date(joined_at) = date(?)",
                (today,),
            )
            today_users = int(cur.fetchone()[0] or 0)

            cheap_filter = (
                """(delivered_data LIKE '%"source": "cheap"%'
                    OR delivered_data LIKE '%"type": "cheap"%'
                    OR order_id LIKE 'ord_%'
                    OR order_id LIKE 'CAPI%')"""
            )

            cur.execute(
                f"""
                SELECT COUNT(*) FROM orders
                WHERE date(created_at) >= date(?)
                  AND {cheap_filter}
                """,
                (week_start,),
            )
            week_sold = int(cur.fetchone()[0] or 0)

            cur.execute(
                f"""
                SELECT COUNT(*), COALESCE(SUM(amount),0) FROM orders
                WHERE date(created_at) = date(?)
                  AND {cheap_filter}
                """,
                (today,),
            )
            today_sold, today_sales = cur.fetchone()
            today_sold = int(today_sold or 0)
            today_sales = float(today_sales or 0)

            cur.execute(
                f"""
                SELECT delivered_data, amount FROM orders
                WHERE date(created_at) = date(?)
                  AND {cheap_filter}
                """,
                (today,),
            )
            today_api_cost = 0.0
            today_profit = 0.0
            PROFIT_DISPLAY_PCT = 60.0
            for row_dd in cur.fetchall() or []:
                try:
                    dd = row_dd[0] or ""
                    amt = float(row_dd[1] or 0)
                except Exception:
                    continue
                cost = None
                try:
                    obj = json.loads(dd) if isinstance(dd, str) and dd.strip().startswith("{") else {}
                    if isinstance(obj, dict):
                        for k in ("api_price", "api_cost", "cost", "supplier_price"):
                            if obj.get(k) is not None:
                                cost = float(obj[k])
                                break
                except Exception:
                    cost = None
                if cost is None or cost <= 0:
                    cost = amt
                today_api_cost += max(0.0, float(cost or 0))
                today_profit += max(0.0, float(amt or 0)) * (PROFIT_DISPLAY_PCT / 100.0)

            cur.execute("SELECT COALESCE(SUM(balance),0) FROM users")
            user_bal = float(cur.fetchone()[0] or 0)
            try:
                cur.execute(
                    "SELECT COALESCE(SUM(amount),0) FROM deposits WHERE status IN ('approved','success','completed')"
                )
                dep_total = float(cur.fetchone()[0] or 0)
            except Exception:
                dep_total = 0.0
            cur.execute(
                "SELECT COUNT(*) FROM orders WHERE date(created_at) = date(?)",
                (today,),
            )
            orders_today = int(cur.fetchone()[0] or 0)
            conn.close()

            api_bal_txt = "—"
            try:
                bal_res = await cheap_request("GET", "/wallet")
                if not bal_res.get("ok"):
                    bal_res = await cheap_request("GET", "/me")
                bd = bal_res.get("data") if isinstance(bal_res.get("data"), dict) else {}
                bal_val = None
                if isinstance(bd, dict):
                    bal_val = bd.get("balance") or bd.get("balance_inr") or bd.get("balance_rs")
                    if bal_val is None and isinstance(bd.get("wallet"), dict):
                        bal_val = bd["wallet"].get("balance")
                if bal_val is not None:
                    try:
                        api_bal_txt = fmt_price(float(bal_val))
                    except Exception:
                        api_bal_txt = str(bal_val)
            except Exception as e:
                logger.debug("api balance: %s", e)

            sep = "━━━━━━━━━━━━━━━━━━━━"
            nl = "\n"
            msg = (
                f"📈 <b>FULL STATISTICS</b>{nl}"
                f"{sep}{nl}"
                f"👤 Total Users › <b>{users:,}</b>{nl}"
                f"🆕 New Today › <b>+{today_users}</b>{nl}"
                f"📋 Local Stock › <b>{available}</b>{nl}{nl}"
                f"📲 <b>CHEAP API</b>{nl}"
                f"📅 Weekly Sales › <b>{week_sold}</b>{nl}"
                f"📈 Today Sold › <b>{today_sold}</b>{nl}"
                f"💰 API Balance › <b>{api_bal_txt}</b>{nl}"
                f"💰 Today API Cost › <b>{fmt_price(today_api_cost)}</b>{nl}"
                f"📈 Today Profit › <b>{fmt_price(today_profit)}</b>{nl}"
                f"<i>(each sale × 60% · IST {html.escape(today)})</i>{nl}{nl}"
                f"💰 Total Deposits › <b>{fmt_price(dep_total)}</b>{nl}"
                f"👛 User Wallets › <b>{fmt_price(user_bal)}</b>{nl}"
                f"🛒 Orders Today › <b>{orders_today}</b>{nl}"
                f"{sep}{nl}"
                f"<i>{html.escape(ist_fmt())}</i>"
            )
            await safe_edit_or_reply(query, msg, back_home_kb("adm"))
            return

        if data == "adm_add_admin":
            context.user_data["flow"] = "add_admin_id"
            await safe_edit_or_reply(
                query,
                f"{divider()}\n➕ <b>ADD ADMIN</b>\n{divider()}\n\n"
                f"Send the user's <b>Telegram chat ID</b> (numeric).\n"
                f"Example: <code>0000000000</code>\n\n"
                f"Current admins:\n" +
                "\n".join(f"• <code>{i}</code>" for i in list_all_admin_ids()[:30]),
                InlineKeyboardMarkup([[btn("« Cancel", "adm", style="primary")]]),
            )
            return

        if data == "adm_edit_details":
            conn = get_db()
            rows = conn.execute(
                "SELECT * FROM tg_accounts WHERE is_sold = 0 ORDER BY id DESC LIMIT 50"
            ).fetchall()
            conn.close()
            if not rows:
                await safe_edit_or_reply(query, "📦 <b>No unsold stock available.</b>", admin_stock_kb())
                return
            kb = []
            for r in rows[:50]:
                flag = r["flag_emoji"] or country_flag(r["country"] or "")
                label = f"{flag} {r['country']} • {get_age_label(r['age_months'])} • {fmt_price(r['price'])}"
                kb.append([btn(label[:60], f"aedit_{r['id']}", style="primary")])
            kb.append([btn("« Back", "adm_stock", style="primary")])
            await safe_edit_or_reply(
                query,
                f"{divider()}\n✏️ <b>EDIT ACCOUNT DETAILS</b>\n{divider()}\n\n"
                f"👇 <i>Select an account:</i>",
                InlineKeyboardMarkup(kb),
            )
            return

        if data.startswith("aedit_"):
            try:
                aid = int(data.split("_", 1)[1])
            except Exception:
                return
            acc = get_account_by_id(aid)
            if not acc or acc["is_sold"]:
                await safe_answer_callback(query, "❌ Account not found or already sold.", show_alert=True)
                return
            context.user_data["edit_account_id"] = aid
            flag = acc["flag_emoji"] or country_flag(acc["country"] or "")
            msg = (
                f"{divider()}\n✏️ <b>ACCOUNT DETAILS</b>\n{divider()}\n\n"
                f"📱 <b>Account:</b> <code>{html.escape(acc['phone'])}</code>\n"
                f"🌍 <b>Country:</b> {flag} {html.escape(acc['country'] or '—')}\n"
                f"⏳ <b>Age:</b> {html.escape(get_age_label(acc['age_months']))}\n"
                f"🔐 <b>2FA:</b> {'✅ Included' if acc['has_2fa'] else '❌ None'}\n"
                f"💰 <b>Price:</b> {fmt_price(acc['price'])}\n"
                f"📝 <b>Bio:</b> {html.escape(acc['bio'] or '—')}\n\n"
                f"👇 <i>Select what you want to change:</i>"
            )
            kb = [
                [btn("🌍 Country / Flag", f"aed_country_{aid}", style="primary")],
                [btn("⏳ Account Age", f"aed_age_{aid}", style="primary")],
                [btn("🔐 2FA ON / OFF", f"aed_2fa_{aid}", style="primary")],
                [btn("💰 Price", f"aed_price_{aid}", style="primary")],
                [btn("📝 Bio", f"aed_bio_{aid}", style="primary")],
                [btn("« Back", "adm_edit_details", style="primary")],
            ]
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb))
            return

        if data.startswith("aed_2fa_"):
            try:
                aid = int(data.split("_")[-1])
            except Exception:
                return
            acc = get_account_by_id(aid)
            if not acc or acc["is_sold"]:
                await safe_answer_callback(query, "❌ Account unavailable.", show_alert=True)
                return
            new_val = 0 if acc["has_2fa"] else 1
            conn = get_db()
            conn.execute("UPDATE tg_accounts SET has_2fa = ? WHERE id = ? AND is_sold = 0", (new_val, aid))
            conn.commit(); conn.close()
            await safe_answer_callback(query, "2FA updated.")
            context.user_data["edit_account_id"] = aid

            acc = get_account_by_id(aid)
            flag = acc["flag_emoji"] or country_flag(acc["country"] or "")
            msg = (
                f"{divider()}\n✏️ <b>ACCOUNT DETAILS</b>\n{divider()}\n\n"
                f"📱 <b>Account:</b> <code>{html.escape(acc['phone'])}</code>\n"
                f"🌍 <b>Country:</b> {flag} {html.escape(acc['country'] or '—')}\n"
                f"⏳ <b>Age:</b> {html.escape(get_age_label(acc['age_months']))}\n"
                f"🔐 <b>2FA:</b> {'✅ Included' if acc['has_2fa'] else '❌ None'}\n"
                f"💰 <b>Price:</b> {fmt_price(acc['price'])}\n"
                f"📝 <b>Bio:</b> {html.escape(acc['bio'] or '—')}\n"
            )
            kb=[[btn("🌍 Country / Flag", f"aed_country_{aid}", style="primary")],[btn("⏳ Account Age", f"aed_age_{aid}", style="primary")],[btn("🔐 2FA ON / OFF", f"aed_2fa_{aid}", style="primary")],[btn("💰 Price", f"aed_price_{aid}", style="primary")],[btn("📝 Bio", f"aed_bio_{aid}", style="primary")],[btn("« Back", "adm_edit_details", style="primary")]]
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb))
            return

        if data.startswith("aed_age_"):
            try: aid=int(data.split("_")[-1])
            except Exception: return
            if not get_account_by_id(aid): return
            context.user_data["edit_account_id"] = aid
            await safe_edit_or_reply(query, f"{divider()}\n⏳ <b>CHANGE ACCOUNT AGE</b>\n{divider()}\n\n👇 Select new age:", InlineKeyboardMarkup([
                [btn("🌱 Fresh (0-1m)", f"aeage_{aid}_0", style="success"), btn("⏳ 1 Month", f"aeage_{aid}_1", style="success")],
                [btn("⏳ 2 Months", f"aeage_{aid}_2", style="success"), btn("⏳ 3 Months", f"aeage_{aid}_3", style="success")],
                [btn("🏆 6 Months", f"aeage_{aid}_6", style="success"), btn("👑 1 Year", f"aeage_{aid}_12", style="success")],
                [btn("« Back", f"aedit_{aid}", style="primary")],
            ]))
            return

        if data.startswith("aeage_"):
            parts=data.split("_")
            try: aid=int(parts[1]); months=int(parts[2])
            except Exception: return
            conn=get_db(); conn.execute("UPDATE tg_accounts SET age_months=? WHERE id=? AND is_sold=0",(months,aid)); conn.commit(); conn.close()
            await safe_answer_callback(query, "Age updated.")
            acc=get_account_by_id(aid)
            await safe_edit_or_reply(query, f"✅ <b>Age updated:</b> {html.escape(get_age_label(acc['age_months']))}", InlineKeyboardMarkup([[btn("✏️ Back to Details", f"aedit_{aid}", style="primary")],[btn("📦 Stock Manager", "adm_stock", style="primary")]]))
            return

        if data.startswith("aed_price_"):
            try: aid=int(data.split("_")[-1])
            except Exception: return
            acc=get_account_by_id(aid)
            if not acc: return
            context.user_data["edit_account_id"]=aid; context.user_data["flow"]="edit_detail_price"
            await safe_edit_or_reply(query, f"💰 <b>CHANGE PRICE</b>\n\nCurrent: <b>{fmt_price(acc['price'])}</b>\n\nSend the new price:", InlineKeyboardMarkup([[btn("❌ Cancel", f"aedit_cancel_{aid}", style="danger")]]))
            return

        if data.startswith("aed_bio_"):
            try: aid=int(data.split("_")[-1])
            except Exception: return
            acc=get_account_by_id(aid)
            if not acc: return
            context.user_data["edit_account_id"]=aid; context.user_data["flow"]="edit_detail_bio"
            await safe_edit_or_reply(query, f"📝 <b>CHANGE BIO</b>\n\nCurrent: <code>{html.escape(acc['bio'] or '—')}</code>\n\nSend new bio (max 70 chars). Send <code>-</code> to clear.", InlineKeyboardMarkup([[btn("❌ Cancel", f"aedit_cancel_{aid}", style="danger")]]))
            return

        if data.startswith("aed_country_"):
            try: aid=int(data.split("_")[-1])
            except Exception: return
            acc=get_account_by_id(aid)
            if not acc: return
            context.user_data["edit_account_id"]=aid; context.user_data["flow"]="edit_detail_country"
            await safe_edit_or_reply(query, f"🌍 <b>CHANGE COUNTRY / FLAG</b>\n\nCurrent: {html.escape(acc['country'])} {acc['flag_emoji'] or country_flag(acc['country'])}\n\nSend: <code>Country 🇯🇵</code>", InlineKeyboardMarkup([[btn("❌ Cancel", f"aedit_cancel_{aid}", style="danger")]]))
            return

        if data.startswith("aedit_cancel_"):
            try: aid=int(data.split("_")[-1])
            except Exception: return
            context.user_data.pop("flow",None); context.user_data.pop("edit_account_id",None)
            await safe_edit_or_reply(query, "🚫 <b>Edit cancelled.</b>", admin_stock_kb())
            return

        if data == "adm_change_bio":
            clear_acc_flow(context)
            context.user_data["flow"] = "admin_bio_phone"
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📝 <b>CHANGE ACCOUNT BIO</b>\n{divider()}\n\n"
                f"📱 Send the <b>phone number</b> whose bio you want to change.\n\n"
                f"Example: <code>+919000000000</code>\n\n"
                f"👇 <i>Works for any account in the stock.</i>",
                InlineKeyboardMarkup([[btn("❌ Cancel", "adm_bio_cancel", style="danger")]]),
            )
            return

        if data == "adm_bio_cancel":
            clear_acc_flow(context)
            await safe_edit_or_reply(query, "🚫 <b>Bio change cancelled.</b>", admin_stock_kb())
            return

        if data == "adm_stock":
            stocks = get_all_stock_countries()
            in_stock = sum(1 for s in stocks if not s["off"] and s["stock"] > 0)
            off_ct = sum(1 for s in stocks if s["off"])
            msg = (
                f"{divider()}\n📦 <b>STOCK MANAGER</b> 📦\n{divider()}\n\n"
                f"🟩 <b>Countries live:</b> {in_stock}\n"
                f"🟥 <b>Marked out of stock:</b> {off_ct}\n\n"
                f"👇 <i>Choose an action:</i>"
            )
            await safe_edit_or_reply(query, msg, admin_stock_kb())
            return

        if data == "adm_edit_stock":
            stocks = [s for s in get_all_stock_countries() if s["stock"] > 0]
            if not stocks:
                await safe_edit_or_reply(query, "📦 <b>No stock available to edit.</b>", admin_stock_kb())
                return
            kb = [[btn(f"{s['flag']} {s['country']} 〔{s['stock']}〕", f"estk_{s['country']}", style="primary")] for s in stocks]
            kb.append([btn("« Back", "adm_stock", style="primary")])
            await safe_edit_or_reply(
                query,
                f"{divider()}\n✏️ <b>EDIT STOCK COUNTRY / FLAG</b>\n{divider()}\n\n"
                f"👇 <i>Select the stock whose name/flag you want to change:</i>",
                InlineKeyboardMarkup(kb),
            )
            return

        if data.startswith("estk_"):
            country = data[5:]
            conn = get_db()
            row = conn.execute(
                "SELECT country, flag_emoji, COUNT(*) AS stock FROM tg_accounts WHERE country = ? AND is_sold = 0 GROUP BY country",
                (country,),
            ).fetchone()
            conn.close()
            if not row:
                await safe_answer_callback(query, "⚠️ Stock not found or already sold.", show_alert=True)
                await safe_edit_or_reply(query, "📦 <b>That stock is no longer available.</b>", admin_stock_kb())
                return
            context.user_data["stock_edit_country"] = country
            context.user_data["flow"] = "stock_edit_name"
            await safe_edit_or_reply(
                query,
                f"{divider()}\n✏️ <b>CHANGE COUNTRY NAME</b>\n{divider()}\n\n"
                f"🌍 Current: {row['flag_emoji'] or '🌍'} <b>{html.escape(country)}</b>\n"
                f"📦 Stock: <b>{row['stock']}</b>\n\n"
                f"📝 Send the <b>new country name</b>.\n"
                f"Example: <code>Japan</code>",
                InlineKeyboardMarkup([[btn("❌ Cancel", "stk_edit_cancel", style="danger")]]),
            )
            return

        if data == "stk_edit_cancel":
            context.user_data.pop("stock_edit_country", None)
            context.user_data.pop("stock_edit_new_country", None)
            context.user_data.pop("flow", None)
            await safe_edit_or_reply(query, "🚫 <b>Stock edit cancelled.</b>", admin_stock_kb())
            return

        if data == "stk_edit_flag_cancel":
            context.user_data.pop("stock_edit_country", None)
            context.user_data.pop("stock_edit_new_country", None)
            context.user_data.pop("flow", None)
            await safe_edit_or_reply(query, "🚫 <b>Stock edit cancelled.</b>", admin_stock_kb())
            return

        if data == "adm_otp_reset":
            stopped = 0
            for ph in list(_active_clients.keys()):
                try:
                    await stop_otp_session(ph)
                    stopped += 1
                except Exception:
                    pass
            conn = get_db()
            cur = conn.cursor()
            cur.execute("UPDATE tg_accounts SET is_monitoring = 0 WHERE is_sold = 1 AND is_logged_in = 0")
            queued = cur.rowcount
            conn.commit()
            conn.close()
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🔁 <b>OTP FORWARDER RESTARTED</b>\n{divider()}\n\n"
                f"🛑 <b>Active clients stopped:</b> {stopped}\n"
                f"♻️ <b>Sessions queued for restart:</b> {queued}\n\n"
                f"⏳ <i>The sync loop re-connects everything within ~10 seconds.\n"
                f"Dead sessions (revoked/invalid) are reported to admins separately — "
                f"re-add those via 🔑 Add via LOGIN.</i>",
                admin_stock_kb(),
            )
            await log_event("admin",
                f"🔁 <b>OTP Forwarder Restarted</b>\n\n"
                f"🛑 <b>Stopped:</b> {stopped}\n♻️ <b>Queued:</b> {queued}\n"
                f"👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "stk_login" or data == "stk_manual":
            mode = "login" if data == "stk_login" else "manual"
            clear_acc_flow(context)
            context.user_data["flow"] = "acc_phone"
            context.user_data["acc_mode"] = mode

            if mode == "login":
                msg = (
                    f"{divider()}\n🔑 <b>ADD ACCOUNT — REAL LOGIN</b>\n{divider()}\n\n"
                    f"1️⃣ Send the <b>phone number</b> (with country code)\n\n"
                    f"📝 <i>Example:</i> <code>+919000000000</code>\n\n"
                    f"⚡ The bot will receive the OTP itself, then ask you:\n"
                    f"   📲 OTP code → 🔐 2FA (if any) → 🌍 country → ⏳ age → 💰 price"
                )
            else:
                msg = (
                    f"{divider()}\n📝 <b>QUICK ADD ACCOUNT</b>\n{divider()}\n\n"
                    f"1️⃣ Send the <b>phone number</b> (with country code)\n\n"
                    f"📝 <i>Example:</i> <code>+919000000000</code>\n\n"
                    f"⚡ Then you'll pick: 🌍 country → ⏳ age → 💰 price"
                )
            await safe_edit_or_reply(query, msg, new_acc_cancel_kb())
            return

        if data == "acc_cancel":
            phone = (context.user_data.get("new_acc") or {}).get("phone")
            if phone:
                await _cancel_pending(phone)
            clear_acc_flow(context)
            await safe_edit_or_reply(query, "🚫 <b>Adding cancelled.</b>", admin_stock_kb())
            return

        if data == "nac_cty_other":
            context.user_data["flow"] = "acc_country_other"
            await safe_edit_or_reply(
                query,
                "🌍 <b>Custom Country</b>\n\n📝 Send the country name (e.g. <code>Japan</code>):",
                new_acc_cancel_kb(),
            )
            return

        if data.startswith("nac_cty_"):
            country = data[8:]
            acc = context.user_data.get("new_acc") or {}
            acc["country"] = country
            acc["flag"] = country_flag(country)
            context.user_data["new_acc"] = acc
            context.user_data["flow"] = "acc_age"
            await show_age_buttons(query, acc)
            return

        if data == "nac_age_custom":
            context.user_data["flow"] = "acc_age_custom"
            await safe_edit_or_reply(
                query,
                "⏳ <b>Custom Age</b>\n\n📝 Send the age in <b>months</b> (e.g. <code>5</code> = 5 months):",
                new_acc_cancel_kb(),
            )
            return

        if data.startswith("nac_age_"):
            try:
                months = int(data[8:])
            except Exception:
                return
            acc = context.user_data.get("new_acc") or {}
            acc["age_months"] = months
            context.user_data["new_acc"] = acc
            context.user_data["flow"] = "acc_price"
            await show_price_buttons(query, acc)
            return

        if data == "nac_price_cust":
            context.user_data["flow"] = "acc_price_custom"
            await safe_edit_or_reply(
                query,
                f"💰 <b>Custom Price</b>\n\n📝 Send the price (e.g. <code>30</code> or <code>₹30</code>):",
                new_acc_cancel_kb(),
            )
            return

        if data.startswith("nac_price_"):
            acc = context.user_data.get("new_acc") or {}
            base = float(acc.get("base_price") or default_price())
            if data == "nac_price_d":
                acc["price"] = base
            elif data == "nac_price_d10":
                acc["price"] = base + 10
            elif data == "nac_price_d25":
                acc["price"] = base + 25
            context.user_data["new_acc"] = acc
            context.user_data["flow"] = "acc_confirm"
            await show_new_acc_confirm(query, acc)
            return

        if data == "nac_save":
            acc = context.user_data.get("new_acc") or {}
            if not acc.get("phone") or not acc.get("country"):
                await safe_edit_or_reply(query, "❌ Flow expired. Start again from 📦 Stock Manager.", admin_stock_kb())
                return

            phone = acc["phone"]
            price = float(acc.get("price") or default_price())
            country = acc["country"]
            flag = acc.get("flag") or country_flag(country)
            age_months = int(acc.get("age_months") or 0)
            session_string = acc.get("session_string") or f"SESSION_{phone}_{secrets.token_hex(16)}"
            has_2fa = 1 if acc.get("two_fa") else 0

            conn = get_db()
            conn.execute("""
                INSERT OR REPLACE INTO tg_accounts
                (phone, session_string, api_id, api_hash, price, usd_price, country,
                 flag_emoji, age_months, has_2fa, two_fa_password, bio)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                phone, session_string,
                acc.get("api_id") or DEFAULT_API_ID,
                acc.get("api_hash") or DEFAULT_API_HASH,
                price, round(price / 100.0, 2), country, flag, age_months,
                has_2fa, acc.get("two_fa") or "", acc.get("bio") or "",
            ))
            conn.commit()
            conn.close()

            mode_label = "🔑 Real Login" if acc.get("session_string") else "📝 Quick Add"
            msg = (
                f"{divider()}\n✅ <b>ACCOUNT ADDED TO STOCK!</b>\n{divider()}\n\n"
                f"📱 <b>Phone:</b> <code>{phone}</code>\n"
                f"{flag} <b>Country:</b> {country}\n"
                f"⏳ <b>Age:</b> {get_age_label(age_months)}\n"
                f"💰 <b>Price:</b> <b>{fmt_price(price)}</b>\n"
                f"📝 <b>Bio:</b> {html.escape(acc.get('bio') or '—')}\n"
                f"🔐 <b>2FA:</b> {'✅ ' + acc['two_fa'] if acc.get('two_fa') else '❌ None'}\n"
                f"⚡ <b>Method:</b> {mode_label}\n"
                f"{divider()}\n\n"
                f"🟢 <i>It is LIVE in the shop right now!</i>"
            )
            clear_acc_flow(context)
            await safe_edit_or_reply(query, msg, admin_stock_kb())

            await log_event("account_added",
                f"📦 <b>Account Added ({mode_label})</b>\n\n"
                f"📱 <b>Phone:</b> <code>{phone}</code>\n"
                f"🌍 <b>Country:</b> {flag} {country}\n"
                f"⏳ <b>Age:</b> {get_age_label(age_months)}\n"
                f"💰 <b>Price:</b> {fmt_price(price)}\n"
                f"🔐 <b>2FA:</b> {'Yes' if has_2fa else 'No'}\n"
                f"👤 <b>Added By:</b> {html.escape(user.first_name)}")

            try:
                asyncio.create_task(announce_restock(context, country))
            except Exception as e:
                logger.debug(f"restock announce failed: {e}")
            return

        if data == "adm_toggle":
            await show_toggle_view(query)
            return

        if data.startswith("tgl_"):
            country = data[4:].lower()
            new_val = "0" if country_off(country) else "1"
            set_setting(f"off:{country}", new_val)
            await show_toggle_view(query)
            state = "🟥 OUT OF STOCK (hidden from buyers)" if new_val == "1" else "🟢 IN STOCK (visible)"
            await safe_answer_callback(query, f"{country.capitalize()} → {state}", show_alert=True)
            await log_event("admin",
                f"🔄 <b>Stock Toggle</b>\n\n🌍 <b>Country:</b> {country.capitalize()}\n"
                f"📊 <b>Status:</b> {state}\n👤 <b>By:</b> {html.escape(user.first_name)}")
            if new_val == "0":
                try:
                    asyncio.create_task(announce_restock(context, country.capitalize()))
                except Exception as e:
                    logger.debug(f"restock announce failed: {e}")
            return

        if data == "adm_remove":
            stocks = [s for s in get_all_stock_countries() if s["stock"] > 0]
            if not stocks:
                await safe_edit_or_reply(query, "📦 <b>No unsold stock to remove.</b>", admin_stock_kb())
                return
            kb = [[btn(f"{s['flag']} {s['country']} 〔{s['stock']}〕", f"rm_{s['country']}", style="danger")] for s in stocks]
            kb.append([btn("« Back", "adm_stock", style="primary")])
            await safe_edit_or_reply(
                query,
                f"🗑 <b>REMOVE STOCK</b>\n\n⚠️ <i>This permanently deletes unsold accounts.\nTap a country:</i>",
                InlineKeyboardMarkup(kb)
            )
            return

        if data.startswith("rm_") and not data.startswith("rmok_"):
            country = data[3:]
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM tg_accounts WHERE country LIKE ? AND is_sold = 0", (f"{country}%",))
            count = cur.fetchone()[0]
            conn.close()
            await safe_edit_or_reply(
                query,
                f"⚠️ <b>CONFIRM DELETE</b>\n\n🌍 <b>{country}</b> — {count} unsold account(s)\n\n"
                f"❗ <i>This cannot be undone!</i>",
                InlineKeyboardMarkup([
                    [btn("🗑 YES, DELETE", f"rmok_{country}", style="danger")],
                    [btn("« Cancel", "adm_remove", style="primary")],
                ])
            )
            return

        if data.startswith("rmok_"):
            country = data[5:]
            conn = get_db()
            cur = conn.cursor()
            cur.execute("DELETE FROM tg_accounts WHERE country LIKE ? AND is_sold = 0", (f"{country}%",))
            deleted = cur.rowcount
            conn.commit()
            conn.close()
            await safe_edit_or_reply(
                query,
                f"🗑 <b>Deleted</b> {deleted} unsold account(s) for <b>{country}</b>.",
                admin_stock_kb(),
            )
            await log_event("admin",
                f"🗑 <b>Stock Removed</b>\n\n🌍 <b>Country:</b> {country}\n"
                f"📦 <b>Deleted:</b> {deleted} account(s)\n👤 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "adm_pricing":
            msg = (
                f"{divider()}\n💰 <b>PRICING CENTER</b> 💰\n{divider()}\n\n"
                f"⚙️ <b>Default price:</b> {fmt_price(default_price())}\n"
                f"📈 <b>Cheap API margin:</b> {get_cheap_markup_pct():.1f}%\n\n"
                f"🌍 Change the price of a whole country\n"
                f"📱 Change the price of one phone number\n"
                f"⚙️ Change the default (fallback) price\n"
                f"📈 Set Cheap API margin (% on API cost)\n"
                f"📋 View the current pricelist"
            )
            await safe_edit_or_reply(query, msg, admin_pricing_kb())
            return

        if data == "adm_pricelist":
            stocks = [s for s in get_all_stock_countries() if s["stock"] > 0]
            if not stocks:
                lines = ["📦 <b>No unsold stock right now.</b>"]
            else:
                lines = [f"{s['flag']} <b>{s['country']}</b> — {fmt_price(s['price'])} 〔{s['stock']}〕" for s in stocks]
            await safe_edit_or_reply(
                query,
                f"💰 <b>PRICELIST (unsold stock)</b>\n\n" + "\n".join(lines) +
                f"\n\n<i>⚙️ Default for new adds: {fmt_price(default_price())}</i>",
                back_home_kb("adm_pricing"),
            )
            return

        if data == "pr_cty":
            stocks = [s for s in get_all_stock_countries() if s["stock"] > 0]
            if not stocks:
                await safe_edit_or_reply(query, "📦 <b>No unsold stock to re-price.</b>", admin_pricing_kb())
                return
            kb = [[btn(f"{s['flag']} {s['country']} — {fmt_price(s['price'])}", f"prc_{s['country']}", style="primary")] for s in stocks]
            kb.append([btn("« Back", "adm_pricing", style="primary")])
            await safe_edit_or_reply(
                query,
                f"🌍 <b>CHANGE COUNTRY PRICE</b>\n\n👇 <i>Tap the country:</i>",
                InlineKeyboardMarkup(kb)
            )
            return

        if data.startswith("prc_"):
            country = data[4:]
            context.user_data["flow"] = "set_price_country_val"
            context.user_data["price_target"] = country
            await safe_edit_or_reply(
                query,
                f"🌍 <b>NEW PRICE for {country}</b>\n\n"
                f"📝 Send the new price for <b>ALL unsold {country}</b> accounts.\n\n"
                f"📝 <i>Example:</i> <code>25</code>",
                new_acc_cancel_kb(),
            )
            return

        if data == "pr_phone":
            context.user_data["flow"] = "set_price_phone"
            await safe_edit_or_reply(
                query,
                f"📱 <b>CHANGE ONE PHONE'S PRICE</b>\n\n"
                f"1️⃣ Send the phone number:\n📝 <i>Example:</i> <code>+919000000000</code>",
                new_acc_cancel_kb(),
            )
            return

        if data == "pr_default":
            context.user_data["flow"] = "set_price_default_val"
            await safe_edit_or_reply(
                query,
                f"⚙️ <b>DEFAULT PRICE</b>\n\n"
                f"Current default: <b>{fmt_price(default_price())}</b>\n\n"
                f"📝 Send the new default price (used when you add stock without typing a price).",
                new_acc_cancel_kb(),
            )
            return

        if data == "pr_api_margin":
            context.user_data["flow"] = "set_api_margin_val"
            await safe_edit_or_reply(
                query,
                f"📈 <b>CHEAP API MARGIN %</b>\n\n"
                f"Current margin: <b>{get_cheap_markup_pct():.1f}%</b>\n"
                f"<i>Final price = API cost × (1 + margin%)</i>\n"
                f"Example: API ₹10 + 20% → sell ₹12\n\n"
                f"📝 Send the new margin % (e.g. <code>10</code> or <code>0</code>).",
                new_acc_cancel_kb(),
            )
            return

        if data == "adm_users":
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM users")
            total = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM users WHERE is_banned = 1")
            banned = cur.fetchone()[0]
            conn.close()
            msg = (
                f"{divider()}\n👥 <b>USERS MANAGER</b>\n{divider()}\n\n"
                f"👥 <b>Total users:</b> {total}\n"
                f"🚫 <b>Banned:</b> {banned}\n\n"
                f"👇 <i>Choose an action:</i>"
            )
            await safe_edit_or_reply(query, msg, admin_users_kb())
            return

        if data == "us_bal":
            context.user_data["flow"] = "bal_id"
            context.user_data["bal_mode"] = "add"
            await safe_edit_or_reply(
                query,
                f"💰 <b>ADD BALANCE</b>\n\n1️⃣ Send the <b>user ID</b>:\n\n📝 <i>Example:</i> <code>1000000001</code>",
                new_acc_cancel_kb(),
            )
            return

        if data == "us_deduct":
            context.user_data["flow"] = "bal_id"
            context.user_data["bal_mode"] = "deduct"
            await safe_edit_or_reply(
                query,
                f"💸 <b>DEDUCT BALANCE</b>\n\n1️⃣ Send the <b>user ID</b>:\n\n📝 <i>Example:</i> <code>1000000001</code>",
                new_acc_cancel_kb(),
            )
            return

        if data == "us_ban":
            context.user_data["flow"] = "ban_id"
            await safe_edit_or_reply(
                query,
                f"🚫 <b>BAN / UNBAN USER</b>\n\n1️⃣ Send the <b>user ID</b>:",
                new_acc_cancel_kb(),
            )
            return

        if data == "us_ban_do":
            uid = context.user_data.get("ban_uid")
            if not uid:
                await safe_edit_or_reply(query, "❌ Flow expired.", admin_users_kb())
                return
            conn = get_db()
            row = conn.execute("SELECT is_banned, first_name FROM users WHERE user_id = ?", (uid,)).fetchone()
            if not row:
                conn.close()
                await safe_edit_or_reply(query, "❌ User not found.", admin_users_kb())
                return
            new_val = 0 if row["is_banned"] else 1
            conn.execute("UPDATE users SET is_banned = ? WHERE user_id = ?", (new_val, uid))
            conn.commit()
            conn.close()
            label = "🚫 BANNED" if new_val else "♻️ UNBANNED"
            await safe_edit_or_reply(
                query,
                f"✅ <b>User <code>{uid}</code> is now {label}.</b>",
                admin_users_kb(),
            )
            await log_event("admin",
                f"{'🚫' if new_val else '♻️'} <b>User {'Banned' if new_val else 'Unbanned'}</b>\n\n"
                f"👤 <b>User:</b> <code>{uid}</code> ({html.escape(str(row['first_name']))})\n"
                f"👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "us_info":
            context.user_data["flow"] = "info_id"
            await safe_edit_or_reply(
                query,
                f"🔍 <b>USER INFO</b>\n\n1️⃣ Send the <b>user ID</b>:",
                new_acc_cancel_kb(),
            )
            return

        if data == "adm_bc":
            clear_acc_flow(context)
            context.user_data["flow"] = "bc_msg"
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM users WHERE is_banned = 0")
            total = cur.fetchone()[0]
            conn.close()
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📢 <b>BROADCAST CENTER</b> 📢\n{divider()}\n\n"
                f"👥 <b>Recipients:</b> {total} users\n\n"
                f"📤 <b>Now send your message</b> — it can be:\n"
                f"▪️ ✍️ Text (HTML supported)\n"
                f"▪️ 📷 Photo / 🎬 Video\n"
                f"▪️ 🎵 Audio / 📄 Document\n\n"
                f"👀 <i>You'll get a preview &amp; confirm button before it sends.</i>",
                InlineKeyboardMarkup([[btn("❌ Cancel", "bc_cancel", style="danger")]])
            )
            return

        if data == "bc_cancel":
            context.user_data.pop("bc_chat", None)
            context.user_data.pop("bc_mid", None)
            context.user_data.pop("flow", None)
            await safe_edit_or_reply(query, "🚫 <b>Broadcast cancelled.</b>", admin_kb())
            return

        if data == "bc_send":
            bc_chat = context.user_data.get("bc_chat")
            bc_mid = context.user_data.get("bc_mid")
            if not bc_chat or not bc_mid:
                await safe_edit_or_reply(query, "❌ No broadcast pending. Start again from 📢 Broadcast.", admin_kb())
                return

            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT user_id FROM users WHERE is_banned = 0")
            users = [r[0] for r in cur.fetchall()]
            conn.close()

            total = len(users)
            status = await query.message.reply_text(
                f"📢 <b>BROADCASTING...</b>\n\n⏳ Progress: 0/{total}"
            )

            sent = failed = 0
            for i, uid in enumerate(users, 1):
                try:
                    await context.bot.copy_message(
                        chat_id=uid, from_chat_id=bc_chat, message_id=bc_mid
                    )
                    sent += 1
                except Exception:
                    failed += 1
                if i % 25 == 0 or i == total:
                    try:
                        await status.edit_text(f"📢 <b>BROADCASTING...</b>\n\n⏳ Progress: {i}/{total}\n✅ {sent} • ❌ {failed}")
                    except Exception:
                        pass
                await asyncio.sleep(0.06)

            try:
                await status.edit_text(
                    f"{divider()}\n✅ <b>BROADCAST COMPLETE!</b>\n{divider()}\n\n"
                    f"✅ <b>Delivered:</b> {sent}\n"
                    f"❌ <b>Failed:</b> {failed}\n"
                    f"👥 <b>Total:</b> {total}"
                )
            except Exception:
                pass

            context.user_data.pop("bc_chat", None)
            context.user_data.pop("bc_mid", None)
            context.user_data.pop("flow", None)

            await log_event("admin",
                f"📢 <b>Broadcast Sent</b>\n\n"
                f"📨 <b>Delivered:</b> {sent}/{total}\n"
                f"❌ <b>Failed:</b> {failed}\n"
                f"👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "adm_set":
            msg = (
                f"{divider()}\n⚙️ <b>LIVE SETTINGS</b> ⚙️\n{divider()}\n\n"
                f"🤖 <b>Bot Name:</b> {html.escape(store_name())}\n"
                f"💬 <b>Tagline:</b> {html.escape(store_tagline())}\n"
                f"📢 <b>Channel:</b> @{channel_username()}\n"
                f"🆘 <b>Support:</b> @{support_username()}\n"
                f"💳 <b>UPI:</b> <code>{upi_id()}</code>\n"
                f"💰 <b>Default Price:</b> {fmt_price(default_price())}\n"
                f"🔧 <b>Maintenance:</b> {'🟢 ON' if maintenance_on() else '🔴 OFF'}\n"
                f"📢 <b>Force-Sub:</b> {'🟢 ON' if get_setting('force_sub', '1' if FORCE_SUB else '0') == '1' else '🔴 OFF'}\n\n"
                f"✏️ <i>Tap any setting to change it live — no restart needed!</i>"
            )
            await safe_edit_or_reply(query, msg, admin_settings_kb())
            return

        if data == "cfg_fs":
            if not CHANNEL_ID:
                await safe_answer_callback(query, "⚠️ Set CHANNEL_ID in the config first!", show_alert=True)
                return
            new_val = "0" if get_setting("force_sub", "1" if FORCE_SUB else "0") == "1" else "1"
            set_setting("force_sub", new_val)
            state = "🟢 ON — users must join the channel" if new_val == "1" else "🔴 OFF — open for everyone"
            await safe_edit_or_reply(query, f"📢 <b>FORCE-SUB: {state}</b>", admin_settings_kb())
            await log_event("admin",
                f"📢 <b>Force-Sub toggled</b> → {state}\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "cfg_maint":
            new_val = "0" if maintenance_on() else "1"
            set_setting("maintenance", new_val)
            state = "🟢 ON — buyers see maintenance notice" if new_val == "1" else "🔴 OFF — shop is open"
            await safe_edit_or_reply(
                query,
                f"🔧 <b>MAINTENANCE MODE: {state}</b>",
                admin_settings_kb(),
            )
            return

        if data == "cfg_menu_video":
            if not is_admin(user.id):
                await safe_answer_callback(query, "Admin only", show_alert=True)
                return
            context.user_data["flow"] = "set_menu_video"
            await safe_edit_or_reply(
                query,
                "🎬 <b>SET MENU VIDEO</b>\n\n"
                "GodHosting pe local file nahi chalti.\n\n"
                "Yahan <b>ek video bhejo</b> (gallery / forward).\n"
                "Bot <code>file_id</code> save karega — har main menu pe video aayegi.\n\n"
                "Optional: public <b>HTTPS video URL</b> bhi bhej sakte ho.\n\n"
                "<i>/cancel to abort</i>",
                InlineKeyboardMarkup([[btn("« Back", "adm", style="primary")]]),
            )
            return

        if data == "cfg_menu_video_clear":
            if not is_admin(user.id):
                return
            global _MENU_VIDEO_FILE_ID
            _MENU_VIDEO_FILE_ID = None
            set_setting("menu_video_file_id", "")
            set_setting("menu_video_url", "")
            await safe_answer_callback(query, "Menu video cleared")
            await safe_edit_or_reply(query, "✅ Menu video cleared.", admin_settings_kb())
            return

        if data == "cfg_name":
            context.user_data["flow"] = "cfg_name"
            await safe_edit_or_reply(
                query,
                f"🤖 <b>CHANGE BOT NAME</b>\n\nCurrent: <b>{html.escape(store_name())}</b>\n\n📝 Send the new name:",
                new_acc_cancel_kb(),
            )
            return

        if data == "cfg_tag":
            context.user_data["flow"] = "cfg_tag"
            await safe_edit_or_reply(
                query,
                f"💬 <b>CHANGE TAGLINE</b>\n\nCurrent: <i>{html.escape(store_tagline())}</i>\n\n📝 Send the new tagline:",
                new_acc_cancel_kb(),
            )
            return

        if data == "cfg_channel" or data == "cfg_force_channels":
            if not is_admin(user.id):
                await safe_answer_callback(query, "Admin only", show_alert=True)
                return
            context.user_data["awaiting_fsch"] = True
            chans = get_force_channels()
            lines = [
                f"{divider()}",
                f"📢 <b>FORCE-SUB CHANNELS</b>",
                f"{divider()}",
                "",
            ]
            if not chans:
                lines.append("<i>No channels yet.</i>")
            for i, ch in enumerate(chans, 1):
                kind = "🔒 Private" if ch.get("private") else "🌐 Public"
                title = html.escape(str(ch.get("title") or ch.get("id")))
                lines.append(
                    f"{i}. {kind} <b>{title}</b>\n"
                    f"   ID <code>{ch.get('id')}</code>"
                    + (f" · @{html.escape(ch.get('username'))}" if ch.get("username") else "")
                )
            lines += [
                "",
                f"<b>Add channel</b> — send one message:",
                f"<code>-100xxxxxxxxxx</code>",
                f"<code>https://t.me/invite_or_username</code>",
                f"<code>public</code> or <code>private</code>",
                "",
                f"<i>Example (private):</i>",
                "<code>-1001234567890</code>",
                f"<code>https://t.me/+AbCdEf</code>",
                f"<code>private</code>",
                "",
                f"Bot must be <b>admin</b> in every channel.",
            ]
            rows = []
            for ch in chans:
                label = f"🗑 Remove {str(ch.get('title') or ch.get('id'))[:20]}"
                rows.append([btn(label, f"fsch_del_{ch.get('id')}", style="danger")])
            rows.append([btn("➕ Add Channel", "fsch_add", style="success")])
            rows.append([btn("« Settings", "adm_set", style="primary")])
            await safe_edit_or_reply(query, "\n".join(lines), InlineKeyboardMarkup(rows))
            return

        if data == "fsch_add":
            if not is_admin(user.id):
                await safe_answer_callback(query, "Admin only", show_alert=True)
                return
            await safe_answer_callback(query)
            context.user_data["flow"] = "fsch_add"
            context.user_data["awaiting_fsch"] = True
            prompt = (
                "➕ <b>ADD FORCE CHANNEL</b>\n\n"
                "Send in <b>2–3 lines</b> (one message):\n"
                "<code>-100xxxxxxxxxx\n"
                "https://t.me/+invite_or_username\n"
                "private</code>\n\n"
                "<b>Public example:</b>\n"
                "<code>-1001234567890\n"
                "https://t.me/your_channel\n"
                "public</code>\n\n"
                "<b>Private example:</b>\n"
                "<code>-1001234567890\n"
                "https://t.me/+HorIhmPa6DM3ZTFl\n"
                "private</code>\n\n"
                "Third line optional — default <b>public</b>.\n"
                "⚠️ Bot must be <b>admin</b> in that channel.\n\n"
                "Or tap ❌ Cancel."
            )
            try:
                await safe_edit_or_reply(query, prompt, new_acc_cancel_kb())
            except Exception as e:
                logger.warning("fsch_add edit: %s", e)
                try:
                    await context.bot.send_message(
                        query.message.chat_id if query.message else user.id,
                        prompt,
                        parse_mode=ParseMode.HTML,
                        reply_markup=new_acc_cancel_kb(),
                    )
                except Exception as e2:
                    logger.warning("fsch_add send: %s", e2)
                    await safe_answer_callback(query, "Chat mein channel details bhejo", show_alert=True)
            return

        if data.startswith("fsch_del_"):
            if not is_admin(user.id):
                await safe_answer_callback(query, "Admin only", show_alert=True)
                return
            raw_id = data[len("fsch_del_"):].strip()
            try:
                cid = int(raw_id)
            except ValueError:
                await safe_answer_callback(query, f"Bad id: {raw_id[:20]}", show_alert=True)
                return
            before = len(get_force_channels())
            remove_force_channel(cid)
            after = len(get_force_channels())
            await safe_answer_callback(
                query,
                f"Removed ✅ ({before}→{after})" if after < before else "Already removed / list updated",
                show_alert=True,
            )
            chans = get_force_channels()
            lines = [
                f"{divider()}",
                f"📢 <b>FORCE-SUB CHANNELS</b>",
                f"{divider()}",
                "",
            ]
            if not chans:
                lines.append("<i>No channels — add at least one for force-sub.</i>")
            for i, ch in enumerate(chans, 1):
                kind = "🔒 Private" if ch.get("private") else "🌐 Public"
                title = html.escape(str(ch.get("title") or ch.get("id")))
                lines.append(
                    f"{i}. {kind} <b>{title}</b>\n"
                    f"   ID <code>{ch.get('id')}</code>"
                    + (f" · @{html.escape(ch.get('username'))}" if ch.get("username") else "")
                )
            lines += [
                "",
                "<b>Add channel</b> — ➕ button dabao ya details paste karo.",
                "Bot must be <b>admin</b> in every channel.",
            ]
            rows = []
            for ch in chans:
                label = f"🗑 Remove {str(ch.get('title') or ch.get('id'))[:20]}"
                rows.append([btn(label, f"fsch_del_{ch.get('id')}", style="danger")])
            rows.append([btn("➕ Add Channel", "fsch_add", style="success")])
            rows.append([btn("« Settings", "adm_set", style="primary")])
            try:
                await safe_edit_or_reply(query, "\n".join(lines), InlineKeyboardMarkup(rows))
            except Exception as e:
                logger.warning("fsch_del refresh: %s", e)
            return

        if data == "cfg_support":
            context.user_data["flow"] = "cfg_support"
            await safe_edit_or_reply(
                query,
                f"🆘 <b>CHANGE SUPPORT</b>\n\nCurrent: @{support_username()}\n\n"
                f"📝 Send the support username <b>without @</b>:",
                new_acc_cancel_kb(),
            )
            return

        if data == "cfg_upi":
            context.user_data["flow"] = "cfg_upi"
            await safe_edit_or_reply(
                query,
                f"💳 <b>CHANGE UPI ID</b>\n\nCurrent: <code>{upi_id()}</code>\n\n📝 Send the new UPI ID:",
                new_acc_cancel_kb(),
            )
            return

        if data == "pc_cancel":
            context.user_data.pop("pc_draft", None)
            context.user_data.pop("flow", None)
            await safe_edit_or_reply(query, "🚫 <b>Promo creation cancelled.</b>",
                InlineKeyboardMarkup([[btn("« Back to Promo", "adm_promo", style="primary")]]))
            return

        if data == "pc_amt_cust":
            context.user_data["flow"] = "pc_amt"
            await safe_edit_or_reply(
                query,
                "💰 <b>Custom amount per user</b>\n\n📝 Send a number (e.g. <code>5</code>):",
                new_acc_cancel_kb(),
            )
            return

        if data.startswith("pc_amt_"):
            draft = context.user_data.get("pc_draft") or {}
            if "code" not in draft:
                await safe_edit_or_reply(query, "❌ Flow expired. Start again from 🎟 Promo.",
                    InlineKeyboardMarkup([[btn("« Back", "adm_promo", style="primary")]]))
                return
            try:
                draft["amount"] = float(data.split("_")[2])
            except Exception:
                return
            context.user_data["pc_draft"] = draft
            await safe_edit_or_reply(
                query,
                f"🎟 <code>{draft['code']}</code> = {fmt_price(draft['amount'])} per user ✓\n\n"
                f"👥 <b>STEP 3/3 — how many users can redeem?</b>",
                InlineKeyboardMarkup([
                    [
                        btn("10", "pc_max_10", style="success"),
                        btn("25", "pc_max_25", style="success"),
                        btn("50", "pc_max_50", style="success"),
                        btn("100", "pc_max_100", style="success"),
                    ],
                    [btn("✏️ Custom", "pc_max_cust", style="primary")],
                    [btn("❌ Cancel", "pc_cancel", style="danger")],
                ]),
            )
            return

        if data == "pc_max_cust":
            context.user_data["flow"] = "pc_max"
            await safe_edit_or_reply(
                query,
                "👥 <b>Custom redemption limit</b>\n\n📝 Send a number (e.g. <code>40</code>):",
                new_acc_cancel_kb(),
            )
            return

        if data.startswith("pc_max_"):
            draft = context.user_data.get("pc_draft") or {}
            if "code" not in draft or "amount" not in draft:
                await safe_edit_or_reply(query, "❌ Flow expired. Start again from 🎟 Promo.",
                    InlineKeyboardMarkup([[btn("« Back", "adm_promo", style="primary")]]))
                return
            try:
                max_uses = int(data.split("_")[2])
            except Exception:
                return
            code = draft["code"]
            amount = draft["amount"]
            conn = get_db()
            conn.execute(
                "INSERT INTO promo_codes (code, amount, max_uses, is_active, created_by) VALUES (?, ?, ?, 1, ?)",
                (code, amount, max_uses, user.id),
            )
            conn.commit()
            conn.close()
            context.user_data.pop("pc_draft", None)
            context.user_data.pop("flow", None)
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🎟 <b>PROMO CODE CREATED!</b> 🎉\n{divider()}\n\n"
                f"🎫 <b>Code:</b> <code>{code}</code>\n"
                f"💰 <b>Value:</b> {fmt_price(amount)} per user\n"
                f"👥 <b>Max redemptions:</b> {max_uses}\n"
                f"💸 <b>Max payout:</b> {fmt_price(amount * max_uses)}\n\n"
                f"🟢 <i>LIVE now — post it in your channel!</i>",
                admin_kb(),
            )
            await log_event("admin",
                f"🎟 <b>Promo Code Created</b>\n\n"
                f"🎫 <b>Code:</b> <code>{code}</code>\n"
                f"💰 <b>Value:</b> {fmt_price(amount)} x {max_uses}\n"
                f"👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "adm_sessions":
            st = session_stats()
            msg = (
                f"{divider()}\n"
                f"🧩 <b>SESSION MANAGER</b>\n"
                f"{divider()}\n\n"
                f"📱 <b>Accounts:</b> {st['total']} (🟩 {st['unsold']} unsold / ✅ {st['sold']} sold)\n"
                f"🟢 <b>Live OTP clients:</b> {st['live_clients']}\n"
                f"🟡 <b>Queued for connect:</b> {st['monitored']}\n"
                f"⚫ <b>Dead sessions:</b> {st['dead']}\n"
                f"🔓 <b>Buyer logged-in:</b> {st['logged']}\n"
                f"🔐 <b>With 2FA:</b> {st['with2fa']}\n\n"
                f"💡 <i>Restore = restart OTP forwarding • Remove = delete the "
                f"session from our database permanently.</i>"
            )
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup([
                [btn("📜 VIEW SESSIONS", "sess_list", style="primary")],
                [btn("🧹 PURGE DEAD SESSIONS", "sess_purge", style="danger")],
                [btn("🔁 Restart Forwarder", "adm_otp_reset", style="success")],
                [btn("« Admin", "adm", style="primary"),
                 btn("🏠 Home", "menu")],
            ]))
            return

        if data == "sess_list" or data.startswith("sesspg_"):
            page = 1
            if data.startswith("sesspg_"):
                try:
                    page = int(data.split("_")[1])
                except Exception:
                    page = 1
            rows, total = sold_sessions_page(page)
            if not rows:
                await safe_edit_or_reply(query, "📭 <b>No sold sessions yet.</b>",
                    InlineKeyboardMarkup([[btn("« Back", "adm_sessions", style="primary")]]))
                return
            total_pages = max(1, (total + 7) // 8)
            lines = []
            for r in rows:
                if r["phone"] in _active_clients:
                    icon = "🟢"
                elif r["is_monitoring"] == 2:
                    icon = "⚫"
                elif r["is_monitoring"] == 1:
                    icon = "🟡"
                else:
                    icon = "⚪"
                extra = " 🔓logged" if r["is_logged_in"] else ""
                fake = " 🧪" if session_is_fake(r["session_string"]) else ""
                lines.append(f"{icon} <code>{r['phone']}</code>{fake}{extra}")
            kb = [[btn(f"{r['flag_emoji']} {r['phone']}", f"sessview_{r['id']}", style="primary")] for r in rows]
            nav = []
            if page > 1:
                nav.append(btn("«", f"sesspg_{page-1}", style="primary"))
            nav.append(InlineKeyboardButton(f"• {page}/{total_pages} •", callback_data="noop"))
            if page < total_pages:
                nav.append(btn("»", f"sesspg_{page+1}", style="primary"))
            kb.append(nav)
            kb.append([btn("« Sessions", "adm_sessions", style="primary")])
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📜 <b>SOLD SESSIONS</b> — {total} total\n{divider()}\n\n"
                + "\n".join(lines) +
                f"\n\n🟢 live • 🟡 queued • ⚫ dead • ⚪ idle • 🧪 fake session\n"
                f"👇 <i>Tap a session for actions:</i>",
                InlineKeyboardMarkup(kb),
            )
            return

        if data.startswith("sessview_"):
            try:
                aid = int(data.split("_")[1])
            except Exception:
                return
            acc = get_account_by_id(aid)
            if not acc:
                await safe_answer_callback(query, "❌ Session not found (deleted?).", show_alert=True)
                return
            if acc["phone"] in _active_clients:
                status = "🟢 LIVE — OTP client running"
            elif acc["is_monitoring"] == 2:
                status = "⚫ DEAD — revoked/invalid, needs re-add"
            elif acc["is_monitoring"] == 1:
                status = "🟡 QUEUED — sync loop will connect"
            else:
                status = "⚪ IDLE — not connected"
            kind = "🧪 Manual (quick-add — no live OTP)" if session_is_fake(acc["session_string"]) else "🔑 Real login session"
            buyer = acc["sold_to"] or "—"
            msg = (
                f"{divider()}\n🔍 <b>SESSION DETAILS</b>\n{divider()}\n\n"
                f"📱 <b>Phone:</b> <code>{acc['phone']}</code>\n"
                f"🌍 <b>Country:</b> {acc['flag_emoji']} {acc['country']}\n"
                f"⏳ <b>Age:</b> {get_age_label(acc['age_months'])}\n"
                f"💰 <b>Price:</b> {fmt_price(acc['price'])}\n"
                f"{divider()}\n"
                f"📊 <b>Status:</b> {status}\n"
                f"⚡ <b>Type:</b> {kind}\n"
                f"🔑 <b>OTP used:</b> {acc['otp_count']}/2\n"
                f"🔐 <b>2FA:</b> {'✅ ' + acc['two_fa_password'] if acc['two_fa_password'] else '❌ None'}\n"
                f"👤 <b>Buyer:</b> <code>{buyer}</code>\n"
                f"🔓 <b>Logged in:</b> {'Yes' if acc['is_logged_in'] else 'No'}"
            )
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup([
                [btn("♻️ RESTORE SESSION", f"sessres_{aid}", style="success")],
                [
                    btn("🛑 STOP", f"sessstop_{aid}", style="danger"),
                    btn("🔄 Reset OTP", f"sessotp_{aid}", style="primary"),
                ],
                [
                    btn("📨 Re-send details", f"sessmail_{aid}", style="primary"),
                    btn("🗑 REMOVE", f"sessdel_{aid}", style="danger"),
                ],
                [btn("« Back to List", "sess_list", style="primary")],
            ]))
            return

        if data.startswith("sessres_"):
            try:
                aid = int(data.split("_")[1])
            except Exception:
                return
            acc = get_account_by_id(aid)
            if not acc:
                await safe_answer_callback(query, "❌ Not found.", show_alert=True)
                return
            await stop_otp_session(acc["phone"])
            conn = get_db()
            conn.execute("UPDATE tg_accounts SET is_monitoring = 0, is_logged_in = 0, otp_count = 0 WHERE id = ?", (aid,))
            conn.commit()
            conn.close()
            fresh = get_account_by_id(aid)
            if session_is_fake(fresh["session_string"]):
                await safe_edit_or_reply(
                    query,
                    f"⚠️ <code>{fresh['phone']}</code> has a <b>fake (quick-add) session</b> — "
                    f"OTP forwarding is impossible.\n\n🛠 <i>Re-add it via 📦 Stock → 🔑 Add via LOGIN "
                    f"to get a real session.</i>",
                    InlineKeyboardMarkup([[btn("« Back", f"sessview_{aid}", style="primary")]]),
                )
                return
            if fresh["is_sold"] and fresh["otp_forward_to"]:
                ok = await start_otp_session(fresh)
                result = "🟢 <b>RESTORED — OTP forwarding is LIVE again!</b>" if ok else "⚠️ <b>Start failed</b> — check logs / admin DM."
            else:
                result = "⚪ <b>Flags reset.</b> (Unsold stock — will forward once sold.)"
            await safe_edit_or_reply(
                query,
                f"{divider()}\n♻️ <b>SESSION RESTORE</b>\n{divider()}\n\n"
                f"📱 <code>{fresh['phone']}</code>\n{result}\n\n"
                f"🔄 <i>OTP limit reset to 0/2 and login flag cleared.</i>",
                InlineKeyboardMarkup([[btn("« Back to Session", f"sessview_{aid}", style="primary")]]),
            )
            await log_event("admin",
                f"♻️ <b>Session Restored</b>\n\n📱 <code>{fresh['phone']}</code>\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data.startswith("sessstop_"):
            try:
                aid = int(data.split("_")[1])
            except Exception:
                return
            acc = get_account_by_id(aid)
            if not acc:
                await safe_answer_callback(query, "❌ Not found.", show_alert=True)
                return
            await stop_otp_session(acc["phone"])
            await safe_edit_or_reply(query, f"🛑 <b>Session stopped</b> for <code>{acc['phone']}</code>.",
                InlineKeyboardMarkup([[btn("« Back", f"sessview_{aid}", style="primary")]]))
            await log_event("admin",
                f"🛑 <b>Session Stopped</b>\n\n📱 <code>{acc['phone']}</code>\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data.startswith("sessotp_"):
            try:
                aid = int(data.split("_")[1])
            except Exception:
                return
            conn = get_db()
            conn.execute("UPDATE tg_accounts SET otp_count = 0 WHERE id = ?", (aid,))
            conn.commit()
            conn.close()
            acc = get_account_by_id(aid)
            await safe_edit_or_reply(
                query,
                f"🔄 <b>OTP limit reset!</b>\n\n📱 <code>{acc['phone']}</code> can now receive "
                f"<b>2 fresh OTP codes</b>.\n\n📨 <i>Tell the buyer to try logging in again.</i>",
                InlineKeyboardMarkup([[btn("« Back", f"sessview_{aid}", style="primary")]]),
            )
            await log_event("admin",
                f"🔄 <b>OTP Limit Reset</b>\n\n📱 <code>{acc['phone']}</code>\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data.startswith("sessmail_"):
            try:
                aid = int(data.split("_")[1])
            except Exception:
                return
            acc = get_account_by_id(aid)
            if not acc or not acc["sold_to"]:
                await safe_answer_callback(query, "❌ No buyer on this session.", show_alert=True)
                return
            twofa = f"\n🔐 <b>2FA Password:</b> <code>{acc['two_fa_password']}</code>" if acc["two_fa_password"] else ""
            try:
                await send_telegram_message(
                    acc["sold_to"],
                    f"{divider()}\n📦 <b>YOUR PURCHASE — RE-DELIVERED</b>\n{divider()}\n\n"
                    f"📱 <b>Phone:</b> <code>{acc['phone']}</code>{twofa}\n\n"
                    f"🔔 <i>OTP auto-forward is active — log in and the code arrives here.</i>",
                )
                delivered = "✅ Sent to the buyer!"
            except Exception:
                delivered = "❌ Couldn't DM the buyer (blocked the bot?)."
            await safe_edit_or_reply(query, f"📨 {delivered}",
                InlineKeyboardMarkup([[btn("« Back", f"sessview_{aid}", style="primary")]]))
            await log_event("admin",
                f"📨 <b>Details Re-sent</b>\n\n📱 <code>{acc['phone']}</code> → <code>{acc['sold_to']}</code>\n"
                f"👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data.startswith("sessdel_") and not data.startswith("sessdelok_"):
            try:
                aid = int(data.split("_")[1])
            except Exception:
                return
            acc = get_account_by_id(aid)
            if not acc:
                await safe_answer_callback(query, "❌ Not found.", show_alert=True)
                return
            await safe_edit_or_reply(
                query,
                f"⚠️ <b>REMOVE SESSION FROM OUR SIDE?</b>\n\n"
                f"📱 <code>{acc['phone']}</code>\n\n"
                f"❗ <i>The session string is deleted from our database "
                f"PERMANENTLY. Order history stays. This cannot be undone!</i>",
                InlineKeyboardMarkup([
                    [btn("🗑 YES, DELETE SESSION", f"sessdelok_{aid}", style="danger")],
                    [btn("« Cancel", f"sessview_{aid}", style="primary")],
                ]),
            )
            return

        if data.startswith("sessdelok_"):
            try:
                aid = int(data.split("_")[1])
            except Exception:
                return
            acc = get_account_by_id(aid)
            if not acc:
                await safe_answer_callback(query, "❌ Already deleted.", show_alert=True)
                return
            await stop_otp_session(acc["phone"])
            conn = get_db()
            conn.execute("DELETE FROM tg_accounts WHERE id = ?", (aid,))
            deleted = conn.execute("SELECT changes()").fetchone()[0]
            conn.commit()
            conn.close()
            await safe_edit_or_reply(
                query,
                f"🗑 <b>Session removed from our side.</b>\n\n📱 <code>{acc['phone']}</code> — deleted ({deleted} row).",
                InlineKeyboardMarkup([[btn("« Back to List", "sess_list", style="primary")]]),
            )
            await log_event("admin",
                f"🗑 <b>Session Removed</b>\n\n📱 <code>{acc['phone']}</code>\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "sess_purge":
            st = session_stats()
            await safe_edit_or_reply(
                query,
                f"⚠️ <b>PURGE ALL DEAD SESSIONS?</b>\n\n"
                f"⚫ <b>{st['dead']} dead session(s)</b> will be permanently deleted "
                f"(revoked / invalid / fake).\n\n❗ <i>Cannot be undone!</i>",
                InlineKeyboardMarkup([
                    [btn("🧹 YES, PURGE", "sess_purgeok", style="danger")],
                    [btn("« Cancel", "adm_sessions", style="primary")],
                ]),
            )
            return

        if data == "sess_purgeok":
            conn = get_db()
            cur = conn.cursor()
            cur.execute("DELETE FROM tg_accounts WHERE is_monitoring = 2")
            purged = cur.rowcount
            conn.commit()
            conn.close()
            await safe_edit_or_reply(query, f"🧹 <b>Purged {purged} dead session(s).</b>",
                InlineKeyboardMarkup([[btn("« Back", "adm_sessions", style="primary")]]))
            await log_event("admin",
                f"🧹 <b>Dead Sessions Purged</b> ({purged})\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if (
            data == "adm_orders"
            or data.startswith("adm_orders_pg_")
            or data.startswith("adm_orders_f_")
        ):

            filt = "all"
            page = 1
            if data.startswith("adm_orders_f_"):
                rest = data[len("adm_orders_f_"):]
                parts = rest.split("_")
                filt = (parts[0] or "all").lower()
                if len(parts) >= 2:
                    try:
                        page = int(parts[1])
                    except Exception:
                        page = 1
            elif data.startswith("adm_orders_pg_"):
                try:
                    page = int(data.split("_")[-1])
                except Exception:
                    page = 1
            if filt not in ("all", "pending"):
                filt = "all"
            page = max(1, page)
            page_size = 8

            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                SELECT o.order_id, o.amount, o.created_at, o.delivered_data,
                       u.first_name, u.username, u.user_id
                FROM orders o LEFT JOIN users u ON u.user_id = o.user_id
                ORDER BY o.created_at DESC
                LIMIT 500
            """)
            all_rows = cur.fetchall()
            conn.close()

            rows_filt = []
            pending_count = 0
            for r in all_rows:
                meta = _parse_server_order_row(r["delivered_data"] or "", r["order_id"])
                is_pending = _order_otp_pending(meta)
                if is_pending:
                    pending_count += 1
                if filt == "pending" and not is_pending:
                    continue
                rows_filt.append((r, meta, is_pending))

            total = len(rows_filt)
            total_all = len(all_rows)

            if total_all <= 0:
                await safe_edit_or_reply(
                    query,
                    f"{divider()}\n🧾 <b>ORDERS</b>\n{divider()}\n\n"
                    f"<i>No orders yet.</i>",
                    InlineKeyboardMarkup([
                        [btn("🔄 Refresh", "adm_orders", style="success")],
                        [btn("« Admin", "adm", style="primary"), btn("🏠 Home", "menu")],
                    ]),
                )
                return

            total_pages = max(1, (total + page_size - 1) // page_size) if total else 1
            page = min(page, total_pages)
            offset = (page - 1) * page_size
            page_rows = rows_filt[offset:offset + page_size]

            filt_label = "⏳ Pending OTP" if filt == "pending" else "📋 All orders"
            msg = (
                f"{divider()}\n"
                f"🧾 <b>ORDERS</b> — Page {page}/{total_pages}\n"
                f"{divider()}\n\n"
                f"📦 <b>Showing:</b> {total}"
                + (f" · total in DB: {total_all}" if filt != "all" else "")
                + f"\n⏳ <b>Pending OTP:</b> {pending_count}\n"
                f"🔎 <b>Filter:</b> {filt_label}\n"
                f"<i>Tap any order for full details</i> 👇"
            )
            kb = []
            for r, meta, is_pending in page_rows:
                flag, cname = _order_display_country(meta)
                uname = (r["first_name"] or "?").strip() or "?"

                status = "⏳" if is_pending else "•"
                label = f"{flag} {cname} | {fmt_price(r['amount'])} | {status} {uname[:10]}"
                kb.append([btn(label[:64], f"adm_ord_{r['order_id']}", style="primary")])

            if not page_rows and filt == "pending":
                kb.append([btn("No pending OTP orders", "noop", style="primary")])

            nav = []
            if page > 1:
                nav.append(btn("« Prev", f"adm_orders_f_{filt}_{page - 1}", style="primary"))
            nav.append(btn(f"• {page}/{total_pages} •", "noop", style="primary"))
            if page < total_pages:
                nav.append(btn("Next »", f"adm_orders_f_{filt}_{page + 1}", style="primary"))
            if nav:
                kb.append(nav)

            if filt == "pending":
                kb.append([
                    btn("📋 All Orders", "adm_orders_f_all_1", style="primary"),
                    btn("⏳ Pending OTP ✓", "adm_orders_f_pending_1", style="success"),
                ])
            else:
                kb.append([
                    btn("📋 All Orders ✓", "adm_orders_f_all_1", style="success"),
                    btn("⏳ Pending OTP", "adm_orders_f_pending_1", style="primary"),
                ])
            kb.append([
                btn("🔄 Refresh", f"adm_orders_f_{filt}_{page}", style="success"),
            ])
            kb.append([
                btn("« Admin", "adm", style="primary"),
                btn("🏠 Home", "menu"),
            ])
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb))
            return

        if data.startswith("adm_ord_"):
            order_id = data[len("adm_ord_"):]
            conn = get_db()
            row = conn.execute(
                """
                SELECT o.order_id, o.user_id, o.amount, o.delivered_data, o.product_id, o.created_at,
                       u.first_name, u.username, u.balance, u.total_spent, u.total_orders
                FROM orders o LEFT JOIN users u ON u.user_id = o.user_id
                WHERE o.order_id = ?
                """,
                (order_id,),
            ).fetchone()
            conn.close()
            if not row:
                await safe_edit_or_reply(
                    query,
                    "❌ <b>Order not found.</b>",
                    InlineKeyboardMarkup([
                        [btn("« Orders", "adm_orders", style="primary")],
                        [btn("« Admin", "adm", style="primary")],
                    ]),
                )
                return

            meta = _parse_server_order_row(row["delivered_data"] or "", row["order_id"])
            flag, cname = _order_display_country(meta)
            phone = str(meta.get("phone") or meta.get("number") or "").strip()
            if not phone:
                raw = (row["delivered_data"] or "")
                phone = raw.replace("Phone: ", "").split(" |")[0].strip() if raw else ""
            twofa = str(meta.get("twofa") or meta.get("2fa") or meta.get("password") or "").strip()
            otype = str(meta.get("type") or meta.get("source") or meta.get("provider") or "stock").strip()
            item_id = str(meta.get("item_id") or row["product_id"] or "").strip()
            uname = html.escape((row["first_name"] or "User").strip() or "User")
            uname_at = f"@{html.escape(row['username'])}" if row["username"] else "—"
            uid = row["user_id"] or "—"

            phone_iso = country_from_phone(phone) if phone else ""
            if phone_iso:
                try:
                    iso2 = to_iso2(phone_iso) or phone_iso
                except Exception:
                    iso2 = phone_iso
                flag = iso_flag(iso2) if iso2 else flag
                cname = SERVER_COUNTRY_NAMES.get(iso2, cname)

            cat = str(meta.get("category") or otype or "TG").title()
            ad = meta.get("account_details") if isinstance(meta.get("account_details"), dict) else {}
            spam_v = ad.get("spam")
            if str(spam_v).lower() in ("no", "0", "false"):
                type_disp = f"{cat} (Non-spam)"
            elif str(spam_v).lower() in ("yes", "1", "true", "has"):
                type_disp = f"{cat} (Spam)"
            else:
                type_disp = cat

            quote = _format_order_account_quote(meta, phone)

            api_oid = str(meta.get("order_no") or meta.get("provider_order_id") or row["order_id"] or "").strip()
            display_oid = api_oid or str(row["order_id"])
            status = str(meta.get("status") or "completed")
            st_txt = "Completed" if status.lower() in ("completed", "complete", "done", "") else status
            otp_st = "Pending"
            if meta.get("otp") or meta.get("last_code"):
                otp_st = f"Received ({meta.get('otp') or meta.get('last_code')})"
            elif meta.get("otp_status"):
                otp_st = str(meta.get("otp_status"))

            msg = (
                "✦━━━━━━━━━━━━━━━━━━━━✦\n"
                "📑 <b>ORDER DETAILS</b>\n"
                "✦━━━━━━━━━━━━━━━━━━━━✦\n\n"
                f"📑 <b>Order ID:</b>\n<code>{html.escape(str(display_oid))}</code>\n"
                f"📅 <b>Date:</b> {html.escape(str(row['created_at'])[:19])}\n"
                f"💰 <b>Amount:</b> {fmt_price(row['amount'])}\n\n"
                f"👤 <b>Buyer:</b> {uname}\n"
                f"📛 <b>Username:</b> {uname_at}\n"
                f"🪪 <b>User ID:</b>\n<code>{uid}</code>\n"
                f"💰 <b>Wallet:</b> {fmt_price(row['balance'] or 0)}\n"
                f"📈 <b>Spent / Orders:</b> {fmt_price(row['total_spent'] or 0)} · {row['total_orders'] or 0}\n\n"
                f"{flag} <b>Country:</b> {html.escape(cname)}\n"
                f"📋 <b>Type:</b> {html.escape(type_disp)}\n"
                f"📲 <b>Phone:</b>\n<code>{html.escape(phone or '—')}</code>\n\n"
                f"📄 <b>Account details:</b>\n"
                f"<blockquote><code>{html.escape(quote)}</code></blockquote>\n\n"
                f"<b>Order status</b> — {html.escape(st_txt)}\n"
                f"<b>OTP status</b> — {html.escape(str(otp_st))}"
            )

            await safe_edit_or_reply(
                query,
                msg,
                InlineKeyboardMarkup([
                    [btn("« Back to Orders", "adm_orders", style="primary")],
                    [btn("« Admin", "adm", style="primary"), btn("🏠 Home", "menu")],
                ]),
            )
            return

        if data == "us_list":
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT user_id, first_name, username, balance, is_banned, total_spent FROM users ORDER BY joined_at DESC LIMIT 15")
            users = cur.fetchall()
            cur.execute("SELECT COUNT(*) FROM users")
            total = cur.fetchone()[0]
            conn.close()
            if not users:
                listing = "<i>No users yet.</i>"
            else:
                listing = ""
                for u in users:
                    icon = "🚫" if u["is_banned"] else "🟢"
                    listing += (
                        f"{icon} <b>{html.escape(u['first_name'] or '?')}</b>"
                        f" (@{u['username'] or '—'})\n"
                        f"   🆔 <code>{u['user_id']}</code> • 💰 {fmt_price(u['balance'])} • 🛍 {fmt_price(u['total_spent'] or 0)}\n"
                    )
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📋 <b>USER LIST</b> — {total} total (latest 15)\n{divider()}\n\n{listing}\n"
                f"🔍 <i>Use 🔍 USER INFO for full details on any ID.</i>",
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh", "us_list", style="success")],
                    [btn("« Users", "adm_users", style="primary"),
                     btn("🏠 Home", "menu")],
                ]),
            )
            return

        if data == "stk_bulk":
            clear_acc_flow(context)
            context.user_data["flow"] = "bq_phones"
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📚 <b>BULK QUICK ADD</b>\n{divider()}\n\n"
                f"1️⃣ Send the phone numbers — <b>one per line</b> (max 50):\n\n"
                f"📝 <code>+919000000000\n+919812345678\n+919855567890</code>\n\n"
                f"⚡ Then pick 🌍 country → ⏳ age → 💰 price ONCE — for all of them!",
                new_acc_cancel_kb(),
            )
            return

        if data.startswith("bq_age_"):
            b = context.user_data.get("bq") or {}
            if not b.get("phones") or not b.get("country"):
                await safe_edit_or_reply(query, "❌ Flow expired. Start again from 📦 Stock Manager.",
                    InlineKeyboardMarkup([[btn("« Back", "adm_stock", style="primary")]]))
                return
            if data == "bq_age_cust":
                context.user_data["flow"] = "bq_age_custom"
                await safe_edit_or_reply(query,
                    "⏳ <b>Custom age</b>\n\n📝 Send the age in <b>months</b> (e.g. <code>5</code>):",
                    new_acc_cancel_kb())
                return
            try:
                b["age_months"] = int(data.split("_")[2])
            except Exception:
                return
            context.user_data["bq"] = b
            base = default_price()
            await safe_edit_or_reply(
                query,
                f"🌍 {b['flag']} <b>{b['country']}</b> • 📱 {len(b['phones'])} phone(s)\n"
                f"⏳ {get_age_label(b['age_months'])}\n\n"
                f"4️⃣ 💰 <b>Pick the price per account:</b>",
                InlineKeyboardMarkup([
                    [btn(f"💰 {fmt_price(base)} — default", "bq_price_d", style="success")],
                    [
                        btn(f"💰 {fmt_price(base + 10)}", "bq_price_d10", style="success"),
                        btn(f"💰 {fmt_price(base + 25)}", "bq_price_d25", style="success"),
                    ],
                    [btn("✏️ Custom Price", "bq_price_cust", style="primary")],
                    [btn("❌ Cancel", "acc_cancel", style="danger")],
                ]),
            )
            return

        if data.startswith("bq_price_"):
            b = context.user_data.get("bq") or {}
            if "age_months" not in (b or {}):
                await safe_edit_or_reply(query, "❌ Flow expired. Start again from 📦 Stock Manager.",
                    InlineKeyboardMarkup([[btn("« Back", "adm_stock", style="primary")]]))
                return
            if data == "bq_price_cust":
                context.user_data["flow"] = "bq_price_custom"
                await safe_edit_or_reply(query,
                    "💰 <b>Custom price per account</b>\n\n📝 Send a number (e.g. <code>30</code>):",
                    new_acc_cancel_kb())
                return
            base = default_price()
            b["price"] = base if data == "bq_price_d" else (base + 10 if data == "bq_price_d10" else base + 25)
            context.user_data["bq"] = b
            context.user_data.pop("flow", None)
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🧾 <b>CONFIRM BULK ADD</b>\n{divider()}\n\n"
                f"🌍 {b['flag']} <b>{b['country']}</b>\n"
                f"⏳ {get_age_label(b['age_months'])}\n"
                f"💰 {fmt_price(b['price'])} each\n"
                f"📱 <b>{len(b['phones'])} phone(s)</b>\n\n"
                f"👇 <i>Save & go live?</i>",
                InlineKeyboardMarkup([
                    [btn(f"💾 SAVE {min(len(b['phones']), 50)} ACCOUNTS", "bq_save", style="success")],
                    [btn("❌ Cancel", "acc_cancel", style="danger")],
                ]),
            )
            return

        if data == "bq_save":
            b = context.user_data.get("bq") or {}
            if not b.get("phones") or not b.get("country") or "price" not in b or "age_months" not in b:
                await safe_edit_or_reply(query, "❌ Flow expired. Start again from 📦 Stock Manager.", admin_stock_kb())
                return
            if "bio" not in b:
                context.user_data["flow"] = "bq_bio"
                await safe_edit_or_reply(
                    query,
                    f"{divider()}\n📝 <b>ADD BIO FOR BULK ACCOUNTS</b>\n{divider()}\n\n"
                    f"📱 <b>{len(b['phones'])} phone(s)</b>\n"
                    f"🌍 {b['flag']} <b>{b['country']}</b>\n\n"
                    f"Send one bio to apply to all accounts (max <b>70 characters</b>).\n"
                    f"⏭️ Send <code>-</code> to keep the bio empty.",
                    new_acc_cancel_kb(),
                )
                return
            added = 0
            conn = get_db()
            cur = conn.cursor()
            for p in b["phones"][:50]:
                cur.execute(
                    "INSERT OR IGNORE INTO tg_accounts (phone, session_string, price, usd_price, country, flag_emoji, age_months, bio) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (p, f"SESSION_{p}_{secrets.token_hex(8)}", b["price"], round(b["price"] / 100.0, 2),
                     b["country"], b["flag"], b["age_months"], b.get("bio", "")),
                )
                added += cur.rowcount
            conn.commit()
            conn.close()
            skipped = min(len(b["phones"]), 50) - added
            context.user_data.pop("bq", None)
            context.user_data.pop("flow", None)
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📚 <b>BULK ADD COMPLETE!</b>\n{divider()}\n\n"
                f"🌍 {b['flag']} <b>{b['country']}</b> • {get_age_label(b['age_months'])} • {fmt_price(b['price'])}\n\n"
                f"🟢 <b>Added:</b> {added}\n"
                f"⚪ <b>Skipped (already in stock):</b> {skipped}\n\n"
                f"🟢 <i>ALL LIVE in the shop now!</i>",
                admin_stock_kb(),
            )
            await log_event("account_added",
                f"📚 <b>Bulk Quick Add</b>\n\n"
                f"🌍 <b>Country:</b> {b['flag']} {b['country']}\n"
                f"⏳ <b>Age:</b> {get_age_label(b['age_months'])}\n"
                f"💰 <b>Price:</b> {fmt_price(b['price'])}\n"
                f"📱 <b>Added:</b> {added} (skipped {skipped})\n"
                f"👤 <b>By:</b> {html.escape(user.first_name)}")
            try:
                if added:
                    asyncio.create_task(announce_restock(context, b["country"]))
            except Exception:
                pass
            return

        if data == "adm_promo":
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT code, amount, max_uses, used_count, is_active FROM promo_codes ORDER BY created_at DESC LIMIT 12")
            codes = cur.fetchall()
            conn.close()
            kb = [[btn("➕ NEW PROMO CODE", "pc_new", style="success")]]
            if codes:
                for c in codes:
                    label = (f"{'🟢' if c['is_active'] else '⛔'} {c['code']} — {fmt_price(c['amount'])} "
                             f"〔{c['used_count']}/{c['max_uses']}〕")
                    kb.append([btn(label, f"prt_{c['code']}", style="primary" if c["is_active"] else "danger")])
                kb.append([btn("ℹ️ <i>tap a code to enable/disable</i>", "noop")] if False else None)
                kb = [r for r in kb if r]
            kb.append([btn("« Admin", "adm", style="primary"),
                       btn("🏠 Home", "menu")])
            listed = "\n".join(
                f"{'🟢' if c['is_active'] else '⛔'} <code>{c['code']}</code> — {fmt_price(c['amount'])} • used {c['used_count']}/{c['max_uses']}"
                for c in codes) or "<i>No promo codes yet — create your first one!</i>"
            msg = (
                f"{divider()}\n"
                f"🎟 <b>PROMO CODE MANAGER</b>\n"
                f"{divider()}\n\n"
                f"{listed}\n\n"
                f"💡 <i>Codes give FREE balance. One redemption per user.\n"
                f"Post them in your channel for instant hype! Code auto-disables when fully used.</i>"
            )
            await safe_edit_or_reply(query, msg, InlineKeyboardMarkup(kb))
            return

        if data == "pc_new":
            context.user_data["pc_draft"] = {}
            context.user_data["flow"] = "pc_name"
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🎟 <b>NEW PROMO CODE — STEP 1/3</b>\n{divider()}\n\n"
                f"✍️ <b>Send the code text</b>\n\n"
                f"📝 <i>Example:</i> <code>HOLIDAY50</code> (letters/numbers only)",
                new_acc_cancel_kb(),
            )
            return

        if data.startswith("prt_"):
            code = data[4:]
            p = promo_get(code)
            if not p:
                await safe_answer_callback(query, "❌ Code not found.", show_alert=True)
                return
            new_val = 0 if p["is_active"] else 1
            conn = get_db()
            conn.execute("UPDATE promo_codes SET is_active = ? WHERE code = ?", (new_val, code))
            conn.commit()
            conn.close()
            state = "🟢 ENABLED" if new_val else "⛔ DISABLED"
            await safe_answer_callback(query, f"{code} → {state}", show_alert=True)
            await safe_edit_or_reply(query, f"🎟 <code>{code}</code> is now <b>{state}</b>",
                InlineKeyboardMarkup([[btn("« Back to Promo", "adm_promo", style="primary")]]))
            await log_event("admin",
                f"🎟 <b>Promo {state}</b>\n\n🎫 <b>Code:</b> <code>{code}</code>\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "adm_export":
            await safe_edit_or_reply(
                query,
                f"{divider()}\n📤 <b>DATA EXPORT & BACKUP</b>\n{divider()}\n\n"
                f"📊 <i>CSV reports & full database backup — delivered right here.</i>",
                InlineKeyboardMarkup([
                    [
                        btn("👥 Export Users", "admex_users", style="primary"),
                        btn("🧾 Export Orders", "admex_orders", style="primary"),
                    ],
                    [btn("📦 Export Stock", "admex_stock", style="primary")],
                    [btn("💾 BACKUP DATABASE", "admex_db", style="success")],
                    [btn("« Admin", "adm", style="primary"),
                     btn("🏠 Home", "menu")],
                ])
            )
            return

        if data == "admex_users":
            buf = StringIO()
            w = csv.writer(buf)
            w.writerow(["user_id", "username", "first_name", "balance", "total_spent", "total_orders", "is_banned", "joined_at"])
            conn = get_db()
            for r in conn.execute("SELECT user_id, username, first_name, balance, total_spent, total_orders, is_banned, joined_at FROM users ORDER BY user_id"):
                w.writerow([r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]])
            conn.close()
            await query.message.reply_document(document=InputFile(BytesIO(buf.getvalue().encode("utf-8")), filename="users.csv"))
            await safe_answer_callback(query, "📤 users.csv sent!")
            return

        if data == "admex_orders":
            buf = StringIO()
            w = csv.writer(buf)
            w.writerow(["order_id", "user_id", "amount", "created_at", "details"])
            conn = get_db()
            for r in conn.execute("SELECT order_id, user_id, amount, created_at, delivered_data FROM orders ORDER BY created_at DESC"):
                w.writerow([r[0], r[1], r[2], r[3], r[4]])
            conn.close()
            await query.message.reply_document(document=InputFile(BytesIO(buf.getvalue().encode("utf-8")), filename="orders.csv"))
            await safe_answer_callback(query, "📤 orders.csv sent!")
            return

        if data == "admex_stock":
            buf = StringIO()
            w = csv.writer(buf)
            w.writerow(["id", "phone", "country", "price", "age_months", "is_sold", "sold_to"])
            conn = get_db()
            for r in conn.execute("SELECT id, phone, country, price, age_months, is_sold, sold_to FROM tg_accounts ORDER BY id"):
                w.writerow([r[0], r[1], r[2], r[3], r[4], r[5], r[6]])
            conn.close()
            await query.message.reply_document(document=InputFile(BytesIO(buf.getvalue().encode("utf-8")), filename="stock.csv"))
            await safe_answer_callback(query, "📤 stock.csv sent!")
            return

        if data == "admex_db":
            with open(DB_PATH, "rb") as f:
                await query.message.reply_document(document=InputFile(f.read(), filename="cheapapi_bot_backup.db"))
            await safe_answer_callback(query, "💾 Backup sent!")
            await log_event("admin",
                f"💾 <b>Database Backup Downloaded</b>\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "adm_payments":
            conn = get_db()
            rows = conn.execute(
                "SELECT d.user_id, d.amount, d.utr, d.created_at, u.first_name, u.username "
                "FROM deposits d LEFT JOIN users u ON u.user_id = d.user_id "
                "WHERE d.status = 'pending' ORDER BY d.created_at ASC LIMIT 30"
            ).fetchall()
            conn.close()
            if not rows:
                await safe_edit_or_reply(query, f"{divider()}\n💳 <b>PENDING PAYMENTS</b>\n{divider()}\n\n✅ No pending payments.", admin_kb())
                return
            kb = []
            for r in rows:
                name = str(r["first_name"] or "User")[:18]
                kb.append([btn(f"💰 ₹{money(r['amount'])} • {name}", f"depreview_{r['user_id']}", style="primary")])
            kb.append([btn("« Admin", "adm", style="primary")])
            await safe_edit_or_reply(query, f"{divider()}\n💳 <b>PENDING PAYMENTS</b>\n{divider()}\n\n👇 Select a request to review:", InlineKeyboardMarkup(kb))
            return

        if data.startswith("depreview_"):
            try:
                customer_id = int(data.split("_", 1)[1])
            except Exception:
                await safe_answer_callback(query, "❌ Invalid request.", show_alert=True)
                return
            conn = get_db()
            row = conn.execute(
                "SELECT d.*, u.first_name, u.username FROM deposits d LEFT JOIN users u ON u.user_id=d.user_id "
                "WHERE d.user_id=? AND d.status='pending' ORDER BY d.created_at DESC LIMIT 1",
                (customer_id,),
            ).fetchone()
            conn.close()
            if not row:
                await safe_edit_or_reply(query, "⚠️ <b>Payment not found or already processed.</b>", InlineKeyboardMarkup([[btn("« Pending", "adm_payments", style="primary")]]))
                return
            caption = (
                f"🔔 <b>PAYMENT REQUEST</b>\n\n"
                f"👤 <b>Name:</b> {html.escape(str(row['first_name'] or 'Customer'))}\n"
                f"🆔 <b>Chat ID:</b> <code>{customer_id}</code>\n"
                f"🔗 <b>Username:</b> @{html.escape(str(row['username'] or 'Not set'))}\n"
                f"💰 <b>Amount:</b> {fmt_price(row['amount'])}\n"
                f"🧾 <b>UTR:</b> <code>{html.escape(str(row['utr'] or ''))}</code>\n"
                f"🕒 <b>Created:</b> <code>{html.escape(str(row['created_at']))}</code>"
            )
            if row["screenshot"]:
                await context.bot.send_photo(chat_id=user.id, photo=str(row["screenshot"]), caption=caption, parse_mode=ParseMode.HTML, reply_markup=payment_admin_kb(customer_id))
                try: await query.message.delete()
                except Exception: pass
            else:
                await safe_edit_or_reply(query, caption + "\n\n⚠️ Screenshot missing.", payment_admin_kb(customer_id))
            return

        if data == "adm_pending":
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM deposits WHERE status = 'pending' AND created_at >= datetime('now','-1 day')")
            pend_dep = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM deposits WHERE status = 'completed' AND created_at >= datetime('now','-1 day')")
            ok_dep = cur.fetchone()[0]
            cur.execute("SELECT COALESCE(SUM(amount),0) FROM deposits WHERE status='completed' AND created_at >= datetime('now','-1 day')")
            dep_amt = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM orders WHERE created_at >= datetime('now','-1 day')")
            ord24 = cur.fetchone()[0]
            cur.execute("SELECT COALESCE(SUM(amount),0) FROM orders WHERE created_at >= datetime('now','-1 day')")
            rev24 = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM users WHERE joined_at >= datetime('now','-1 day')")
            new_users = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM promo_redemptions WHERE claimed_at >= datetime('now','-1 day')")
            promos = cur.fetchone()[0]
            conn.close()
            msg = (
                f"{divider()}\n⏳ <b>LAST 24 HOURS</b>\n{divider()}\n\n"
                f"🧾 <b>Sales:</b> {ord24} orders → {fmt_price(rev24)}\n"
                f"💳 <b>Deposits:</b> {ok_dep} verified → {fmt_price(dep_amt)}\n"
                f"⏳ <b>Pending deposits:</b> {pend_dep}\n"
                f"👥 <b>New users:</b> {new_users}\n"
                f"🎟 <b>Promo claims:</b> {promos}\n\n"
                f"💡 <i>Old pending deposits (24h+) are dead tries — safe to ignore.</i>"
            )
            await safe_edit_or_reply(query, msg, back_home_kb("adm"))
            return

        if data == "adm_leaderboard":
            conn = get_db()
            rows = conn.execute(
                "SELECT user_id, username, first_name, balance "
                "FROM users WHERE is_banned = 0 "
                "ORDER BY balance DESC, user_id ASC LIMIT 15"
            ).fetchall()
            conn.close()
            sep = "━━━━━━━━━━━━━━━━━━━━"
            if not rows:
                msg = (
                    f"🏆 <b>LEADERBOARD</b>\n\n"
                    f"{sep}\n"
                    f"<i>No users found.</i>\n"
                    f"{sep}"
                )
            else:
                lines = []
                medals = ["🥇", "🥈", "🥉"] + [f"{n}️⃣" for n in range(4, 16)]
                for i, r in enumerate(rows):
                    name = (r["first_name"] or "User").strip() or "User"
                    uname = (r["username"] or "").strip()
                    name_disp = html.escape(name[:24])
                    if uname:
                        name_disp += f" (@{html.escape(uname[:32])})"
                    bal = float(r["balance"] or 0)
                    medal = medals[i] if i < len(medals) else f"{i+1}."
                    lines.append(
                        f"{medal}  <b>{name_disp}</b>\n"
                        f"    💰 {fmt_price(bal)}  ·  <code>{r['user_id']}</code>"
                    )
                msg = (
                    f"🏆 <b>LEADERBOARD</b>\n"
                    f"<i>Top 15 by wallet balance</i>\n\n"
                    f"{sep}\n"
                    + ("\n\n".join(lines))
                    + f"\n{sep}"
                )
            await safe_edit_or_reply(
                query,
                msg,
                InlineKeyboardMarkup([
                    [btn("🔄 Refresh", "adm_leaderboard", style="primary")],
                    [btn("« Admin", "adm", style="primary"), btn("🏠 Home", "menu")],
                ]),
            )
            return

        if data == "agv_new":
            context.user_data["gv_draft"] = {}
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🎉 <b>NEW GIVEAWAY — STEP 1/2</b>\n{divider()}\n\n"
                f"💰 <b>How much per user?</b>\n\n👇 <i>Tap the prize amount:</i>",
                InlineKeyboardMarkup([
                    [
                        btn("₹5", "agv_amt_5", style="success"),
                        btn("₹10", "agv_amt_10", style="success"),
                        btn("₹25", "agv_amt_25", style="success"),
                        btn("₹50", "agv_amt_50", style="success"),
                    ],
                    [btn("✏️ Custom Amount", "agv_amt_cust", style="primary")],
                    [btn("❌ Cancel", "agv_cancel", style="danger")],
                ])
            )
            return

        if data == "agv_amt_cust":
            context.user_data["flow"] = "gv_amt"
            await safe_edit_or_reply(
                query,
                "💰 <b>Custom prize per user</b>\n\n📝 Send the amount (e.g. <code>15</code>):",
                new_acc_cancel_kb(),
            )
            return

        if data.startswith("agv_amt_") and data != "agv_amt_cust":
            draft = context.user_data.get("gv_draft") or {}
            try:
                draft["amount"] = float(data.split("_")[2])
            except Exception:
                return
            context.user_data["gv_draft"] = draft
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🎉 <b>NEW GIVEAWAY — STEP 2/2</b>\n{divider()}\n\n"
                f"💰 Prize: <b>{fmt_price(draft['amount'])}</b> per user\n\n"
                f"👥 <b>How many winners (max claims)?</b>\n\n👇 <i>Tap the limit:</i>",
                InlineKeyboardMarkup([
                    [
                        btn("10", "agv_max_10", style="success"),
                        btn("25", "agv_max_25", style="success"),
                        btn("50", "agv_max_50", style="success"),
                        btn("100", "agv_max_100", style="success"),
                    ],
                    [btn("✏️ Custom", "agv_max_cust", style="primary")],
                    [btn("❌ Cancel", "agv_cancel", style="danger")],
                ])
            )
            return

        if data == "agv_max_cust":
            context.user_data["flow"] = "gv_max"
            await safe_edit_or_reply(
                query,
                "👥 <b>Custom winners limit</b>\n\n📝 Send the number of users (e.g. <code>40</code>):",
                new_acc_cancel_kb(),
            )
            return

        if data.startswith("agv_max_") and data != "agv_max_cust":
            draft = context.user_data.get("gv_draft") or {}
            if "amount" not in draft:
                await safe_edit_or_reply(query, "❌ Flow expired. Start again from 🎉 Giveaway.", admin_giveaway_kb())
                return
            try:
                draft["max"] = int(data.split("_")[2])
            except Exception:
                return
            context.user_data["gv_draft"] = draft
            total_cost = draft["amount"] * draft["max"]
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🚀 <b>READY TO LAUNCH!</b>\n{divider()}\n\n"
                f"💰 <b>Prize per user:</b> {fmt_price(draft['amount'])}\n"
                f"👥 <b>Max winners:</b> {draft['max']} users\n"
                f"💸 <b>Max total payout:</b> {fmt_price(total_cost)}\n\n"
                f"⚡ <i>Users claim it in the 💼 Earn hub — first come first served.\n"
                f"Announce it in your channel for max hype!</i>",
                InlineKeyboardMarkup([
                    [btn("🚀 LAUNCH GIVEAWAY 🎉", "agv_launch", style="success")],
                    [btn("❌ Cancel", "agv_cancel", style="danger")],
                ])
            )
            return

        if data == "agv_launch":
            draft = context.user_data.get("gv_draft") or {}
            if "amount" not in draft or "max" not in draft:
                await safe_edit_or_reply(query, "❌ Flow expired. Start again from 🎉 Giveaway.", admin_giveaway_kb())
                return
            set_setting("gv_amount", draft["amount"])
            set_setting("gv_max", draft["max"])
            set_setting("gv_id", str(int(time.time())))
            set_setting("gv_active", "1")
            context.user_data.pop("gv_draft", None)
            await safe_edit_or_reply(
                query,
                f"{divider()}\n🎉 <b>GIVEAWAY IS LIVE!</b> 🎉\n{divider()}\n\n"
                f"💰 <b>Prize:</b> {fmt_price(draft['amount'])} per user\n"
                f"👥 <b>Winners:</b> {draft['max']} users\n\n"
                f"🟢 <i>Users can NOW claim it in 💼 Earn → Giveaway!\n"
                f"Broadcast in your channel to boost engagement 🔥</i>",
                admin_giveaway_kb(),
            )
            await log_event("admin",
                f"🎉 <b>Giveaway Launched</b>\n\n"
                f"💰 <b>Prize:</b> {fmt_price(draft['amount'])}\n"
                f"👥 <b>Max winners:</b> {draft['max']}\n"
                f"👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "agv_toggle":
            if not gv_amount():
                await safe_answer_callback(query, "❌ Create a giveaway first!", show_alert=True)
                return
            new_val = "0" if gv_active() else "1"
            set_setting("gv_active", new_val)
            state = "🟢 RUNNING" if new_val == "1" else "🔴 OFF"
            await safe_edit_or_reply(query, f"🎉 <b>Giveaway is now {state}</b>", admin_giveaway_kb())
            await log_event("admin", f"🎉 <b>Giveaway {state}</b>\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "agv_reset":
            await safe_edit_or_reply(
                query,
                f"⚠️ <b>RESET CLAIMS?</b>\n\n"
                f"🧾 Current claims: {gv_claimed_count()}\n\n"
                f"❗ <i>This lets all users claim the CURRENT giveaway again (double rewards).\n"
                f"Tip: for a fresh giveaway just create a new one — claims reset automatically.</i>",
                InlineKeyboardMarkup([
                    [btn("♻️ YES, RESET CLAIMS", "agv_reset_do", style="danger")],
                    [btn("« Cancel", "adm_giveaway", style="primary")],
                ])
            )
            return

        if data == "agv_reset_do":
            conn = get_db()
            cur = conn.cursor()
            cur.execute("DELETE FROM giveaway_claims")
            deleted = cur.rowcount
            conn.commit()
            conn.close()
            await safe_edit_or_reply(query, f"♻️ <b>Reset done</b> — {deleted} claim(s) cleared.", admin_giveaway_kb())
            await log_event("admin",
                f"♻️ <b>Giveaway Claims Reset</b> ({deleted} cleared)\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if data == "agv_cancel":
            context.user_data.pop("gv_draft", None)
            context.user_data.pop("flow", None)
            await safe_edit_or_reply(query, "🚫 <b>Giveaway creation cancelled.</b>", admin_giveaway_kb())
            return

        if data.startswith("supr_"):
            try:
                uid = int(data.split("_")[1])
            except Exception:
                return
            context.user_data["support_uid"] = uid
            context.user_data["flow"] = "support_reply"
            await safe_edit_or_reply(
                query,
                f"{divider()}\n↩️ <b>REPLY TO USER</b>\n{divider()}\n\n"
                f"👤 <b>User ID:</b> <code>{uid}</code>\n\n"
                f"✍️ <b>Now send your reply</b> — text, photo, anything.\n"
                f"📨 <i>It's delivered to the user's chat instantly.</i>",
                InlineKeyboardMarkup([[btn("❌ Cancel", "supr_cancel", style="danger")]])
            )
            return

        if data == "supr_cancel":
            context.user_data.pop("support_uid", None)
            context.user_data.pop("flow", None)
            await safe_edit_or_reply(query, "🚫 <b>Reply cancelled.</b>", admin_kb())
            return

        return

    await safe_answer_callback(query)

async def show_age_buttons(query, acc: dict):
    country = acc.get("country", "?")
    flag = acc.get("flag") or country_flag(country)
    kb = [
        [btn("🌱 Fresh (0-1m)", "nac_age_0", style="success"),
         btn("⏳ 1 Month", "nac_age_1", style="success")],
        [btn("⏳ 2 Months", "nac_age_2", style="success"),
         btn("⏳ 3 Months", "nac_age_3", style="success")],
        [btn("🏆 6 Months", "nac_age_6", style="success"),
         btn("👑 1 Year", "nac_age_12", style="success")],
        [btn("✏️ Custom Age", "nac_age_custom", style="primary")],
        [btn("❌ Cancel", "acc_cancel", style="danger")],
    ]
    await safe_edit_or_reply(
        query,
        f"{divider()}\n⏳ <b>ACCOUNT AGE</b>\n{divider()}\n\n"
        f"🌍 {flag} <b>{country}</b>\n\n"
        f"👇 <i>How old is this account?</i>",
        InlineKeyboardMarkup(kb),
    )

async def show_price_buttons(query, acc: dict):
    country = acc.get("country", "?")
    base = country_default_price(country)
    acc["base_price"] = base
    context_note = f"(country default for {country})"
    kb = [
        [btn(f"💰 {fmt_price(base)} — default", "nac_price_d", style="primary")],
        [btn(f"💰 {fmt_price(base + 10)}", "nac_price_d10", style="primary"),
         btn(f"💰 {fmt_price(base + 25)}", "nac_price_d25", style="primary")],
        [btn("✏️ Custom Price", "nac_price_cust", style="primary")],
        [btn("❌ Cancel", "acc_cancel", style="danger")],
    ]
    await safe_edit_or_reply(
        query,
        f"{divider()}\n💰 <b>SET PRICE</b>\n{divider()}\n\n"
        f"🌍 <b>{country}</b> • ⏳ {get_age_label(int(acc.get('age_months') or 0))}\n"
        f"⚙️ Shop default: {fmt_price(default_price())} {context_note}\n\n"
        f"👇 <i>Tap a price or enter custom:</i>",
        InlineKeyboardMarkup(kb),
    )

async def show_new_acc_confirm(query, acc: dict):
    phone = acc.get("phone", "?")
    flag = acc.get("flag") or country_flag(acc.get("country", ""))
    method = "🔑 Real Login (session saved)" if acc.get("session_string") else "📝 Quick Add (manual)"
    twofa_line = f"🔐 <b>2FA:</b> <code>{acc['two_fa']}</code>\n" if acc.get("two_fa") else "🔐 <b>2FA:</b> ❌ None\n"
    msg = (
        f"{divider()}\n🧾 <b>CONFIRM NEW STOCK</b>\n{divider()}\n\n"
        f"📱 <b>Phone:</b> <code>{phone}</code>\n"
        f"{flag} <b>Country:</b> {acc.get('country')}\n"
        f"⏳ <b>Age:</b> {get_age_label(int(acc.get('age_months') or 0))}\n"
        f"💰 <b>Price:</b> <b>{fmt_price(acc.get('price') or default_price())}</b>\n"
        f"{twofa_line}"
        f"⚡ <b>Method:</b> {method}\n\n"
        f"👇 <i>Save & go live?</i>"
    )
    await safe_edit_or_reply(
        query,
        msg,
        InlineKeyboardMarkup([
            [btn("💾 SAVE & GO LIVE 🟢", "nac_save", style="success")],
            [btn("❌ Cancel", "acc_cancel", style="danger")],
        ]),
    )

async def show_toggle_view(query):
    stocks = get_all_stock_countries()
    if not stocks:
        await safe_edit_or_reply(query, "📦 <b>No countries yet.</b> Add accounts first!", admin_stock_kb())
        return
    kb = []
    for s in stocks[:20]:
        if s["off"]:
            kb.append([btn(f"🔴 {s['flag']} {s['country']} — OUT ❌", f"tgl_{s['country']}", style="danger")])
        else:
            kb.append([btn(f"🟢 {s['flag']} {s['country']} 〔{s['stock']}〕", f"tgl_{s['country']}", style="success")])
    kb.append([btn("« Back", "adm_stock", style="primary")])
    await safe_edit_or_reply(
        query,
        f"{divider()}\n🟢🔴 <b>IN / OUT OF STOCK</b>\n{divider()}\n\n"
        f"🟢 = visible to buyers\n🔴 = hidden (out of stock)\n\n"
        f"👇 <i>Tap a country to toggle:</i>",
        InlineKeyboardMarkup(kb),
    )

async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat = update.effective_chat
    msg = update.message or update.effective_message
    if not msg:
        return

    chat_type = str(getattr(chat, "type", "") or "").lower() if chat else ""
    if chat_type == "channel":
        return

    if getattr(msg, "sender_chat", None) is not None and chat_type in ("group", "supergroup"):
        return
    if getattr(msg, "is_automatic_forward", False):
        return
    if not user or not getattr(user, "id", None):
        return

    if getattr(user, "is_bot", False):
        return

    text = (msg.text or msg.caption or "" or "").strip()
    flow = context.user_data.get("flow")

    db_user = get_or_create_user(user.id, user.username, user.first_name)
    if db_user["is_banned"] and not is_admin(user.id):

        if chat_type == "private":
            await msg.reply_text("🚫 <b>You are banned.</b>", parse_mode=ParseMode.HTML)
        return

    if (
        is_admin(user.id)
        and flow != "fsch_add"
        and context.user_data.get("awaiting_fsch")
        and text
        and (text.lstrip().startswith("-100") or text.lstrip().startswith("@"))
    ):
        context.user_data["flow"] = "fsch_add"
        flow = "fsch_add"

    if chat_type in ("group", "supergroup"):
        admin_group_flows = {
            "fsch_add", "cfg_channel", "support_reply", "bc_message", "broadcast",
        }
        is_wallet_cmd = bool(
            text
            and re.match(r"^(credit|debit|udhar)\s+", text, re.IGNORECASE)
            and update.message
            and update.message.reply_to_message
        )
        if not is_admin(user.id):
            return
        if flow not in admin_group_flows and not is_wallet_cmd and not context.user_data.get("awaiting_fsch"):
            return

    if flow == "server_country_search":
        query_text = text.strip().lower()
        context.user_data.pop("flow", None)
        if not query_text:
            await update.message.reply_text("❌ <b>Enter a country name or ISO code.</b>", parse_mode=ParseMode.HTML)
            return
        search_filters = context.user_data.get("srv_clist_filters") or _default_server_filters()
        summary = await server_list_countries(search_filters)
        if not summary.get("ok"):
            await update.message.reply_text(
                f"❌ <b>{html.escape(str(summary.get('error') or 'Could not load countries.'))}</b>",
                parse_mode=ParseMode.HTML,
            )
            return
        countries = [c for c in (summary.get("countries") or [])
                     if c.get("seen") and (query_text in str(c.get("name", "")).lower()
                                            or query_text == str(c.get("code", "")).lower())]
        countries.sort(key=lambda c: (float(c.get("min_price") or 0), str(c.get("name", ""))))
        if not countries:
            await update.message.reply_text(
                "❌ <b>No matching country found.</b>\n\nTry a country name like <code>India</code> or ISO code <code>IN</code>.",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([[btn("🖥️ Server Accounts", "server_accounts", style="primary")]]),
            )
            return
        await update.message.reply_text(
            f"🌍 <b>SEARCH RESULTS</b>\n\nFound <b>{len(countries)}</b> matching country/countries.",
            parse_mode=ParseMode.HTML,
            reply_markup=server_countries_kb(
                countries,
                1,
                context.user_data.get("srv_clist_sort") or "low",
                search_filters,
            ),
        )
        return

    if maintenance_on() and not is_admin(user.id):
        await update.message.reply_text(
            f"🔧 <b>MAINTENANCE MODE</b>\n\n{html.escape(store_name())} will be back very soon! ⏰",
            parse_mode=ParseMode.HTML,
        )
        return

    if (
        update.effective_chat
        and update.effective_chat.type in ("group", "supergroup")
        and is_admin(user.id)
        and update.message.reply_to_message
        and text
    ):
        debt_match = re.fullmatch(
            r"udhar\s+([₹]?\s*[\d,]+(?:\.\d+)?)",
            text,
            re.IGNORECASE,
        )
        if debt_match:
            amount = parse_price_input(debt_match.group(1))
            target = update.message.reply_to_message.from_user
            target_id = getattr(target, "id", None)
            if not target_id:
                await update.message.reply_text(
                    "❌ <b>Could not identify the replied user.</b>",
                    parse_mode=ParseMode.HTML,
                )
                return
            if amount is None or amount <= 0:
                await update.message.reply_text(
                    "❌ <b>Invalid amount.</b>\n\nUse <code>udhar 100</code>.",
                    parse_mode=ParseMode.HTML,
                )
                return

            conn = get_db()
            try:
                conn.execute(
                    "INSERT OR IGNORE INTO users (user_id, username, first_name, balance) VALUES (?, ?, ?, 0.0)",
                    (target_id, getattr(target, "username", "") or "", getattr(target, "first_name", "") or "User"),
                )
                conn.execute(
                    "INSERT INTO user_debts (user_id, amount, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
                    "ON CONFLICT(user_id) DO UPDATE SET amount = amount + excluded.amount, updated_at = CURRENT_TIMESTAMP",
                    (target_id, amount),
                )
                row = conn.execute("SELECT amount FROM user_debts WHERE user_id = ?", (target_id,)).fetchone()
                total_debt = round(float(row[0]) if row else amount, 2)
                conn.commit()
            except Exception as e:
                conn.rollback()
                logger.error(f"Group udhar failed for {target_id}: {e}")
                await update.message.reply_text("❌ <b>Udhar update failed.</b> Please try again.", parse_mode=ParseMode.HTML)
                return
            finally:
                conn.close()

            await update.message.reply_text(
                f"✅ <b>UDHAR ADDED</b>\n\n"
                f"👤 <b>User:</b> <code>{target_id}</code>\n"
                f"🧾 <b>Added:</b> {fmt_price(amount)}\n"
                f"💳 <b>Total Udhar:</b> <b>{fmt_price(total_debt)}</b>\n\n"
                f"ℹ️ This amount will be deducted automatically from the user's next approved deposit.",
                parse_mode=ParseMode.HTML,
            )

            try:
                await context.bot.send_message(
                    chat_id=target_id,
                    text=(
                        f"{divider()}\n🧾 <b>UDHAR ADDED</b>\n{divider()}\n\n"
                        f"💰 <b>Udhar:</b> {fmt_price(amount)}\n"
                        f"📌 <b>Total Udhar:</b> {fmt_price(total_debt)}\n\n"
                        f"ℹ️ Your udhar will be deducted automatically from your next approved deposit."
                    ),
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                pass

            await log_event(
                "admin",
                f"🧾 <b>Udhar Added</b>\n\n"
                f"👤 <b>User:</b> <code>{target_id}</code>\n"
                f"💰 <b>Added:</b> {fmt_price(amount)}\n"
                f"🧾 <b>Total Udhar:</b> {fmt_price(total_debt)}\n"
                f"👮 <b>Admin:</b> <code>{user.id}</code>",
            )
            return

        wallet_match = re.fullmatch(
            r"(credit|debit)\s+([₹]?\s*[\d,]+(?:\.\d+)?)",
            text,
            re.IGNORECASE,
        )
        if wallet_match:
            action = wallet_match.group(1).lower()
            amount = parse_price_input(wallet_match.group(2))
            target = update.message.reply_to_message.from_user
            target_id = getattr(target, "id", None)

            if not target_id:
                await update.message.reply_text(
                    "❌ <b>Could not identify the replied user.</b>",
                    parse_mode=ParseMode.HTML,
                )
                return

            if amount is None or amount <= 0:
                await update.message.reply_text(
                    "❌ <b>Invalid amount.</b>\n\n"
                    "Use <code>credit 100</code> or <code>debit 100</code>.",
                    parse_mode=ParseMode.HTML,
                )
                return

            conn = get_db()
            try:
                conn.execute(
                    "INSERT OR IGNORE INTO users "
                    "(user_id, username, first_name, balance) VALUES (?, ?, ?, 0.0)",
                    (
                        target_id,
                        getattr(target, "username", "") or "",
                        getattr(target, "first_name", "") or "User",
                    ),
                )

                if action == "credit":
                    cur = conn.execute(
                        "UPDATE users SET balance = balance + ? WHERE user_id = ?",
                        (amount, target_id),
                    )
                else:

                    cur = conn.execute(
                        "UPDATE users SET balance = balance - ? "
                        "WHERE user_id = ? AND balance >= ?",
                        (amount, target_id, amount),
                    )

                if cur.rowcount != 1:
                    conn.rollback()
                    await update.message.reply_text(
                        f"❌ <b>Insufficient balance.</b>\n\n"
                        f"👤 <b>User:</b> <code>{target_id}</code>\n"
                        f"💸 <b>Debit:</b> {fmt_price(amount)}",
                        parse_mode=ParseMode.HTML,
                    )
                    return

                row = conn.execute(
                    "SELECT balance FROM users WHERE user_id = ?", (target_id,)
                ).fetchone()
                new_balance = float(row["balance"]) if row else 0.0
                conn.commit()
            except Exception as e:
                conn.rollback()
                logger.error(f"Group wallet {action} failed for {target_id}: {e}")
                await update.message.reply_text(
                    "❌ <b>Wallet update failed.</b> Please try again.",
                    parse_mode=ParseMode.HTML,
                )
                return
            finally:
                conn.close()

            sign = "+" if action == "credit" else "-"
            label = "CREDITED" if action == "credit" else "DEBITED"

            await update.message.reply_text(
                f"✅ <b>{label}</b>\n\n"
                f"👤 <b>User:</b> <code>{target_id}</code>\n"
                f"💰 <b>Amount:</b> {sign}{fmt_price(amount)}\n"
                f"💳 <b>New Balance:</b> <b>{fmt_price(new_balance)}</b>",
                parse_mode=ParseMode.HTML,
            )

            await log_event(
                "admin",
                f"💳 <b>Group Wallet {label}</b>\n\n"
                f"👤 <b>User:</b> <code>{target_id}</code>\n"
                f"💰 <b>Amount:</b> {sign}{fmt_price(amount)}\n"
                f"💳 <b>New Balance:</b> {fmt_price(new_balance)}\n"
                f"👮 <b>Admin:</b> <code>{user.id}</code>",
            )

            try:
                await context.bot.send_message(
                    chat_id=target_id,
                    text=(
                        f"{divider()}\n"
                        f"💳 <b>WALLET UPDATED</b>\n"
                        f"{divider()}\n\n"
                        f"{'➕' if action == 'credit' else '➖'} "
                        f"<b>{label.title()}:</b> {fmt_price(amount)}\n"
                        f"💰 <b>New Balance:</b> <b>{fmt_price(new_balance)}</b>"
                    ),
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                pass

            return

    if flow == "deposit_amt":
        try:
            amount = float(text.replace("₹", "").replace(",", "").strip())
            if amount <= 0:
                raise ValueError
        except Exception:
            await update.message.reply_text(
                f"❌ <b>Invalid amount!</b>\n\n📝 Send a number like <code>350</code>",
                parse_mode=ParseMode.HTML,
            )
            return
        if amount < MIN_DEPOSIT:
            await update.message.reply_text(
                f"📉 <b>Minimum deposit is {fmt_price(MIN_DEPOSIT)}.</b>\n\nTry again:",
                parse_mode=ParseMode.HTML,
            )
            return

        conn = get_db()
        active = conn.execute(
            "SELECT tx_id, amount, status FROM deposits WHERE user_id=? AND status IN ('waiting_screenshot','waiting_utr','pending') LIMIT 1",
            (user.id,),
        ).fetchone()
        conn.close()
        if active:
            await update.message.reply_text(
                f"⏳ <b>You already have a payment request.</b>\n\n💰 Amount: {fmt_price(active['amount'])}\n📌 Status: <code>{active['status']}</code>",
                parse_mode=ParseMode.HTML,
            )
            context.user_data.pop("flow", None)
            return

        context.user_data.pop("flow", None)
        context.user_data["dep_amount"] = float(amount)
        context.user_data["deposit_amount"] = float(amount)
        context.user_data.pop("dep_tx_id", None)
        context.user_data.pop("dep_code", None)
        context.user_data.pop("dep_qr_slot", None)
        await update.message.reply_text(
            f"<b>UPI Payment</b>\n\n"
            f"Amount › {fmt_price(amount)}\n\n"
            f"Select a payment option:",
            parse_mode=ParseMode.HTML,
            reply_markup=deposit_qr_pick_kb(amount),
        )
        return

    if flow == "deposit_utr":
        tx_id = context.user_data.get("dep_tx_id")
        amount = context.user_data.get("dep_amount") or context.user_data.get("deposit_amount")
        pay_note = context.user_data.get("dep_code") or ""
        qr_slot = int(context.user_data.get("dep_qr_slot") or 1)
        utr = text.strip().replace(" ", "")
        if not tx_id:
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                "❌ <b>Payment request expired.</b> Start Add Funds again.",
                parse_mode=ParseMode.HTML,
            )
            return
        if not re.fullmatch(r"[A-Za-z0-9\-]{8,64}", utr):
            await update.message.reply_text(
                "❌ <b>Invalid UTR.</b> Send the full UTR / Transaction ID (letters & digits only).",
                parse_mode=ParseMode.HTML,
            )
            return

        conn = get_db()
        used = conn.execute(
            "SELECT tx_id, user_id FROM deposits WHERE utr = ? AND status IN ('approved','completed') LIMIT 1",
            (utr,),
        ).fetchone()
        if used:
            conn.close()
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                "❌ <b>This UTR was already used.</b>\n\n"
                f"TX <code>{html.escape(str(used['tx_id']))}</code>\n"
                "Each UTR can approve <b>only one</b> deposit.",
                parse_mode=ParseMode.HTML,
                reply_markup=deposit_kb(),
            )
            return

        row = conn.execute(
            "SELECT * FROM deposits WHERE tx_id=? AND user_id=? AND status IN ('waiting_utr','waiting_screenshot','pending','verifying')",
            (tx_id, user.id),
        ).fetchone()
        if not row:
            conn.close()
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                "⚠️ <b>This payment request is no longer active.</b>",
                parse_mode=ParseMode.HTML,
            )
            return
        if amount is None:
            amount = float(row["amount"] or 0)

        conn.execute(
            "UPDATE deposits SET status='verifying', utr=? WHERE tx_id=? AND user_id=?",
            (utr, tx_id, user.id),
        )
        conn.commit()
        conn.close()

        if globals().get("MANUAL_DEPOSIT_APPROVAL", True):
            try:
                c3 = get_db()
                c3.execute(
                    "UPDATE deposits SET status='pending', utr=? WHERE tx_id=? AND user_id=?",
                    (utr, tx_id, user.id),
                )
                c3.commit()
                c3.close()
            except Exception as e:
                logger.exception("manual deposit pending: %s", e)
            context.user_data.pop("flow", None)
            context.user_data.pop("dep_tx_id", None)
            await update.message.reply_text(
                f"{divider()}\n"
                f"✅ <b>UTR RECEIVED</b>\n"
                f"{divider()}\n\n"
                f"🧾 <b>UTR:</b> <code>{html.escape(utr)}</code>\n"
                f"💰 <b>Amount:</b> {fmt_price(float(amount or 0))}\n"
                f"🆔 <b>TX:</b> <code>{html.escape(str(tx_id))}</code>\n\n"
                f"<i>⏳ Waiting for admin approval…\n"
                f"You will be notified when balance is credited.</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [btn("🏠 Home", "menu", style="primary")],
                    [btn("📜 Recharge History", "dep_hist", style="primary")],
                ]),
            )

            uname = f"@{user.username}" if user.username else "—"
            admin_msg = (
                f"{divider()}\n"
                f"💳 <b>MANUAL DEPOSIT PENDING</b>\n"
                f"{divider()}\n\n"
                f"👤 <b>User:</b> {html.escape(user.first_name or '')} ({uname})\n"
                f"🆔 <code>{user.id}</code>\n"
                f"💰 <b>Amount:</b> {fmt_price(float(amount or 0))}\n"
                f"🧾 <b>UTR:</b> <code>{html.escape(utr)}</code>\n"
                f"📌 <b>TX:</b> <code>{html.escape(str(tx_id))}</code>\n\n"
                f"<i>Approve or reject below:</i>"
            )
            admin_kb = InlineKeyboardMarkup([
                [
                    btn("✅ Approve", f"depapprove_{user.id}", style="success"),
                    btn("❌ Reject", f"depreject_{user.id}", style="danger"),
                ],
                [btn("💳 All Pending", "adm_payments", style="primary")],
            ])
            for aid in list_all_admin_ids():
                try:
                    await context.bot.send_message(
                        aid, admin_msg, parse_mode=ParseMode.HTML, reply_markup=admin_kb
                    )
                except Exception as e:
                    logger.debug("notify admin %s: %s", aid, e)
            try:
                await log_event(
                    "deposit",
                    f"💳 Pending manual deposit\nUser <code>{user.id}</code> · {fmt_price(float(amount or 0))} · UTR <code>{html.escape(utr)}</code>",
                )
            except Exception:
                pass
            return

        wait_msg = await update.message.reply_text(
            "🔄 <b>Verifying UTR…</b>\n\n<code>{}</code>".format(html.escape(utr)),
            parse_mode=ParseMode.HTML,
        )

        found = False
        matched_utr = ""
        received_amt = 0.0
        sender = ""
        try:
            email_addr = GMAIL_EMAIL if qr_slot == 1 else (GMAIL2_EMAIL or GMAIL_EMAIL)
            password = GMAIL_PASSWORD if qr_slot == 1 else (GMAIL2_PASSWORD or GMAIL_PASSWORD)
            found, matched_utr, sender, _strong, received_amt = check_gmail_payment(
                float(amount), str(pay_note or ""), utr, email_addr, password
            )
            sender = sender or ""
        except Exception as e:
            logger.error("deposit_utr gmail: %s", e)

        utr_ok = bool(found) or (
            matched_utr
            and str(matched_utr).replace(" ", "").upper()
            == str(utr).replace(" ", "").upper()
        )

        if not utr_ok:
            try:
                c3 = get_db()
                c3.execute(
                    "UPDATE deposits SET status='waiting_utr' WHERE tx_id=? AND user_id=? AND status='verifying'",
                    (tx_id, user.id),
                )
                c3.commit()
                c3.close()
            except Exception:
                pass
            try:
                await wait_msg.edit_text(
                    "❌ <b>UTR not matched yet.</b>\n\n"
                    f"<code>{html.escape(utr)}</code>\n"
                    f"Selected amount: {fmt_price(float(amount))}\n\n"
                    "Wait 30–60 sec after paying, then send the <b>same UTR</b> again.",
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                await update.message.reply_text(
                    "❌ UTR not matched yet. Try again in 30–60 sec.",
                    parse_mode=ParseMode.HTML,
                )
            return

        try:
            paid = float(received_amt or 0)
        except (TypeError, ValueError):
            paid = 0.0
        if paid <= 0:
            try:
                c3 = get_db()
                c3.execute(
                    "UPDATE deposits SET status='waiting_utr' WHERE tx_id=? AND user_id=? AND status='verifying'",
                    (tx_id, user.id),
                )
                c3.commit()
                c3.close()
            except Exception:
                pass
            try:
                await wait_msg.edit_text(
                    "❌ <b>Payment amount not found in bank SMS/email.</b>\n\n"
                    f"UTR <code>{html.escape(utr)}</code> matched, but we could not "
                    f"read how much was paid.\n\n"
                    "Wait 30–60 sec and resubmit the same UTR, or contact support.",
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                pass
            return

        fee = float(PLATFORM_FEE)

        credit_amt = max(0.0, round(paid - fee, 2))
        selected = float(amount or 0)

        if selected > 0 and credit_amt > selected + 1.0:
            credit_amt = max(0.0, round(selected - fee, 2))
        result = credit_approved_deposit(
            tx_id, user.id, credit_amt,
            utr=utr,
            gateway=f"UPI{qr_slot}-UTR",
        )
        context.user_data.pop("flow", None)
        context.user_data.pop("dep_tx_id", None)
        context.user_data.pop("dep_amount", None)
        context.user_data.pop("dep_code", None)
        context.user_data.pop("dep_checking", None)

        if result.get("already") or (not result.get("ok") and "already" in str(result.get("error") or "").lower()):
            try:
                await wait_msg.edit_text(
                    f"✅ <b>Already credited</b> for this UTR / deposit.\n"
                    f"Balance was <b>not</b> added again.",
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                pass
            return

        if not result.get("ok"):
            try:
                c3 = get_db()
                c3.execute(
                    "UPDATE deposits SET status='waiting_utr' WHERE tx_id=? AND status='verifying'",
                    (tx_id,),
                )
                c3.commit()
                c3.close()
            except Exception:
                pass
            try:
                await wait_msg.edit_text(
                    f"❌ <b>Verification failed.</b>\n{html.escape(str(result.get('error') or 'try again'))}",
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                pass
            return

        try:
            new_bal = float(result.get("new_balance") or result.get("balance") or 0)
        except Exception:
            new_bal = float(get_or_create_user(user.id).get("balance") or 0)
        msg = (
            f"✅ <b>Payment Successful!</b>\n\n"
            f"<blockquote>"
            f"UTR: <code>{html.escape(utr)}</code>\n"
            f"Paid: {fmt_price(float(amount))}\n"
            f"Platform fee: {fmt_price(fee)}\n"
            f"Credited: <b>{fmt_price(credit_amt)}</b>\n"
            f"New balance: <b>{fmt_price(new_bal)}</b>"
            f"</blockquote>"
        )
        try:
            await wait_msg.edit_text(msg, parse_mode=ParseMode.HTML, reply_markup=main_menu_kb(user.id))
        except Exception:
            await update.message.reply_text(msg, parse_mode=ParseMode.HTML, reply_markup=main_menu_kb(user.id))
        try:
            _recv = float(amount)
            _cred = float(credit_amt)
            _utr_s = str(utr)
            _from = str(sender or "UPI")
            _upi = html.escape(_deposit_upi_for_slot(qr_slot) or "—")
            _qr_label = f"QR{qr_slot} / UPI{qr_slot}"
            await log_event(
                "deposit",
                f"✅ <b>AUTO Deposit Verified (UTR match)</b>\n\n"
                f"👤 <b>User:</b> <code>{user.id}</code>\n"
                f"💰 <b>Received:</b> {fmt_price(_recv)}\n"
                f"💰 <b>Wallet credit:</b> {fmt_price(_cred)}\n"
                f"📑 <b>UTR:</b> <code>{html.escape(_utr_s)}</code>\n"
                f"📱 <b>Paid on:</b> {_qr_label} — <code>{_upi}</code>\n"
                f"📩 <b>From:</b> {html.escape(_from)}",
            )
            uname = html.escape(user.first_name or "User")
            await notify_admins(
                f"✅ <b>Auto Deposit</b>\n"
                f"👤 {uname} ({user.id})\n"
                f"💰 Received {fmt_price(_recv)} → credited {fmt_price(_cred)}\n"
                f"📱 {_qr_label}: <code>{_upi}</code>\n"
                f"UTR {html.escape(_utr_s)}"
            )
        except Exception as e:
            logger.error("deposit notify: %s", e)
        return

    if flow == "deposit_photo":
        tx_id = context.user_data.get("dep_tx_id")
        utr = context.user_data.get("dep_utr") or ""
        amount = context.user_data.get("dep_amount") or context.user_data.get("deposit_amount")
        if not tx_id:
            context.user_data.pop("flow", None)
            await update.message.reply_text("❌ <b>Payment request expired.</b> Start Add Funds again.", parse_mode=ParseMode.HTML)
            return
        if not update.message.photo:
            await update.message.reply_text("❌ <b>Send the payment screenshot as a photo.</b>", parse_mode=ParseMode.HTML)
            return

        photo_id = update.message.photo[-1].file_id
        conn = get_db()
        row = conn.execute(
            "SELECT * FROM deposits WHERE tx_id=? AND user_id=? AND status='waiting_screenshot'",
            (tx_id, user.id),
        ).fetchone()
        if not row:
            conn.close()
            context.user_data.pop("flow", None)
            await update.message.reply_text("⚠️ <b>This payment request is no longer active.</b>", parse_mode=ParseMode.HTML)
            return

        if amount is None:
            amount = float(row["amount"] or 0)
        if not utr:
            utr = str(row["utr"] or "")
        pay_note = context.user_data.get("dep_code") or ""

        conn.execute(
            "UPDATE deposits SET screenshot=?, utr=? WHERE tx_id=? AND user_id=? AND status='waiting_screenshot'",
            (photo_id, utr, tx_id, user.id),
        )
        conn.commit()
        conn.close()

        wait_msg = await update.message.reply_text(
            "━━━━━━━━━━━━━━━━━━━━━━━\n"
            "  <b>Processing Payment…</b> 🔃\n"
            "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"  Payment ID:  <code>{html.escape(utr or tx_id)}</code>\n"
            f"  Amount:  <b>{fmt_price(amount)}</b>\n\n"
            "Verifying your transaction, please wait…",
            parse_mode=ParseMode.HTML,
        )

        found, matched_utr, sender, strong = False, None, None, False
        received_amount = 0.0
        qr_slot = int(context.user_data.get("dep_qr_slot") or 1)
        try:
            if not context.user_data.get("dep_qr_slot"):
                conn_s = get_db()
                row_s = conn_s.execute(
                    "SELECT gateway, utr FROM deposits WHERE tx_id = ?", (tx_id,)
                ).fetchone()
                conn_s.close()
                if row_s:
                    gw = str(row_s["gateway"] or "")
                    note = str(row_s["utr"] or "")
                    if "UPI2" in gw or "QR2" in note:
                        qr_slot = 2
                    elif "UPI1" in gw or "QR1" in note:
                        qr_slot = 1
        except Exception:
            pass

        async def _check_slot(slot_try: int):
            g_email, g_pass = _deposit_gmail_for_slot(slot_try)
            if not (g_email and g_pass and utr):
                return slot_try, (False, None, None, False, 0.0)
            loop = asyncio.get_event_loop()
            try:
                res = await asyncio.wait_for(
                    loop.run_in_executor(
                        None,
                        lambda em=g_email, pw=g_pass: check_gmail_payment(
                            float(amount), str(pay_note or tx_id), str(utr),
                            email_addr=em, password=pw,
                        ),
                    ),
                    timeout=18.0,
                )
            except Exception as e:
                logger.error("Gmail QR%s verify: %s", slot_try, e)
                return slot_try, (False, None, None, False, 0.0)
            return slot_try, res if isinstance(res, (list, tuple)) else (False, None, None, False, 0.0)

        slots = [qr_slot, 2 if qr_slot == 1 else 1]
        results = await asyncio.gather(
            _check_slot(slots[0]),
            _check_slot(slots[1]),
            return_exceptions=True,
        )

        ordered = []
        for r in results:
            if isinstance(r, Exception):
                continue
            ordered.append(r)
        ordered.sort(key=lambda x: 0 if x[0] == qr_slot else 1)
        matched_slot = qr_slot
        for slot_try, result_chk in ordered:
            if result_chk and result_chk[0]:
                found = True
                matched_slot = int(slot_try)
                matched_utr = result_chk[1] if len(result_chk) > 1 else utr
                sender = result_chk[2] if len(result_chk) > 2 else "UPI"
                strong = bool(result_chk[3]) if len(result_chk) > 3 else True
                try:
                    received_amount = float(result_chk[4] or 0) if len(result_chk) > 4 else 0.0
                except (TypeError, ValueError):
                    received_amount = 0.0
                if strong:
                    logger.info("Deposit UTR matched on QR%s (parallel)", slot_try)
                    break
            else:
                logger.info("Gmail QR%s: no match", slot_try)

        try:
            paid_amt = float(received_amount or 0)
        except (TypeError, ValueError):
            paid_amt = 0.0
        selected_amt = float(amount or 0)
        if paid_amt <= 0:
            credit_amount = 0.0
        else:
            fee = float(PLATFORM_FEE)
            credit_amount = max(0.0, round(paid_amt - fee, 2))

            if selected_amt > 0 and credit_amount > selected_amt + 1.0:
                credit_amount = max(0.0, round(selected_amt - fee, 2))

        if found and strong and credit_amount > 0:
            result = credit_approved_deposit(
                tx_id, user.id, float(credit_amount),
                utr=str(matched_utr or utr), gateway=f"UPI{matched_slot}-AUTO",
            )
            if result.get("ok"):
                for k in ("flow", "dep_tx_id", "dep_code", "dep_amount", "deposit_amount", "dep_utr", "dep_note"):
                    context.user_data.pop(k, None)
                _upi = html.escape(_deposit_upi_for_slot(matched_slot) or "—")
                _qr_label = f"QR{matched_slot} / UPI{matched_slot}"
                try:
                    await wait_msg.edit_text(
                        f"{divider()}\n✅ <b>PAYMENT APPROVED!</b>\n{divider()}\n\n"
                        f"💰 <b>Received:</b> {fmt_price(result.get('amount') or credit_amount)}\n"
                        f"📑 <b>UTR:</b> <code>{html.escape(str(matched_utr or utr))}</code>\n"
                        f"📱 <b>Paid on:</b> {_qr_label} — <code>{_upi}</code>\n"
                        f"💳 <b>Credited:</b> {fmt_price(result['wallet_credit'])}\n"
                        + (
                            f"📌 <b>Udhar deducted:</b> {fmt_price(result.get('debt_paid') or 0)}\n"
                            if float(result.get("debt_paid") or 0) > 0 else ""
                        )
                        + f"\n🛒 Happy shopping!",
                        parse_mode=ParseMode.HTML,
                        reply_markup=main_menu_kb(user.id),
                    )
                except Exception:
                    pass
                await log_event(
                    "deposit",
                    f"✅ <b>AUTO Deposit Verified (UTR match)</b>\n\n"
                    f"👤 <b>User:</b> <code>{user.id}</code>\n"
                    f"💰 <b>Received:</b> {fmt_price(result.get('amount') or credit_amount)}\n"
                    f"💰 <b>Wallet credit:</b> {fmt_price(result.get('wallet_credit') or 0)}\n"
                    f"📑 <b>UTR:</b> <code>{html.escape(str(matched_utr or utr))}</code>\n"
                    f"📱 <b>Paid on:</b> {_qr_label} — <code>{_upi}</code>\n"
                    f"📩 <b>From:</b> {html.escape(str(sender or 'UPI'))}",
                )

                uname = html.escape(user.first_name or result.get("first_name") or "User")
                dep_msg = (
                    f"✅ <b>Auto Deposit</b>\n"
                    f"👤 {uname} ({user.id})\n"
                    f"💰 Received {fmt_price(result.get('amount') or credit_amount)} → "
                    f"credited {fmt_price(result.get('wallet_credit') or 0)}\n"
                    f"📱 {_qr_label}: <code>{_upi}</code>\n"
                    f"UTR {html.escape(str(matched_utr or utr))}"
                )
                await notify_admins(dep_msg)
                return

            logger.warning("UTR matched but credit failed: %s", result.get("error"))

        fail_kb = InlineKeyboardMarkup([
            [btn("🔄 Try Again", "dep_try_again", style="success")],
            [btn("🆘 Contact Support", url=f"https://t.me/{support_username()}", style="primary")],
            [btn("❌ Cancel", "dep_cancel", style="danger")],
        ])
        try:
            await wait_msg.edit_text(
                "━━━━━━━━━━━━━━━━━━━━━━━\n"
                "  <b>Verification Failed</b>\n"
                "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"  Payment ID:  <code>{html.escape(utr or tx_id)}</code>\n\n"
                "  Payment ID not found in recent payment emails.\n\n"
                "If you believe this is an error,\n"
                "contact support with your payment ID + screenshot.",
                parse_mode=ParseMode.HTML,
                reply_markup=fail_kb,
            )
        except Exception:
            await update.message.reply_text(
                "━━━━━━━━━━━━━━━━━━━━━━━\n"
                "  <b>Verification Failed</b>\n"
                "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"  Payment ID:  <code>{html.escape(utr or tx_id)}</code>\n\n"
                "  Payment ID not found in recent payment emails.\n\n"
                "If you believe this is an error,\n"
                "contact support with your payment ID + screenshot.",
                parse_mode=ParseMode.HTML,
                reply_markup=fail_kb,
            )

        context.user_data["flow"] = None
        context.user_data["dep_tx_id"] = tx_id
        context.user_data["dep_amount"] = float(amount)
        context.user_data["dep_utr"] = utr

        await log_event(
            "deposit",
            f"❌ <b>Verification Failed</b>\n\n"
            f"👤 <b>User:</b> <code>{user.id}</code>\n"
            f"💵 <b>Amount:</b> {fmt_price(amount)}\n"
            f"🧾 <b>UTR:</b> <code>{html.escape(utr)}</code>\n"
            f"📎 Screenshot saved — no auto credit",
        )
        return

    if flow == "reseller_username":
        details = text.strip()
        if details.lower() in ("/cancel", "cancel"):
            context.user_data.pop("flow", None)
            context.user_data.pop("reseller_order", None)
            context.user_data.pop("reseller_plan", None)
            context.user_data.pop("reseller_plan_code", None)
            context.user_data.pop("reseller_price", None)
            await update.message.reply_text(
                "🚫 <b>Reseller setup cancelled.</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=main_menu_kb(user.id),
            )
            return

        uname = details if details.startswith("@") else (details if details else "—")
        if len(uname) < 2:
            await update.message.reply_text(
                "📩 <b>Send your username name @?</b>\n\n"
                "<i>Example:</i> <code>@yourusername</code>\n\n"
                "👨‍💼 Admin khud message karke API access dega.",
                parse_mode=ParseMode.HTML,
            )
            return
        plan_name = context.user_data.pop("reseller_plan", None) or "API ACCESS ONLY"
        order_ref = context.user_data.pop("reseller_order", None) or "—"
        price = context.user_data.pop("reseller_price", None)
        context.user_data.pop("reseller_plan_code", None)
        context.user_data.pop("flow", None)
        header = (
            f"{divider()}\n"
            f"🤖 <b>RESELLER API ACCESS REQUEST</b>\n"
            f"{divider()}\n\n"
            f"🪪 <b>User ID:</b> <code>{user.id}</code>\n"
            f"👤 <b>Name:</b> {html.escape(user.first_name or '—')}\n"
            f"📛 <b>Username submitted:</b> <code>{html.escape(uname)}</code>\n"
            f"📦 <b>Plan:</b> {html.escape(str(plan_name))} (₹149)\n"
            f"📑 <b>Order:</b> <code>{html.escape(str(order_ref))}</code>\n\n"
            f"⚡ <b>Action:</b> Message user and grant API access."
        )
        sent = 0
        admin_ids = []
        try:
            admin_ids = list(list_all_admin_ids())
        except Exception:
            admin_ids = list(ADMIN_IDS or [])
        if not admin_ids:
            admin_ids = list(ADMIN_IDS or [])
        for admin_id in admin_ids:
            try:
                await context.bot.send_message(
                    chat_id=int(admin_id),
                    text=header,
                    parse_mode=ParseMode.HTML,
                    reply_markup=InlineKeyboardMarkup([
                        [btn("↩️ REPLY TO USER", f"supr_{user.id}", style="primary")]
                    ]),
                )
                sent += 1
            except Exception as e:
                logger.error(f"Failed to forward reseller username to admin {admin_id}: {e}")
        await update.message.reply_text(
            f"{divider()}\n"
            f"✅ <b>USERNAME SENT!</b>\n"
            f"{divider()}\n\n"
            f"📩 Username: <code>{html.escape(uname)}</code>\n"
            f"👨‍💼 Admin khud message karke API access dega.\n\n"
            f"🆘 Contact: @rupexhh\n\n"
            f"<i>Keep the bot unblocked so we can message you.</i>",
            parse_mode=ParseMode.HTML,
            reply_markup=main_menu_kb(user.id),
        )
        await log_event(
            "admin",
            f"🤖 <b>Reseller Username Received (API ₹149)</b>\n\n"
            f"🪪 <code>{user.id}</code>\n"
            f"📛 {html.escape(uname)}\n"
            f"🧾 <code>{html.escape(str(order_ref))}</code>\n"
            f"📨 Delivered to {sent} admin(s)",
        )
        return

    if flow == "reseller_token":
        tok = text.strip().strip('"').strip("'")
        if tok.lower() in ("/cancel", "cancel"):
            context.user_data.pop("flow", None)
            context.user_data.pop("reseller_setup", None)
            await update.message.reply_text("🚫 Setup cancelled.", reply_markup=main_menu_kb(user.id), parse_mode=ParseMode.HTML)
            return
        if ":" not in tok or len(tok) < 30:
            await update.message.reply_text(
                "❌ Invalid token. Send full @BotFather token.\n<code>123456:AAFxxx</code>",
                parse_mode=ParseMode.HTML,
            )
            return
        context.user_data.setdefault("reseller_setup", {})["bot_token"] = tok
        context.user_data["flow"] = "reseller_owner"
        await update.message.reply_text(
            "<b>2/8 — Owner ID</b>\nNumeric Telegram ID (admin).\nExample: <code>123456789</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    if flow == "reseller_owner":
        if text.strip().lower() in ("/cancel", "cancel"):
            context.user_data.pop("flow", None)
            context.user_data.pop("reseller_setup", None)
            await update.message.reply_text("🚫 Setup cancelled.", reply_markup=main_menu_kb(user.id))
            return
        if not text.strip().lstrip("-").isdigit():
            await update.message.reply_text("❌ Numeric Owner ID only.")
            return
        context.user_data.setdefault("reseller_setup", {})["owner_id"] = int(text.strip())
        context.user_data["flow"] = "reseller_upi"
        await update.message.reply_text(
            "<b>3/8 — Fam Pay / UPI</b>\nExample: <code>name@fam</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    if flow == "reseller_upi":
        if text.strip().lower() in ("/cancel", "cancel"):
            context.user_data.pop("flow", None)
            context.user_data.pop("reseller_setup", None)
            await update.message.reply_text("🚫 Setup cancelled.", reply_markup=main_menu_kb(user.id))
            return
        upi = text.strip()
        if "@" not in upi:
            await update.message.reply_text("❌ Invalid UPI.", parse_mode=ParseMode.HTML)
            return
        context.user_data.setdefault("reseller_setup", {})["upi_id"] = upi[:64]
        context.user_data["flow"] = "reseller_gmail"
        await update.message.reply_text(
            "<b>4/8 — Gmail</b> (or <code>skip</code>)\nExample: <code>you@example.com</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    if flow == "reseller_gmail":
        if text.strip().lower() in ("/cancel", "cancel"):
            context.user_data.pop("flow", None)
            context.user_data.pop("reseller_setup", None)
            await update.message.reply_text("🚫 Setup cancelled.", reply_markup=main_menu_kb(user.id))
            return
        g = text.strip()
        if g.lower() == "skip":
            g = ""
        elif "@" not in g:
            await update.message.reply_text("❌ Gmail or <code>skip</code>.", parse_mode=ParseMode.HTML)
            return
        context.user_data.setdefault("reseller_setup", {})["gmail"] = g[:120]
        context.user_data["flow"] = "reseller_ch_link"
        await update.message.reply_text(
            "<b>5/8 — Channel link</b>\nExample: <code>https://t.me/your_channel</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    if flow == "reseller_ch_link":
        if text.strip().lower() in ("/cancel", "cancel"):
            context.user_data.pop("flow", None)
            context.user_data.pop("reseller_setup", None)
            await update.message.reply_text("🚫 Setup cancelled.", reply_markup=main_menu_kb(user.id))
            return
        link = text.strip()
        if "t.me/" not in link.lower() and not link.startswith("@"):
            await update.message.reply_text("❌ t.me link or @username.")
            return
        uname = link.split("t.me/")[-1].split("?")[0].strip("/") if "t.me/" in link else link.lstrip("@")
        context.user_data.setdefault("reseller_setup", {})["channel_link"] = link[:120]
        context.user_data["reseller_setup"]["channel_username"] = uname.lstrip("@")
        context.user_data["flow"] = "reseller_ch_id"
        await update.message.reply_text(
            "<b>6/8 — Channel ID</b>\nExample: <code>-1001234567890</code>\n<i>Bot must be admin there.</i>",
            parse_mode=ParseMode.HTML,
        )
        return

    if flow == "reseller_ch_id":
        if text.strip().lower() in ("/cancel", "cancel"):
            context.user_data.pop("flow", None)
            context.user_data.pop("reseller_setup", None)
            await update.message.reply_text("🚫 Setup cancelled.", reply_markup=main_menu_kb(user.id))
            return
        if not text.strip().lstrip("-").isdigit():
            await update.message.reply_text("❌ Numeric channel ID.")
            return
        context.user_data.setdefault("reseller_setup", {})["channel_id"] = int(text.strip())
        context.user_data["flow"] = "reseller_logs_link"
        await update.message.reply_text(
            "<b>7/8 — Logs channel link</b> (or <code>skip</code>)",
            parse_mode=ParseMode.HTML,
        )
        return

    if flow == "reseller_logs_link":
        if text.strip().lower() in ("/cancel", "cancel"):
            context.user_data.pop("flow", None)
            context.user_data.pop("reseller_setup", None)
            await update.message.reply_text("🚫 Setup cancelled.", reply_markup=main_menu_kb(user.id))
            return
        link = text.strip()
        context.user_data.setdefault("reseller_setup", {})["logs_link"] = "" if link.lower() == "skip" else link[:120]
        context.user_data["flow"] = "reseller_logs_id"
        await update.message.reply_text(
            "<b>8/8 — Logs channel ID</b> (or <code>skip</code>)",
            parse_mode=ParseMode.HTML,
        )
        return

    if flow == "reseller_logs_id":
        if text.strip().lower() in ("/cancel", "cancel"):
            context.user_data.pop("flow", None)
            context.user_data.pop("reseller_setup", None)
            await update.message.reply_text("🚫 Setup cancelled.", reply_markup=main_menu_kb(user.id))
            return
        raw = text.strip()
        if raw.lower() == "skip":
            logs_id = ""
        elif raw.lstrip("-").isdigit():
            logs_id = raw
        else:
            await update.message.reply_text("❌ Numeric ID or <code>skip</code>.", parse_mode=ParseMode.HTML)
            return
        setup = context.user_data.setdefault("reseller_setup", {})
        setup["logs_id"] = logs_id
        context.user_data.pop("flow", None)
        status = await update.message.reply_text("⏳ <b>Building your clone bot file…</b>", parse_mode=ParseMode.HTML)
        try:
            out_path = await build_reseller_bot_file(setup, user.id)

            caption = (
                f"🆕 <b>NEW RESELLER — CLONE BOT FILE</b>\n\n"
                f"👤 Buyer: <code>{user.id}</code> {html.escape(user.first_name or '')}\n"
                f"@{html.escape(user.username or 'none')}\n"
                f"🆔 Owner: <code>{setup.get('owner_id')}</code>\n"
                f"📢 @{html.escape(str(setup.get('channel_username') or ''))}\n"
                f"💳 <code>{html.escape(str(setup.get('upi_id') or ''))}</code>\n"
                f"🧾 Order: <code>{html.escape(str(setup.get('order_id') or ''))}</code>\n\n"
                f"📦 Host this file on GodHosting as main.py"
            )
            for admin_id in ADMIN_IDS:
                try:
                    with open(out_path, "rb") as fh:
                        await context.bot.send_document(
                            chat_id=admin_id,
                            document=InputFile(fh, filename=f"new_reseller_{user.id}.py"),
                            caption=caption,
                            parse_mode=ParseMode.HTML,
                        )
                except Exception as e:
                    logger.error("send clone to admin %s: %s", admin_id, e)

            try:
                await context.bot.delete_message(update.effective_chat.id, status.message_id)
            except Exception:
                pass
            await update.message.reply_text(
                f"✅ <b>Details received!</b>\n\n"
                f"🤖 Aapka clone bot <b>50 minutes</b> mein start ho jayega.\n"
                f"⏳ Tab tak wait karo — admin hosting complete karega.\n\n"
                f"<i>Bot online hone pe @BotFather wale bot pe /start try karna.</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=main_menu_kb(user.id),
            )
        except Exception as e:
            logger.exception("clone build: %s", e)
            try:
                await context.bot.delete_message(update.effective_chat.id, status.message_id)
            except Exception:
                pass
            await update.message.reply_text(
                f"❌ Build failed. Admin notified.\n<code>{html.escape(str(e)[:180])}</code>",
                parse_mode=ParseMode.HTML,
                reply_markup=main_menu_kb(user.id),
            )
            for admin_id in ADMIN_IDS:
                try:
                    await context.bot.send_message(
                        admin_id,
                        f"Clone build failed for <code>{user.id}</code>\n"
                        f"<code>{html.escape(json.dumps(setup)[:1200])}</code>",
                        parse_mode=ParseMode.HTML,
                    )
                except Exception:
                    pass
        context.user_data.pop("reseller_setup", None)
        return

    if flow == "reseller_details":
        details = text.strip()
        if not details or len(details) < 8:
            await update.message.reply_text(
                "❌ <b>Please send your Bot Token and Admin User ID.</b>\n\n"
                "<b>Example:</b>\n"
                "<code>Bot token - 123456:AAFxxxxxxxx\n"
                "Chat id - 0000000000\n"
                "Username - @xyz</code>",
                parse_mode=ParseMode.HTML,
            )
            return
        if details.lower() in ("/cancel", "cancel"):
            context.user_data.pop("flow", None)
            context.user_data.pop("reseller_order", None)
            context.user_data.pop("reseller_plan", None)
            context.user_data.pop("reseller_plan_code", None)
            context.user_data.pop("reseller_price", None)
            await update.message.reply_text(
                "🚫 <b>Reseller setup cancelled.</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=main_menu_kb(user.id),
            )
            return
        plan_name = context.user_data.pop("reseller_plan", None) or "—"
        order_ref = context.user_data.pop("reseller_order", None) or "—"
        context.user_data.pop("reseller_plan_code", None)
        context.user_data.pop("reseller_price", None)
        context.user_data.pop("flow", None)
        header = (
            f"{divider()}\n"
            f"🤖 <b>NEW RESELLER SETUP DETAILS</b>\n"
            f"{divider()}\n\n"
            f"🪪 <b>User ID:</b> <code>{user.id}</code>\n"
            f"👤 <b>Name:</b> {html.escape(user.first_name or '—')}\n"
            f"📛 <b>TG:</b> @{html.escape(user.username or '—')}\n"
            f"📦 <b>Plan:</b> {html.escape(str(plan_name))}\n"
            f"📑 <b>Order:</b> <code>{html.escape(str(order_ref))}</code>\n\n"
            f"📩 <b>Submitted details:</b>\n"
            f"<code>{html.escape(details[:2000])}</code>\n\n"
            f"↩️ Reply to this user in their chat if needed."
        )
        sent = 0
        admin_ids = []
        try:
            admin_ids = list(list_all_admin_ids())
        except Exception:
            admin_ids = list(ADMIN_IDS or [])
        if not admin_ids:
            admin_ids = list(ADMIN_IDS or [])
        for admin_id in admin_ids:
            try:
                await context.bot.send_message(
                    chat_id=int(admin_id),
                    text=header,
                    parse_mode=ParseMode.HTML,
                    reply_markup=InlineKeyboardMarkup([
                        [btn("↩️ REPLY TO USER", f"supr_{user.id}", style="primary")]
                    ]),
                )
                sent += 1
            except Exception as e:
                logger.error(f"Failed to forward reseller details to admin {admin_id}: {e}")
        await update.message.reply_text(
            f"{divider()}\n"
            f"✅ <b>DETAILS SENT TO ADMIN!</b>\n"
            f"{divider()}\n\n"
            f"📩 Your bot token &amp; user ID were delivered.\n"
            f"👨‍💼 Admin will complete your reseller setup soon.\n\n"
            f"🆘 Contact: @rupexhh\n\n"
            f"<i>Keep the bot unblocked so we can message you.</i>",
            parse_mode=ParseMode.HTML,
            reply_markup=main_menu_kb(user.id),
        )
        await log_event(
            "admin",
            f"🤖 <b>Reseller Details Received</b>\n\n"
            f"🪪 <code>{user.id}</code>\n"
            f"📦 {html.escape(str(plan_name))}\n"
            f"🧾 <code>{html.escape(str(order_ref))}</code>\n"
            f"📨 Delivered to {sent} admin(s)",
        )
        return

    if flow == "redeem_code":
        code_input = text.strip()
        if len(code_input) > 32 or not re.fullmatch(r"[A-Za-z0-9]+", code_input):
            await update.message.reply_text(
                "❌ <b>Invalid code format.</b>\n\n"
                "🎟 Codes are letters/numbers only (max 32 chars).\n"
                "📝 <i>Example:</i> <code>HOLIDAY50</code>",
                parse_mode=ParseMode.HTML,
            )
            return
        ok, result, bal = promo_redeem(user.id, code_input)
        context.user_data.pop("flow", None)
        if ok:
            await update.message.reply_text(
                f"{divider()}\n"
                f"🎟 <b>CODE REDEEMED!</b> 🎉\n"
                f"{divider()}\n\n"
                f"🎁 <b>Code:</b> <code>{code_input.upper()}</code>\n"
                f"💰 <b>Free balance added:</b> <b>{fmt_price(result)}</b>\n"
                f"💳 <b>New Balance:</b> <b>{fmt_price(bal)}</b>\n\n"
                f"🛒 <i>Go spend it — fresh stock is waiting!</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [btn("🛒 BUY NOW", "shop", style="success")],
                    [btn("🏠 Home", "menu")],
                ]),
            )
            await log_event("rewards",
                f"🎟 <b>Promo Code Redeemed</b>\n\n"
                f"👤 <b>User:</b> <code>{user.id}</code> ({html.escape(user.first_name)})\n"
                f"🎫 <b>Code:</b> <code>{code_input.upper()}</code>\n"
                f"💰 <b>Credited:</b> {fmt_price(result)}")
            await notify_admins(
                f"🎟 <b>Promo Redeemed</b>\n"
                f"👤 {html.escape(user.first_name)} (<code>{user.id}</code>)\n"
                f"🎫 <code>{code_input.upper()}</code> → {fmt_price(result)}")
        else:
            await update.message.reply_text(
                f"{result}\n\n<i>Double-check the code and try again.</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [btn("🎟 Try Another Code", "redeem", style="primary")],
                    [btn("🏠 Home", "menu")],
                ]),
            )
        return

    if flow == "bq_phones":
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        phones, bad = [], []
        for l in lines[:80]:
            p = l.replace(" ", "")
            if p.isdigit() and len(p) >= 8:
                p = "+" + p
            if p.startswith("+") and p[1:].isdigit() and 8 <= len(p) <= 15:
                if p not in phones:
                    phones.append(p)
            else:
                bad.append(l[:20])
        if not phones:
            await update.message.reply_text(
                "❌ <b>No valid phones found.</b>\n\n"
                "📝 Send one per line:\n<code>+919000000000\n+919812345678</code>",
                parse_mode=ParseMode.HTML,
            )
            return
        context.user_data["bq"] = {"phones": phones}
        context.user_data["flow"] = "bq_country"
        skip_note = f"\n⚠️ Skipped {len(bad)} invalid line(s)." if bad else ""
        await update.message.reply_text(
            f"✅ <b>{len(phones)} phone(s) ready!</b>{skip_note}\n\n"
            f"2️⃣ 🌍 <b>Send the country name</b> for ALL of them:\n\n"
            f"📝 <i>Example:</i> <code>India</code>",
            parse_mode=ParseMode.HTML,
            reply_markup=new_acc_cancel_kb(),
        )
        return

    if flow == "bq_country":
        b = context.user_data.get("bq") or {}
        if not b.get("phones"):
            context.user_data.pop("flow", None)
            await update.message.reply_text("❌ Flow expired. Start again from 📦 Stock Manager.")
            return
        country = " ".join(w.capitalize() for w in text.split())[:40]
        b["country"] = country
        b["flag"] = country_flag(country)
        context.user_data["bq"] = b
        context.user_data["flow"] = "bq_age_btn"
        await update.message.reply_text(
            f"🌍 {b['flag']} <b>{country}</b> for {len(b['phones'])} phone(s) ✓\n\n"
            f"3️⃣ ⏳ <b>Pick the account age:</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [
                    btn("🌱 Fresh (0-1m)", "bq_age_0", style="success"),
                    btn("⏳ 1 Month", "bq_age_1", style="success"),
                ],
                [
                    btn("⏳ 2 Months", "bq_age_2", style="success"),
                    btn("🏆 6 Months", "bq_age_6", style="success"),
                ],
                [
                    btn("👑 1 Year", "bq_age_12", style="success"),
                    btn("✏️ Custom", "bq_age_cust", style="primary"),
                ],
                [btn("❌ Cancel", "acc_cancel", style="danger")],
            ]),
        )
        return

    if flow in {"edit_detail_price", "edit_detail_bio", "edit_detail_country"}:
        try:
            aid = int(context.user_data.get("edit_account_id"))
        except Exception:
            clear_acc_flow(context)
            await update.message.reply_text("❌ <b>Edit flow expired.</b>", parse_mode=ParseMode.HTML)
            return
        acc = get_account_by_id(aid)
        if not acc or acc["is_sold"]:
            clear_acc_flow(context)
            await update.message.reply_text("❌ <b>Account not found or already sold.</b>", parse_mode=ParseMode.HTML)
            return
        if flow == "edit_detail_price":
            price = parse_price_input(text)
            if price is None or price <= 0:
                await update.message.reply_text("❌ <b>Invalid price.</b> Send a value like <code>35</code>.", parse_mode=ParseMode.HTML)
                return
            conn=get_db(); conn.execute("UPDATE tg_accounts SET price=?, usd_price=? WHERE id=? AND is_sold=0",(price,round(price/100.0,2),aid)); conn.commit(); conn.close()
            clear_acc_flow(context)
            await update.message.reply_text(f"✅ <b>Price updated:</b> {fmt_price(price)}", parse_mode=ParseMode.HTML, reply_markup=admin_stock_kb())
            return
        if flow == "edit_detail_bio":
            bio = "" if text.strip()=="-" else text.strip()
            if len(bio)>70:
                await update.message.reply_text("❌ <b>Bio is too long.</b> Max 70 characters.", parse_mode=ParseMode.HTML)
                return
            ok, detail = await update_account_telegram_bio(dict(acc), bio)
            if ok or session_is_fake(acc["session_string"] or ""):
                conn=get_db(); conn.execute("UPDATE tg_accounts SET bio=? WHERE id=?",(bio,aid)); conn.commit(); conn.close()
                result="✅ Bio updated." if ok else "⚠️ Bio saved in database only (no real Telegram session)."
            else:
                result=f"❌ Telegram bio update failed: {html.escape(str(detail)[:160])}"
            clear_acc_flow(context)
            await update.message.reply_text(result, parse_mode=ParseMode.HTML, reply_markup=admin_stock_kb())
            return
        if flow == "edit_detail_country":
            parts=text.strip().rsplit(" ",1)
            if len(parts)!=2 or not parts[0].strip() or not any(ord(c)>=0x1F1E6 for c in parts[1]):
                await update.message.reply_text("❌ Use format: <code>Country 🇯🇵</code>", parse_mode=ParseMode.HTML)
                return
            country=" ".join(parts[0].split())[:40]; flag="".join(parts[1].split())[:12]
            conn=get_db(); conn.execute("UPDATE tg_accounts SET country=?, flag_emoji=? WHERE id=? AND is_sold=0",(country,flag,aid)); conn.commit(); conn.close()
            clear_acc_flow(context)
            await update.message.reply_text(f"✅ <b>Country updated:</b> {flag} {html.escape(country)}", parse_mode=ParseMode.HTML, reply_markup=admin_stock_kb())
            return

    if flow == "stock_edit_name":
        old_country = context.user_data.get("stock_edit_country")
        new_country = " ".join(text.split()).strip()[:40]
        if not old_country or not new_country:
            await update.message.reply_text("❌ <b>Invalid country name.</b> Please send a valid name.", parse_mode=ParseMode.HTML)
            return
        if new_country.lower() == old_country.lower():
            await update.message.reply_text("⚠️ <b>Country name is unchanged.</b> Send a different name.", parse_mode=ParseMode.HTML)
            return
        context.user_data["stock_edit_new_country"] = new_country
        context.user_data["flow"] = "stock_edit_flag"
        await update.message.reply_text(
            f"✅ New name: <b>{html.escape(new_country)}</b>\n\n"
            f"🏳️ Now send the <b>new country flag emoji</b>.\n"
            f"Example: <code>🇯🇵</code>\n\n"
            f"⚠️ Send only the flag emoji.",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([[btn("❌ Cancel", "stk_edit_flag_cancel", style="danger")]]),
        )
        return

    if flow == "stock_edit_flag":
        old_country = context.user_data.get("stock_edit_country")
        new_country = context.user_data.get("stock_edit_new_country")
        new_flag = "".join(text.split())
        if not old_country or not new_country:
            context.user_data.pop("flow", None)
            await update.message.reply_text("❌ <b>Flow expired.</b> Open Admin → Stock again.", parse_mode=ParseMode.HTML)
            return

        if not new_flag or len(new_flag) > 12 or not any(ord(ch) >= 0x1F1E6 for ch in new_flag):
            await update.message.reply_text(
                "❌ <b>Invalid flag.</b> Send a country flag emoji like <code>🇯🇵</code>.",
                parse_mode=ParseMode.HTML,
            )
            return

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "UPDATE tg_accounts SET country = ?, flag_emoji = ? WHERE country = ? AND is_sold = 0",
            (new_country, new_flag, old_country),
        )
        updated = cur.rowcount
        conn.commit()
        conn.close()

        context.user_data.pop("stock_edit_country", None)
        context.user_data.pop("stock_edit_new_country", None)
        context.user_data.pop("flow", None)

        if updated <= 0:
            await update.message.reply_text(
                "⚠️ <b>No unsold stock was changed.</b> It may have been sold already.",
                parse_mode=ParseMode.HTML, reply_markup=admin_stock_kb(),
            )
            return

        await update.message.reply_text(
            f"{divider()}\n✅ <b>STOCK UPDATED SUCCESSFULLY</b>\n{divider()}\n\n"
            f"🌍 <b>New country:</b> {new_flag} {html.escape(new_country)}\n"
            f"📦 <b>Updated stock:</b> {updated} account(s)\n\n"
            f"🟢 The new name and flag are now live in the shop.",
            parse_mode=ParseMode.HTML,
            reply_markup=admin_stock_kb(),
        )
        await log_event("admin",
            f"✏️ <b>Stock Country/Flag Updated</b>\n\n"
            f"🌍 <b>Old:</b> {html.escape(old_country)}\n"
            f"🌍 <b>New:</b> {new_flag} {html.escape(new_country)}\n"
            f"📦 <b>Updated:</b> {updated} account(s)\n"
            f"👤 <b>By:</b> {html.escape(user.first_name)}")
        return

    if flow == "bq_age_custom":
        months = max(0, parse_age_string(text))
        b = context.user_data.get("bq") or {}
        if not b.get("phones"):
            context.user_data.pop("flow", None)
            await update.message.reply_text("❌ Flow expired. Start again from 📦 Stock Manager.")
            return
        b["age_months"] = months
        context.user_data["bq"] = b
        context.user_data["flow"] = "bq_price_btn"
        base = default_price()
        await update.message.reply_text(
            f"⏳ Age: {get_age_label(months)} ✓\n\n4️⃣ 💰 <b>Pick the price per account:</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [btn(f"💰 {fmt_price(base)} — default", "bq_price_d", style="success")],
                [
                    btn(f"💰 {fmt_price(base + 10)}", "bq_price_d10", style="success"),
                    btn(f"💰 {fmt_price(base + 25)}", "bq_price_d25", style="success"),
                ],
                [btn("✏️ Custom Price", "bq_price_cust", style="primary")],
                [btn("❌ Cancel", "acc_cancel", style="danger")],
            ]),
        )
        return

    if flow == "bq_price_custom":
        price = parse_price_input(text)
        if price is None:
            await update.message.reply_text("❌ <b>Invalid price.</b> Send a number like <code>30</code>", parse_mode=ParseMode.HTML)
            return
        b = context.user_data.get("bq") or {}
        if "age_months" not in b:
            context.user_data.pop("flow", None)
            await update.message.reply_text("❌ Flow expired. Start again from 📦 Stock Manager.")
            return
        b["price"] = price
        context.user_data["bq"] = b
        context.user_data.pop("flow", None)
        await update.message.reply_text(
            f"{divider()}\n🧾 <b>CONFIRM BULK ADD</b>\n{divider()}\n\n"
            f"🌍 {b['flag']} <b>{b['country']}</b>\n"
            f"⏳ {get_age_label(b['age_months'])}\n"
            f"💰 {fmt_price(price)} each\n"
            f"📱 <b>{len(b['phones'])} phone(s)</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [btn(f"💾 SAVE {min(len(b['phones']), 50)} ACCOUNTS", "bq_save", style="success")],
                [btn("❌ Cancel", "acc_cancel", style="danger")],
            ]),
        )
        return

    if flow == "support_msg":
        m = update.message
        if not (m.text or m.photo or m.video or m.document):
            await update.message.reply_text(
                "❌ Send a <b>text message or a screenshot</b> describing your issue.",
                parse_mode=ParseMode.HTML
            )
            return
        context.user_data.pop("flow", None)

        header = (
            f"{divider()}\n"
            f"🆘 <b>NEW SUPPORT TICKET</b>\n"
            f"{divider()}\n\n"
            f"👤 <b>User:</b> {html.escape(user.first_name)} (@{user.username or 'None'})\n"
            f"🆔 <b>ID:</b> <code>{user.id}</code>\n\n"
            f"↩️ <i>Tap below to answer directly in their chat.</i>"
        )
        reply_kb = InlineKeyboardMarkup([[btn("↩️ REPLY TO USER", f"supr_{user.id}", style="primary")]])

        sent_to = 0
        for admin_id in ADMIN_IDS:
            try:
                await context.bot.send_message(admin_id, header, parse_mode=ParseMode.HTML, reply_markup=reply_kb)
                await context.bot.copy_message(chat_id=admin_id, from_chat_id=m.chat_id, message_id=m.message_id)
                sent_to += 1
            except Exception:
                pass

        if sent_to:
            await update.message.reply_text(
                f"{divider()}\n✅ <b>MESSAGE SENT TO ADMIN!</b>\n{divider()}\n\n"
                f"📨 Your message was delivered with your user ID.\n"
                f"⏰ <i>The admin will reply right here in this chat — keep the bot unblocked!</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=main_menu_kb(user.id),
            )
            await log_event("admin",
                f"🆘 <b>Support Ticket Opened</b>\n\n"
                f"👤 <b>User:</b> {html.escape(user.first_name)} (<code>{user.id}</code>)\n"
                f"📬 <b>Delivered to:</b> {sent_to} admin(s)")
        else:
            await update.message.reply_text(
                f"⚠️ Couldn't reach the admins automatically.\n🆘 Please message @{support_username()} directly.",
                parse_mode=ParseMode.HTML,
            )
        return

    if flow == "bulk_qty":
        cat = (context.user_data.get("bulk_cat") or context.user_data.get("capi_cat") or "phishing").lower()
        country = str(context.user_data.get("bulk_country") or context.user_data.get("capi_country") or "").upper()
        raw = (text or "").strip().replace("pcs", "").replace("×", "").strip()
        try:
            count = int(float(raw))
        except (TypeError, ValueError):
            await update.message.reply_text(
                "❌ Send a number from <b>1</b> to <b>10</b> only.\nExample: <code>7</code>",
                parse_mode=ParseMode.HTML,
            )
            return
        if count < 1 or count > 10:
            await update.message.reply_text(
                "❌ Quantity must be between <b>1</b> and <b>10</b>.",
                parse_mode=ParseMode.HTML,
            )
            return

        meta = capi_category_meta(cat)
        user = update.effective_user
        db_user = get_or_create_user(user.id)
        bal = float(db_user.get("balance") or 0)
        ftok = _cheap_filters_token(context.user_data.get("capi_filters") or {})
        wait = await update.message.reply_text(
            f"⏳ Finding <b>{count}</b> cheapest accounts for <b>{html.escape(country)}</b>…",
            parse_mode=ParseMode.HTML,
        )
        base_f = capi_base_filters(cat, context.user_data.get("capi_filters") or {})
        search = await cheap_search_accounts(country, page=1, filters=base_f)
        items = list(search.get("items") or []) if search.get("ok") else []

        if search.get("ok") and len(items) < count and search.get("has_more"):
            s2 = await cheap_search_accounts(country, page=2, filters=base_f)
            if s2.get("ok"):
                items.extend(s2.get("items") or [])

        seen = set()
        uniq = []
        for it in items:
            if not isinstance(it, dict):
                continue
            iid = str(it.get("id") or "")
            if not iid or iid in seen:
                continue
            try:
                pr = float(it.get("price") or 0)
            except (TypeError, ValueError):
                pr = 0.0
            if pr <= 0:
                continue
            seen.add(iid)
            uniq.append(it)
        uniq.sort(key=lambda x: float(x.get("price") or 0))
        if len(uniq) < count:
            context.user_data.pop("flow", None)
            try:
                await context.bot.delete_message(update.effective_chat.id, wait.message_id)
            except Exception:
                pass
            await update.message.reply_text(
                f"❌ Only <b>{len(uniq)}</b> accounts available right now "
                f"(you asked for <b>{count}</b>).\nTry a smaller number.",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [btn("« Offers", f"capi_ap_{cat}_{country}_1_{ftok}", style="primary")],
                ]),
            )
            return
        picked = uniq[:count]
        prices = [float(x.get("price") or 0) for x in picked]
        total = round(sum(prices), 2)
        min_p = min(prices) if prices else 0
        max_p = max(prices) if prices else 0
        context.user_data["flow"] = None
        context.user_data["bulk_quote"] = {
            "cat": cat,
            "country": country,
            "count": count,
            "total": total,
            "min_price": min_p,
            "max_price": max_p,
            "ids": [str(x.get("id")) for x in picked],
        }
        iso2 = to_iso2(country) or country
        flag = iso_flag(iso2) if iso2 else "🌍"
        cname = SERVER_COUNTRY_NAMES.get(iso2, country)
        lines = [
            f"✦━━━━━━━━━━━━━━━━━━━━✦",
            f"📦 <b>BULK QUOTE</b>",
            f"✦━━━━━━━━━━━━━━━━━━━━✦",
            "",
            f"{flag} <b>{html.escape(cname)}</b> · {html.escape(meta['title'])}",
            f"🛒 Qty: <b>{count}</b> (cheapest available)",
            f"📉 Range: {fmt_price(min_p)} – {fmt_price(max_p)}",
            f"💰 <b>Total: {fmt_price(total)}</b>",
            f"💳 Your balance: <b>{fmt_price(bal)}</b>",
            "",
        ]
        if bal < total:
            lines.append(f"⚠️ Need <b>{fmt_price(total - bal)}</b> more — recharge first.")
            kb = InlineKeyboardMarkup([
                [btn("💳 Recharge", "dep", style="success")],
                [btn("« Offers", f"capi_ap_{cat}_{country}_1_{ftok}", style="primary")],
            ])
        else:
            lines.append("👇 Confirm to purchase these accounts now.")
            kb = InlineKeyboardMarkup([
                [btn(f"✅ Buy {count} · {fmt_price(total)}", f"capi_bulkgo_{cat}_{country}_{count}", style="success")],
                [btn("❌ Cancel", f"capi_ap_{cat}_{country}_1_{ftok}", style="danger")],
            ])
        try:
            await context.bot.delete_message(update.effective_chat.id, wait.message_id)
        except Exception:
            pass
        await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML, reply_markup=kb)
        return

    if flow == "capi_search":
        cat = (context.user_data.get("capi_cat") or "phishing").lower()
        q = text.strip()
        countries = context.user_data.get("capi_countries") or []
        if not countries:
            listing = await cheap_countries()
            countries = listing.get("countries") or [] if listing.get("ok") else []
        q_up = q.upper().replace(" ", "")
        q_low = q.lower().strip()
        match = None

        name_to_iso = {v.lower(): k for k, v in SERVER_COUNTRY_NAMES.items()}
        hint_iso = name_to_iso.get(q_low) or (q_up if len(q_up) == 2 else "")
        for c in countries:
            code = str(c.get("code") or "").upper()
            iso2 = str(c.get("iso2") or to_iso2(code) or "").upper()
            name = str(c.get("name") or "").lower()
            if (
                q_up == code or q_up == iso2
                or (hint_iso and hint_iso == iso2)
                or (q_low and q_low in name)
                or (name and name.startswith(q_low))
            ):
                match = c
                break
        if not match and hint_iso:
            match = {"code": hint_iso, "iso2": hint_iso, "name": SERVER_COUNTRY_NAMES.get(hint_iso, hint_iso)}
        context.user_data.pop("flow", None)
        if not match:
            await update.message.reply_text(
                f"❌ No country match for <code>{html.escape(q)}</code>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([[btn("← Back", f"capi_cat_{cat}", style="primary")]]),
            )
            return
        code = str(match.get("code") or "").upper()
        user_f = context.user_data.get("capi_filters") or {}
        ftok = _cheap_filters_token(user_f)

        await update.message.reply_text(
            f"⏳ Loading <b>{html.escape(match.get('name') or code)}</b>…",
            parse_mode=ParseMode.HTML,
        )
        search = await cheap_search_accounts(code, page=1, filters=capi_base_filters(cat, user_f))
        _cap = int(globals().get("CHEAP_MAX_OFFERS_PER_COUNTRY") or 18)
        items = (search.get("items") or [])[:_cap] if search.get("ok") else []
        context.user_data["capi_items"] = items
        if not items:
            await update.message.reply_text(
                "🟥 No accounts for this country with current filters.",
                reply_markup=InlineKeyboardMarkup([[btn("← Back", f"capi_cat_{cat}", style="primary")]]),
            )
            return
        msg, kb = build_capi_accounts_grid_kb(
            items, cat, code,
            country_name=str(match.get("name") or code),
            page=1, filters=user_f,
            has_more=False,
        )
        await update.message.reply_text(msg, parse_mode=ParseMode.HTML, reply_markup=kb)
        return

    if flow == "add_admin_id" and is_admin(user.id):
        if not text.isdigit():
            await update.message.reply_text("❌ Send a numeric Telegram user ID.")
            return
        uid = int(text)
        add_extra_admin(uid)
        context.user_data.pop("flow", None)
        await update.message.reply_text(
            f"✅ <b>Admin added:</b> <code>{uid}</code>\n\n"
            f"They can open /admin now.",
            parse_mode=ParseMode.HTML,
            reply_markup=admin_kb(),
        )
        try:
            await context.bot.send_message(
                uid,
                f"👑 You were added as admin of <b>{html.escape(store_name())}</b>.\nUse /admin",
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass
        return

    if flow and is_admin(user.id):

        if flow == "pc_name":
            code = text.strip().upper().replace(" ", "")
            if not re.fullmatch(r"[A-Za-z0-9]{3,32}", code):
                await update.message.reply_text(
                    "❌ <b>Invalid code.</b> Use 3–32 letters/numbers, no spaces.\n"
                    "📝 <i>Example:</i> <code>HOLIDAY50</code>",
                    parse_mode=ParseMode.HTML,
                )
                return
            if promo_get(code):
                await update.message.reply_text(
                    f"❌ <b><code>{code}</code> already exists!</b>\n\nSend a different code name:",
                    parse_mode=ParseMode.HTML,
                )
                return
            draft = context.user_data.get("pc_draft") or {}
            draft["code"] = code
            context.user_data["pc_draft"] = draft
            context.user_data["flow"] = "pc_amt"
            await update.message.reply_text(
                f"🎟 Code: <code>{code}</code> ✓\n\n"
                f"💰 <b>STEP 2/3 — amount per user?</b>\n\n👇 <i>Tap or type:</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [
                        btn("₹1", "pc_amt_1", style="success"),
                        btn("₹2", "pc_amt_2", style="success"),
                        btn("₹5", "pc_amt_5", style="success"),
                        btn("₹10", "pc_amt_10", style="success"),
                    ],
                    [btn("✏️ Custom Amount", "pc_amt_cust", style="primary")],
                    [btn("❌ Cancel", "pc_cancel", style="danger")],
                ]),
            )
            return

        if flow == "pc_amt":
            amount = parse_price_input(text)
            if amount is None:
                await update.message.reply_text("❌ <b>Invalid amount.</b> Send a number like <code>5</code>", parse_mode=ParseMode.HTML)
                return
            draft = context.user_data.get("pc_draft") or {}
            if "code" not in draft:
                context.user_data.pop("flow", None)
                await update.message.reply_text("❌ Flow expired. Start again from 🎟 Promo.")
                return
            draft["amount"] = amount
            context.user_data["pc_draft"] = draft
            context.user_data["flow"] = "pc_max"
            await update.message.reply_text(
                f"🎟 <code>{draft['code']}</code> = {fmt_price(amount)} per user ✓\n\n"
                f"👥 <b>STEP 3/3 — how many users can redeem?</b>\n\n👇 <i>Tap or type:</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [
                        btn("10", "pc_max_10", style="success"),
                        btn("25", "pc_max_25", style="success"),
                        btn("50", "pc_max_50", style="success"),
                        btn("100", "pc_max_100", style="success"),
                    ],
                    [btn("✏️ Custom", "pc_max_cust", style="primary")],
                    [btn("❌ Cancel", "pc_cancel", style="danger")],
                ]),
            )
            return

        if flow == "pc_max":
            if not text.strip().isdigit() or int(text) < 1:
                await update.message.reply_text("❌ Send a valid <b>number</b> like <code>25</code>", parse_mode=ParseMode.HTML)
                return
            draft = context.user_data.get("pc_draft") or {}
            if "code" not in draft or "amount" not in draft:
                context.user_data.pop("flow", None)
                await update.message.reply_text("❌ Flow expired. Start again from 🎟 Promo.")
                return
            code = draft["code"]
            amount = draft["amount"]
            max_uses = int(text)
            conn = get_db()
            conn.execute(
                "INSERT INTO promo_codes (code, amount, max_uses, is_active, created_by) VALUES (?, ?, ?, 1, ?)",
                (code, amount, max_uses, user.id),
            )
            conn.commit()
            conn.close()
            context.user_data.pop("pc_draft", None)
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                f"{divider()}\n🎟 <b>PROMO CODE CREATED!</b> 🎉\n{divider()}\n\n"
                f"🎫 <b>Code:</b> <code>{code}</code>\n"
                f"💰 <b>Value:</b> {fmt_price(amount)} per user\n"
                f"👥 <b>Max redemptions:</b> {max_uses}\n"
                f"💸 <b>Max payout:</b> {fmt_price(amount * max_uses)}\n\n"
                f"🟢 <i>LIVE now — post it in your channel!</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=admin_kb(),
            )
            await log_event("admin",
                f"🎟 <b>Promo Code Created</b>\n\n"
                f"🎫 <b>Code:</b> <code>{code}</code>\n"
                f"💰 <b>Value:</b> {fmt_price(amount)} x {max_uses}\n"
                f"👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if flow == "gv_amt":
            amount = parse_price_input(text)
            if amount is None:
                await update.message.reply_text("❌ <b>Invalid amount.</b> Send a number like <code>15</code>", parse_mode=ParseMode.HTML)
                return
            draft = context.user_data.get("gv_draft") or {}
            draft["amount"] = amount
            context.user_data["gv_draft"] = draft
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                f"💰 Prize: <b>{fmt_price(amount)}</b> per user ✓\n\n"
                f"👥 <b>Now pick the winners limit:</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [
                        btn("10", "agv_max_10", style="success"),
                        btn("25", "agv_max_25", style="success"),
                        btn("50", "agv_max_50", style="success"),
                        btn("100", "agv_max_100", style="success"),
                    ],
                    [btn("✏️ Custom", "agv_max_cust", style="primary")],
                    [btn("❌ Cancel", "agv_cancel", style="danger")],
                ]),
            )
            return

        if flow == "gv_max":
            if not text.isdigit():
                await update.message.reply_text("❌ Send a valid <b>number</b> like <code>40</code>", parse_mode=ParseMode.HTML)
                return
            draft = context.user_data.get("gv_draft") or {}
            if "amount" not in draft:
                context.user_data.pop("flow", None)
                await update.message.reply_text("❌ Flow expired. Start again from 🎉 Giveaway.", parse_mode=ParseMode.HTML)
                return
            draft["max"] = int(text)
            context.user_data["gv_draft"] = draft
            context.user_data.pop("flow", None)
            total_cost = draft["amount"] * draft["max"]
            await update.message.reply_text(
                f"{divider()}\n🚀 <b>READY TO LAUNCH!</b>\n{divider()}\n\n"
                f"💰 <b>Prize per user:</b> {fmt_price(draft['amount'])}\n"
                f"👥 <b>Max winners:</b> {draft['max']} users\n"
                f"💸 <b>Max total payout:</b> {fmt_price(total_cost)}",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [btn("🚀 LAUNCH GIVEAWAY 🎉", "agv_launch", style="success")],
                    [btn("❌ Cancel", "agv_cancel", style="danger")],
                ]),
            )
            return

        if flow == "support_reply":
            m = update.message
            uid = context.user_data.get("support_uid")
            context.user_data.pop("flow", None)
            if not uid:
                await update.message.reply_text("❌ Flow expired. Open the ticket again.", parse_mode=ParseMode.HTML)
                return
            context.user_data.pop("support_uid", None)
            try:
                await context.bot.copy_message(chat_id=uid, from_chat_id=m.chat_id, message_id=m.message_id)
                await update.message.reply_text(
                    f"✅ <b>Reply delivered to</b> <code>{uid}</code>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=admin_kb(),
                )
                await log_event("admin",
                    f"↩️ <b>Support Reply Sent</b>\n\n"
                    f"👤 <b>To user:</b> <code>{uid}</code>\n"
                    f"👮 <b>By:</b> {html.escape(user.first_name)}")
            except Exception:
                await update.message.reply_text(
                    "❌ Couldn't deliver — the user may have blocked the bot.",
                    parse_mode=ParseMode.HTML,
                    reply_markup=admin_kb(),
                )
            return

        if flow == "admin_bio_phone":
            phone = text.replace(" ", "").strip()
            if phone.isdigit():
                phone = "+" + phone
            if not phone.startswith("+") or len(phone) < 8 or not phone[1:].isdigit():
                await update.message.reply_text(
                    "❌ <b>Invalid phone!</b>\n\n📝 Send it with country code: <code>+919000000000</code>",
                    parse_mode=ParseMode.HTML,
                )
                return

            conn = get_db()
            row = conn.execute("SELECT * FROM tg_accounts WHERE phone = ?", (phone,)).fetchone()
            conn.close()
            if not row:
                await update.message.reply_text(
                    f"❌ No account found for <code>{html.escape(phone)}</code>.\n\n"
                    "Please send a number that exists in stock.",
                    parse_mode=ParseMode.HTML,
                    reply_markup=InlineKeyboardMarkup([[btn("❌ Cancel", "adm_bio_cancel", style="danger")]]),
                )
                return

            context.user_data["account_bio_phone"] = phone
            context.user_data["flow"] = "admin_bio_value"
            current_bio = row["bio"] or ""
            await update.message.reply_text(
                f"{divider()}\n📝 <b>CHANGE BIO</b>\n{divider()}\n\n"
                f"📱 <b>Phone:</b> <code>{html.escape(phone)}</code>\n"
                f"🌍 <b>Country:</b> {html.escape(row['country'] or '—')}\n"
                f"📝 <b>Current Bio:</b> {html.escape(current_bio or '—')}\n\n"
                f"Send the <b>new bio</b> now. Max <b>70 characters</b>.\n"
                f"⏭️ Send <code>-</code> to clear the bio.",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([[btn("❌ Cancel", "adm_bio_cancel", style="danger")]]),
            )
            return

        if flow == "admin_bio_value":
            phone = context.user_data.get("account_bio_phone", "")
            bio = "" if text.strip() == "-" else text.strip()
            if len(bio) > 70:
                await update.message.reply_text(
                    "❌ <b>Bio is too long.</b>\n\n📝 Keep it within <b>70 characters</b>.",
                    parse_mode=ParseMode.HTML,
                    reply_markup=InlineKeyboardMarkup([[btn("❌ Cancel", "adm_bio_cancel", style="danger")]]),
                )
                return

            conn = get_db()
            row = conn.execute("SELECT * FROM tg_accounts WHERE phone = ?", (phone,)).fetchone()
            conn.close()
            if not row:
                clear_acc_flow(context)
                await update.message.reply_text("❌ Account not found. Start again from 📦 Stock Manager.")
                return

            ok, detail = await update_account_telegram_bio(dict(row), bio)
            if ok:
                conn = get_db()
                conn.execute("UPDATE tg_accounts SET bio = ? WHERE phone = ?", (bio, phone))
                conn.commit()
                conn.close()
                status = "✅ Telegram profile bio updated and saved."
            else:

                if session_is_fake(row["session_string"] or ""):
                    conn = get_db()
                    conn.execute("UPDATE tg_accounts SET bio = ? WHERE phone = ?", (bio, phone))
                    conn.commit()
                    conn.close()
                    status = "⚠️ Saved in stock database only — this account has no real Telegram session."
                else:
                    status = f"❌ Telegram bio was not changed.\n<code>{html.escape(str(detail)[:180])}</code>"

            clear_acc_flow(context)
            await update.message.reply_text(
                f"{divider()}\n📝 <b>BIO UPDATE RESULT</b>\n{divider()}\n\n"
                f"📱 <b>Phone:</b> <code>{html.escape(phone)}</code>\n"
                f"📝 <b>Bio:</b> {html.escape(bio or '—')}\n\n"
                f"{status}",
                parse_mode=ParseMode.HTML,
                reply_markup=admin_stock_kb(),
            )
            return

        if flow == "acc_phone":
            phone = text.replace(" ", "")
            if not (phone.startswith("+") and len(phone) >= 8 and phone[1:].isdigit()) and not phone.isdigit():
                await update.message.reply_text(
                    "❌ <b>Invalid phone!</b>\n\n📝 Send it with country code: <code>+919000000000</code>",
                    parse_mode=ParseMode.HTML
                )
                return
            if phone.isdigit():
                phone = "+" + phone

            mode = context.user_data.get("acc_mode", "manual")
            acc = {"phone": phone, "mode": mode, "bio": ""}
            context.user_data["new_acc"] = acc
            context.user_data["flow"] = "acc_bio"

            await update.message.reply_text(
                f"{divider()}\n📝 <b>ADD ACCOUNT BIO</b>\n{divider()}\n\n"
                f"📱 <b>Phone:</b> <code>{phone}</code>\n\n"
                f"Send the <b>Telegram bio</b> you want to add to this account.\n"
                f"You can send up to <b>70 characters</b>.\n\n"
                f"⏭️ Send <code>-</code> to keep the bio empty.",
                parse_mode=ParseMode.HTML,
                reply_markup=new_acc_cancel_kb(),
            )
            return

        if flow == "acc_bio":
            acc = context.user_data.get("new_acc") or {}
            bio = "" if text.strip() == "-" else text.strip()
            if len(bio) > 70:
                await update.message.reply_text(
                    "❌ <b>Bio is too long.</b>\n\n📝 Keep it within <b>70 characters</b>.",
                    parse_mode=ParseMode.HTML,
                    reply_markup=new_acc_cancel_kb(),
                )
                return
            acc["bio"] = bio
            context.user_data["new_acc"] = acc
            phone = acc.get("phone", "")
            mode = acc.get("mode", "manual")

            if mode == "login":
                context.user_data["flow"] = "acc_otp"
                wait = await update.message.reply_text("📡 <i>Connecting to Telegram...</i>", parse_mode=ParseMode.HTML)
                result = await login_send_code(phone)
                if result.get("ok"):
                    await wait.edit_text(
                        f"{divider()}\n📲 <b>OTP SENT!</b>\n{divider()}\n\n"
                        f"📱 <b>Phone:</b> <code>{phone}</code>\n\n"
                        f"2️⃣ Telegram sent a login code to that account.\n"
                        f"👉 <b>Now send the OTP code here</b> (e.g. <code>54321</code>)\n\n"
                        f"🔐 <i>If the account has 2FA, the bot will ask for it next.</i>",
                        parse_mode=ParseMode.HTML,
                        reply_markup=new_acc_cancel_kb(),
                    )
                else:
                    clear_acc_flow(context)
                    await wait.edit_text(f"❌ {result.get('message')}", parse_mode=ParseMode.HTML)
                return

            context.user_data["flow"] = "acc_country"
            kb = []
            row = []
            for c in get_all_countries()[:18]:
                row.append(btn(f"{c['flag']} {c['country']}", f"nac_cty_{c['country']}", style="success"))
                if len(row) == 2:
                    kb.append(row)
                    row = []
            if row:
                kb.append(row)
            kb.append([btn("🌍 Other (type name)", "nac_cty_other", style="primary")])
            kb.append([btn("❌ Cancel", "acc_cancel", style="danger")])
            await update.message.reply_text(
                f"{divider()}\n🌍 <b>SELECT COUNTRY</b>\n{divider()}\n\n"
                f"📱 <code>{phone}</code> ✓\n\n👇 <i>Which country is this number?</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup(kb),
            )
            return

        if flow == "acc_country_other":
            acc = context.user_data.get("new_acc") or {}
            acc["country"] = " ".join(w.capitalize() for w in text.split())
            acc["flag"] = country_flag(acc["country"])
            context.user_data["new_acc"] = acc
            context.user_data["flow"] = "acc_age"
            fake_query = type("Q", (), {})()
            fake_query.message = update.message
            fake_query.edit_message_text = update.message.reply_text
            await show_age_buttons(fake_query, acc)
            return

        if flow == "acc_age_custom":
            months = parse_age_string(text)
            acc = context.user_data.get("new_acc") or {}
            acc["age_months"] = max(0, months)
            context.user_data["new_acc"] = acc
            context.user_data["flow"] = "acc_price"
            fake_query = type("Q", (), {})()
            fake_query.message = update.message
            fake_query.edit_message_text = update.message.reply_text
            await show_price_buttons(fake_query, acc)
            return

        if flow == "acc_price_custom":
            price = parse_price_input(text)
            if price is None:
                await update.message.reply_text(
                    "❌ <b>Invalid price!</b>\n\n📝 Send a number like <code>30</code>",
                    parse_mode=ParseMode.HTML
                )
                return
            acc = context.user_data.get("new_acc") or {}
            acc["price"] = price
            context.user_data["new_acc"] = acc
            context.user_data["flow"] = "acc_confirm"
            fake_query = type("Q", (), {})()
            fake_query.message = update.message
            fake_query.edit_message_text = update.message.reply_text
            await show_new_acc_confirm(fake_query, acc)
            return

        if flow == "acc_otp":
            otp = text.replace(" ", "").replace("\u2060", "")
            acc = context.user_data.get("new_acc") or {}
            phone = acc.get("phone", "")
            if not phone:
                clear_acc_flow(context)
                await update.message.reply_text("❌ Flow expired. Start again from 📦 Stock Manager.")
                return
            if not re.fullmatch(r"\d{4,6}", otp):
                await update.message.reply_text(
                    "⚠️ That doesn't look like a login code.\n\n"
                    "📝 Send only the <b>4–6 digit</b> code (no letters/spaces).",
                    parse_mode=ParseMode.HTML
                )
                return

            wait = await update.message.reply_text("🔎 <i>Verifying code...</i>", parse_mode=ParseMode.HTML)
            result = await login_verify_otp(phone, otp, acc.get("two_fa", ""), acc.get("bio", ""))

            if result.get("ok"):
                acc["session_string"] = result["session_string"]
                acc["tg_name"] = result.get("tg_name", "")
                acc["two_fa"] = acc.get("two_fa", "")
                context.user_data["new_acc"] = acc
                context.user_data["flow"] = "acc_country"
                kb = []
                row = []
                for c in get_all_countries()[:18]:
                    row.append(btn(f"{c['flag']} {c['country']}", f"nac_cty_{c['country']}", style="success"))
                    if len(row) == 2:
                        kb.append(row)
                        row = []
                if row:
                    kb.append(row)
                kb.append([btn("🌍 Other (type name)", "nac_cty_other", style="primary")])
                kb.append([btn("❌ Cancel", "acc_cancel", style="danger")])
                await wait.edit_text(
                    f"{divider()}\n✅ <b>LOGIN SUCCESSFUL!</b>\n{divider()}\n\n"
                    f"👤 <b>Account:</b> {html.escape(result.get('tg_name') or '')} {result.get('tg_username') or ''}\n\n"
                    f"3️⃣ 👇 <i>Now select the country for this stock:</i>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=InlineKeyboardMarkup(kb),
                )
            elif result.get("needs_2fa"):
                context.user_data["flow"] = "acc_2fa"
                await wait.edit_text(
                    f"🔐 <b>2FA PASSWORD REQUIRED</b>\n\n"
                    f"This account has two-step verification.\n"
                    f"👉 <b>Send the 2FA (cloud) password now:</b>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=new_acc_cancel_kb(),
                )
            else:
                fail = result.get("message", "Login failed.")
                if "No pending login" in fail or "expired" in fail.lower():
                    clear_acc_flow(context)
                await wait.edit_text(f"❌ {fail}", parse_mode=ParseMode.HTML)
            return

        if flow == "bq_bio":
            b = context.user_data.get("bq") or {}
            if not b.get("phones") or not b.get("country") or "price" not in b or "age_months" not in b:
                context.user_data.pop("flow", None)
                await update.message.reply_text("❌ Flow expired. Start again from 📦 Stock Manager.")
                return
            bio = "" if text.strip() == "-" else text.strip()
            if len(bio) > 70:
                await update.message.reply_text(
                    "❌ <b>Bio is too long.</b>\n\n📝 Keep it within <b>70 characters</b>.",
                    parse_mode=ParseMode.HTML,
                    reply_markup=new_acc_cancel_kb(),
                )
                return
            b["bio"] = bio
            context.user_data["bq"] = b
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                f"{divider()}\n🧾 <b>CONFIRM BULK ADD</b>\n{divider()}\n\n"
                f"🌍 {b['flag']} <b>{b['country']}</b>\n"
                f"⏳ {get_age_label(b['age_months'])}\n"
                f"💰 {fmt_price(b['price'])} each\n"
                f"📝 <b>Bio:</b> {html.escape(bio or '—')}\n"
                f"📱 <b>{len(b['phones'])} phone(s)</b>\n\n"
                f"👇 <i>Save & go live?</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [btn(f"💾 SAVE {min(len(b['phones']), 50)} ACCOUNTS", "bq_save", style="success")],
                    [btn("❌ Cancel", "acc_cancel", style="danger")],
                ]),
            )
            return

        if flow == "acc_2fa":
            acc = context.user_data.get("new_acc") or {}
            phone = acc.get("phone", "")
            acc["two_fa"] = text.strip()
            context.user_data["new_acc"] = acc
            context.user_data["flow"] = "acc_otp"
            await update.message.reply_text(
                "✅ 2FA password saved.\n\n"
                "📲 <b>Now send the OTP code</b> (the latest one from Telegram):",
                parse_mode=ParseMode.HTML,
            )
            return

        if flow == "set_price_country_val":
            price = parse_price_input(text)
            country = context.user_data.get("price_target")
            if price is None or not country:
                await update.message.reply_text("❌ <b>Invalid price.</b> Send a number like <code>25</code>", parse_mode=ParseMode.HTML)
                return
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM tg_accounts WHERE country LIKE ? AND is_sold = 0", (f"{country}%",))
            count = cur.fetchone()[0]
            if count:
                cur.execute("UPDATE tg_accounts SET price = ?, usd_price = ? WHERE country LIKE ? AND is_sold = 0",
                            (price, round(price / 100.0, 2), f"{country}%"))
            conn.commit()
            conn.close()
            context.user_data.pop("flow", None)
            context.user_data.pop("price_target", None)
            await update.message.reply_text(
                f"{divider()}\n✅ <b>PRICE UPDATED!</b>\n{divider()}\n\n"
                f"🌍 <b>{country}</b> — {count} account(s)\n"
                f"💰 <b>New price:</b> <b>{fmt_price(price)}</b>\n\n"
                f"🟢 <i>Live in the shop instantly!</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=admin_pricing_kb(),
            )
            await log_event("admin",
                f"💰 <b>Country Price Updated</b>\n\n🌍 <b>Country:</b> {country}\n"
                f"📦 <b>Accounts:</b> {count}\n💵 <b>New price:</b> {fmt_price(price)}\n"
                f"👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if flow == "set_price_phone":
            phone = text.replace(" ", "")
            if phone.isdigit():
                phone = "+" + phone
            conn = get_db()
            row = conn.execute("SELECT price, is_sold, country FROM tg_accounts WHERE phone = ?", (phone,)).fetchone()
            conn.close()
            if not row:
                await update.message.reply_text(f"❌ No account found for <code>{phone}</code>.", parse_mode=ParseMode.HTML)
                return
            if row["is_sold"]:
                await update.message.reply_text(f"❌ <code>{phone}</code> is already sold.", parse_mode=ParseMode.HTML)
                return
            context.user_data["price_target"] = phone
            context.user_data["flow"] = "set_price_phone_val"
            await update.message.reply_text(
                f"📱 <b>{phone}</b> ({row['country']})\n"
                f"💰 Current price: <b>{fmt_price(row['price'])}</b>\n\n"
                f"2️⃣ Send the <b>new price</b>:",
                parse_mode=ParseMode.HTML,
            )
            return

        if flow == "set_price_phone_val":
            price = parse_price_input(text)
            phone = context.user_data.get("price_target")
            if price is None or not phone:
                await update.message.reply_text("❌ <b>Invalid price.</b> Send a number like <code>25</code>", parse_mode=ParseMode.HTML)
                return
            conn = get_db()
            conn.execute("UPDATE tg_accounts SET price = ?, usd_price = ? WHERE phone = ? AND is_sold = 0",
                         (price, round(price / 100.0, 2), phone))
            conn.commit()
            conn.close()
            context.user_data.pop("flow", None)
            context.user_data.pop("price_target", None)
            await update.message.reply_text(
                f"{divider()}\n✅ <b>PRICE UPDATED!</b>\n{divider()}\n\n"
                f"📱 <code>{phone}</code>\n💰 <b>New price:</b> <b>{fmt_price(price)}</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=admin_pricing_kb(),
            )
            await log_event("admin",
                f"💰 <b>Phone Price Updated</b>\n\n📱 <b>Phone:</b> <code>{phone}</code>\n"
                f"💵 <b>New price:</b> {fmt_price(price)}\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if flow == "set_price_default_val":
            price = parse_price_input(text)
            if price is None:
                await update.message.reply_text("❌ <b>Invalid price.</b> Send a number like <code>25</code>", parse_mode=ParseMode.HTML)
                return
            set_setting("default_price", price)
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                f"{divider()}\n✅ <b>DEFAULT PRICE SET!</b>\n{divider()}\n\n"
                f"💰 <b>New default:</b> <b>{fmt_price(price)}</b>\n\n"
                f"<i>Used when you add stock without typing a price.</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=admin_pricing_kb(),
            )
            await log_event("admin",
                f"⚙️ <b>Default Price Changed</b>\n\n💵 <b>New:</b> {fmt_price(price)}\n"
                f"👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if flow == "set_api_margin_val":
            amount = parse_price_input(text)
            if amount is None or amount < 0 or amount > 500:
                await update.message.reply_text(
                    "❌ <b>Invalid margin %.</b> Send a number like <code>10</code> or <code>0</code> (0–500).",
                    parse_mode=ParseMode.HTML,
                )
                return
            set_setting("cheap_markup_pct", amount)

            try:
                for k in list(_cheap_cache.keys()):
                    if isinstance(k, str) and (
                        k.startswith("cheap_acc_v3:")
                        or k.startswith("cheap_item_")
                        or k.startswith("capi_mins_")
                        or k.startswith("cheap_countries")
                    ):
                        _cheap_cache.pop(k, None)
            except Exception:
                pass
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                f"{divider()}\n✅ <b>CHEAP API MARGIN SET!</b>\n{divider()}\n\n"
                f"📈 <b>New margin:</b> <b>{amount:.1f}%</b>\n"
                f"<i>Sell price = API cost × (1 + {amount:.1f}%). Live on next catalog refresh.</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=admin_pricing_kb(),
            )
            await log_event("admin",
                f"📈 <b>Cheap API Margin Changed</b>\n\n💵 <b>New:</b> {amount:.1f}%\n"
                f"👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if flow == "bal_id":
            if not text.isdigit():
                await update.message.reply_text("❌ Send a valid <b>numeric user ID</b>.", parse_mode=ParseMode.HTML)
                return
            conn = get_db()
            row = conn.execute("SELECT first_name, balance FROM users WHERE user_id = ?", (int(text),)).fetchone()
            conn.close()
            if not row:
                await update.message.reply_text("❌ User not found in database.", parse_mode=ParseMode.HTML)
                return
            context.user_data["bal_uid"] = int(text)
            context.user_data["flow"] = "bal_amt"
            mode = context.user_data.get("bal_mode") or "add"
            if mode == "deduct":
                prompt = (
                    f"👤 <b>User:</b> {html.escape(row['first_name'])} (<code>{text}</code>)\n"
                    f"💰 Current balance: <b>{fmt_price(row['balance'])}</b>\n\n"
                    f"2️⃣ Send the <b>amount to DEDUCT</b> (positive number, e.g. <code>50</code>):"
                )
            else:
                prompt = (
                    f"👤 <b>User:</b> {html.escape(row['first_name'])} (<code>{text}</code>)\n"
                    f"💰 Current balance: <b>{fmt_price(row['balance'])}</b>\n\n"
                    f"2️⃣ Send the <b>amount to ADD</b> (e.g. <code>100</code>):"
                )
            await update.message.reply_text(prompt, parse_mode=ParseMode.HTML)
            return

        if flow == "bal_amt":
            try:
                amount = float(text.replace("₹", "").replace(",", "").strip())
            except Exception:
                await update.message.reply_text("❌ Invalid amount. Send a number like <code>100</code>.", parse_mode=ParseMode.HTML)
                return
            uid = context.user_data.get("bal_uid")
            if not uid:
                context.user_data.pop("flow", None)
                context.user_data.pop("bal_mode", None)
                await update.message.reply_text("❌ Flow expired.")
                return
            mode = context.user_data.get("bal_mode") or "add"

            if mode == "deduct":
                amount = -abs(amount)
            elif amount == 0:
                await update.message.reply_text("❌ Amount cannot be zero.", parse_mode=ParseMode.HTML)
                return

            if amount < 0:
                conn = get_db()
                row = conn.execute("SELECT balance FROM users WHERE user_id = ?", (uid,)).fetchone()
                conn.close()
                cur_bal = float(row["balance"] if row else 0)
                if cur_bal + amount < 0:
                    amount = -cur_bal
            new_bal = update_user_balance(uid, amount)
            context.user_data.pop("flow", None)
            context.user_data.pop("bal_uid", None)
            context.user_data.pop("bal_mode", None)
            added = amount >= 0
            await update.message.reply_text(
                f"{divider()}\n✅ <b>BALANCE {'ADDED' if added else 'DEDUCTED'}!</b>\n{divider()}\n\n"
                f"👤 <b>User:</b> <code>{uid}</code>\n"
                f"💵 <b>{'Added' if added else 'Deducted'}:</b> {fmt_price(abs(amount))}\n"
                f"💳 <b>New Balance:</b> <b>{fmt_price(new_bal)}</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=admin_users_kb(),
            )
            try:
                if added:
                    await context.bot.send_message(
                        uid,
                        f"💰 <b>BALANCE CREDITED!</b>\n\n"
                        f"💵 <b>Added:</b> {fmt_price(amount)}\n"
                        f"💳 <b>New Balance:</b> {fmt_price(new_bal)}\n\n"
                        f"🛒 <i>Happy shopping!</i>",
                        parse_mode=ParseMode.HTML,
                    )
                else:
                    await context.bot.send_message(
                        uid,
                        f"💸 <b>BALANCE DEDUCTED</b>\n\n"
                        f"💵 <b>Removed:</b> {fmt_price(abs(amount))}\n"
                        f"💳 <b>New Balance:</b> {fmt_price(new_bal)}\n\n"
                        f"<i>If this looks wrong, contact support.</i>",
                        parse_mode=ParseMode.HTML,
                    )
            except Exception:
                pass
            await log_event("admin",
                f"💰 <b>Balance {'Added' if added else 'Deducted'} (Admin)</b>\n\n"
                f"👤 <b>User:</b> <code>{uid}</code>\n💵 <b>Amount:</b> {fmt_price(abs(amount))}\n"
                f"💳 <b>New Balance:</b> {fmt_price(new_bal)}\n👮 <b>By:</b> {html.escape(user.first_name)}")
            return

        if flow == "ban_id":
            if not text.isdigit():
                await update.message.reply_text("❌ Send a valid <b>numeric user ID</b>.", parse_mode=ParseMode.HTML)
                return
            uid = int(text)
            conn = get_db()
            row = conn.execute("SELECT first_name, is_banned FROM users WHERE user_id = ?", (uid,)).fetchone()
            conn.close()
            if not row:
                await update.message.reply_text("❌ User not found.", parse_mode=ParseMode.HTML)
                return
            context.user_data["ban_uid"] = uid
            context.user_data.pop("flow", None)
            state = "🚫 BANNED" if row["is_banned"] else "🟢 ACTIVE"
            action = "♻️ UNBAN USER" if row["is_banned"] else "🚫 BAN USER"
            await update.message.reply_text(
                f"👤 <b>User:</b> {html.escape(row['first_name'])} (<code>{uid}</code>)\n"
                f"📊 <b>Status:</b> {state}\n\n👇 <i>Confirm action:</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [btn(action, "us_ban_do", style="danger" if not row["is_banned"] else "success")],
                    [btn("« Back", "adm_users", style="primary")],
                ]),
            )
            return

        if flow == "info_id":
            if not text.isdigit():
                await update.message.reply_text("❌ Send a valid <b>numeric user ID</b>.", parse_mode=ParseMode.HTML)
                return
            context.user_data.pop("flow", None)
            conn = get_db()
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (int(text),)).fetchone()
            ocount = conn.execute("SELECT COUNT(*) FROM orders WHERE user_id = ?", (int(text),)).fetchone()[0]
            conn.close()
            if not row:
                await update.message.reply_text("❌ User not found.", parse_mode=ParseMode.HTML)
                return
            msg = (
                f"{divider()}\n🔍 <b>USER INFO</b>\n{divider()}\n\n"
                f"🆔 <b>ID:</b> <code>{row['user_id']}</code>\n"
                f"👤 <b>Name:</b> {html.escape(row['first_name'])}\n"
                f"📛 <b>Username:</b> @{row['username'] or 'None'}\n"
                f"{divider()}\n"
                f"💰 <b>Balance:</b> {fmt_price(row['balance'])}\n"
                f"📦 <b>Orders:</b> {row['total_orders']} (db orders: {ocount})\n"
                f"💸 <b>Total Spent:</b> {fmt_price(row['total_spent'])}\n"
                f"👥 <b>Referred by:</b> {row['referred_by'] or '—'}\n"
                f"📅 <b>Joined:</b> {str(row['joined_at'])[:16]}\n"
                f"📊 <b>Status:</b> {'🚫 BANNED' if row['is_banned'] else '🟢 ACTIVE'}"
            )
            await update.message.reply_text(msg, parse_mode=ParseMode.HTML, reply_markup=admin_users_kb())
            return

        if flow == "bc_msg":
            m = update.message
            if not (m.text or m.photo or m.video or m.audio or m.document or m.animation or m.sticker):
                await update.message.reply_text("❌ Send a <b>text, photo, video or document</b> to broadcast.", parse_mode=ParseMode.HTML)
                return
            context.user_data["bc_chat"] = m.chat_id
            context.user_data["bc_mid"] = m.message_id
            context.user_data.pop("flow", None)
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM users WHERE is_banned = 0")
            total = cur.fetchone()[0]
            conn.close()
            await m.reply_text(
                f"{divider()}\n👀 <b>BROADCAST PREVIEW</b>\n{divider()}\n\n"
                f"☝️ <i>Your message is above.</i>\n\n"
                f"👥 <b>Will be sent to:</b> {total} users\n\n"
                f"👇 <i>Confirm below:</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=broadcast_confirm_kb(),
            )
            return

        if flow == "set_menu_video":
            if not is_admin(user.id):
                context.user_data.pop("flow", None)
                return
            global _MENU_VIDEO_FILE_ID
            if update.message.video:
                fid = update.message.video.file_id
                set_setting("menu_video_file_id", fid)
                set_setting("menu_video_url", "")
                _MENU_VIDEO_FILE_ID = fid
                context.user_data.pop("flow", None)
                await update.message.reply_text(
                    "✅ <b>Menu video saved!</b>\nAb /start pe main menu ke saath video aayegi.",
                    parse_mode=ParseMode.HTML,
                    reply_markup=admin_settings_kb(),
                )
                return
            if update.message.animation:
                fid = update.message.animation.file_id
                set_setting("menu_video_file_id", fid)
                set_setting("menu_video_url", "")
                _MENU_VIDEO_FILE_ID = fid
                context.user_data.pop("flow", None)
                await update.message.reply_text(
                    "✅ <b>Menu animation saved!</b>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=admin_settings_kb(),
                )
                return
            text_in = (update.message.text or "").strip()
            if text_in.startswith("http://") or text_in.startswith("https://"):
                set_setting("menu_video_url", text_in)
                set_setting("menu_video_file_id", "")
                _MENU_VIDEO_FILE_ID = None
                context.user_data.pop("flow", None)
                await update.message.reply_text(
                    "✅ <b>Menu video URL saved!</b>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=admin_settings_kb(),
                )
                return
            await update.message.reply_text("❌ Video bhejo (ya HTTPS link).", parse_mode=ParseMode.HTML)
            return

        if flow == "cfg_name":
            set_setting("store_name", text[:64])
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                f"✅ <b>Bot name is now:</b> <b>{html.escape(text[:64])}</b>\n\n<i>Live everywhere instantly!</i>",
                parse_mode=ParseMode.HTML, reply_markup=admin_settings_kb())
            return

        if flow == "cfg_tag":
            set_setting("bot_tagline", text[:100])
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                f"✅ <b>Tagline is now:</b> <i>{html.escape(text[:100])}</i>",
                parse_mode=ParseMode.HTML, reply_markup=admin_settings_kb())
            return

        if flow == "fsch_add":
            if not is_admin(user.id):
                context.user_data.pop("flow", None)
                return
            raw = (text or "").strip()
            if raw.lower() in ("/cancel", "cancel"):
                context.user_data.pop("flow", None)
                await update.message.reply_text("Cancelled.", reply_markup=admin_settings_kb())
                return
            parts = [p.strip() for p in raw.replace(",", "\n").splitlines() if p.strip()]
            if len(parts) < 2:
                await update.message.reply_text(
                    "❌ 3 lines bhejo:\n<code>ID\nlink\npublic|private</code>",
                    parse_mode=ParseMode.HTML,
                )
                return
            id_part = parts[0].strip()
            link_part = parts[1].strip()
            kind = (parts[2] if len(parts) > 2 else "").strip().lower()
            private = kind in ("private", "priv", "yes", "1", "true")

            if not private and kind not in ("public", "pub"):
                lp = link_part.lower()
                if "/+" in lp or "joinchat" in lp:
                    private = True
            try:
                cid = int(id_part)
            except ValueError:
                await update.message.reply_text("❌ Channel ID numeric hona chahiye (-100…).")
                return
            uname = ""
            invite = link_part
            if link_part.startswith("@"):
                uname = link_part.lstrip("@")
                invite = f"https://t.me/{uname}"
            elif "t.me/" in link_part:
                tail = link_part.split("t.me/")[-1].split("?")[0].strip("/")
                if not tail.startswith("+") and not tail.startswith("joinchat"):
                    uname = tail
            title = uname or ("Private" if private else str(cid))
            add_force_channel(cid, username=uname, title=title, invite=invite, private=private)

            if uname and not private:
                set_setting("channel_username", uname)
            context.user_data.pop("flow", None)
            context.user_data.pop("awaiting_fsch", None)
            await update.message.reply_text(
                f"✅ <b>Channel added</b>\n\n"
                f"{'🔒 Private' if private else '🌐 Public'}: <code>{cid}</code>\n"
                f"Link: {html.escape(invite)}\n\n"
                f"Total force channels: <b>{len(get_force_channels())}</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=admin_settings_kb(),
            )
            return

        if flow == "cfg_channel":

            set_setting("channel_username", text.lstrip("@")[:64])
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                f"✅ <b>Channel username:</b> @{channel_username()}",
                parse_mode=ParseMode.HTML, reply_markup=admin_settings_kb())
            return

        if flow == "cfg_support":
            set_setting("support_username", text.lstrip("@")[:64])
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                f"✅ <b>Support is now:</b> @{support_username()}",
                parse_mode=ParseMode.HTML, reply_markup=admin_settings_kb())
            return

        if flow == "cfg_upi":
            set_setting("upi_id", text[:64])
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                f"✅ <b>UPI is now:</b> <code>{upi_id()}</code>",
                parse_mode=ParseMode.HTML, reply_markup=admin_settings_kb())
            return

    return

async def _post_init(app):

    await _get_http_client()
    await load_premium_emoji_packs()
    global _MENU_VIDEO_FILE_ID
    try:
        fid = (get_setting("menu_video_file_id", "") or "").strip()
        if fid:
            _MENU_VIDEO_FILE_ID = fid
            print("🎬 Menu video file_id loaded")
        else:
            print("ℹ️  Menu video not set — Admin → Settings → Set Menu Video")
    except Exception as e:
        print(f"menu video load: {e}")
    try:
        await app.bot.set_commands([
            ("start", "Open the shop 🛒"),
            ("buy", "Buy accounts 🛒"),
            ("balance", "View profile & balance 💰"),
            ("profile", "View your profile 👤"),
            ("addfund", "Add funds 💳"),
            ("orders", "View orders 📦"),
            ("support", "Support & Terms 📜"),
            ("terms", "Terms of service 📜"),
            ("admin", "Open admin panel 👑"),
            ("help", "Show commands 📖"),
        ])
    except Exception as e:
        logger.debug(f"set_commands skipped: {e}")
    print(f"✅ {store_name()} v{BOT_VERSION} is live — 100% button-driven!")
    print("🎨 Colored buttons: ACTIVE (primary / success / danger)")
    print(f"✨ Premium emoji ACTIVE — {len(PREMIUM_EMOJI_MAP)} mappings (flags=FlagsEmoji2024)")

async def _post_shutdown(app):
    global _http_client
    if _http_client is not None and not _http_client.is_closed:
        await _http_client.aclose()
        _http_client = None

async def _global_error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):

    err = context.error
    logger.exception("Unhandled error: %s", err)
    try:

        chat = getattr(update, "effective_chat", None) if update else None
        chat_type = str(getattr(chat, "type", "") or "").lower() if chat else ""
        if chat_type != "private":

            if update and getattr(update, "callback_query", None):
                try:
                    await update.callback_query.answer("Error — open bot in private chat.", show_alert=False)
                except Exception:
                    pass
            return
        user = getattr(update, "effective_user", None) if update else None
        if not user or not getattr(user, "id", None) or getattr(user, "is_bot", False):
            return
        msg = "⚠️ Something went wrong. Please try again or /start."
        if update and getattr(update, "callback_query", None):
            q = update.callback_query
            try:
                await q.answer("Error — try again.", show_alert=True)
            except Exception:
                pass
            try:
                if q.message:
                    await q.message.reply_text(msg, parse_mode=ParseMode.HTML)
            except Exception:
                pass
        elif update and getattr(update, "effective_message", None):
            await update.effective_message.reply_text(msg, parse_mode=ParseMode.HTML)
    except Exception:
        pass

async def chat_join_request_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    req = getattr(update, "chat_join_request", None)
    if not req:
        return
    user = req.from_user
    chat = req.chat
    if not user or not chat:
        return
    uid = user.id
    cid = chat.id
    try:
        force_ids = {int(c.get("id") or 0) for c in get_force_channels()}
    except Exception:
        force_ids = set()
    if cid not in force_ids:
        return
    try:
        record_force_join_request(uid, cid)
    except Exception as e:
        logger.warning("record join request failed: %s", e)
        return
    try:
        title = html.escape(getattr(chat, "title", None) or str(cid))
        await context.bot.send_message(
            uid,
            f"✅ <b>Join request received</b> for <b>{title}</b>.\n\n"
            f"Ab bot mein <b>I Joined / Requested — Check</b> dabao.",
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass

def main():
    if not BOT_TOKEN:
        raise SystemExit("❌ BOT_TOKEN is missing! Set it in the CONFIG block or as an environment variable.")

    init_db()
    try:
        _ensure_force_join_table()
    except Exception:
        pass
    try:
        _ensure_force_join_table()
    except Exception:
        pass
    print(f"🚀 Starting {store_name()} v{BOT_VERSION}...")
    print(f"⚙️  Default price: {fmt_price(default_price())} • Admins: {ADMIN_IDS}")
    print(f"📋 Logs → chat {LOGS_CHAT_ID or 'DISABLED'} | events: {[k for k, v in LOG_EVENTS.items() if v]}")

    otp_thread = threading.Thread(target=run_otp_sync, daemon=True)
    otp_thread.start()
    print("🔄 OTP Forwarder background thread started...")

    app = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .concurrent_updates(16)
        .connection_pool_size(32)
        .pool_timeout(5.0)
        .post_init(_post_init)
        .build()
    )

    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler(
        ["buy", "balance", "profile", "bal", "addfund", "orders", "support", "terms", "admin", "help", "cancel"],
        command_handler,
    ))

    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(ChatJoinRequestHandler(chat_join_request_handler))

    app.add_handler(MessageHandler(
        (filters.TEXT | filters.PHOTO | filters.VIDEO | filters.Document.ALL)
        & ~filters.COMMAND
        & (filters.ChatType.PRIVATE | filters.ChatType.GROUPS),
        message_handler,
    ))
    app.add_error_handler(_global_error_handler)

    print(f"✅ Bot is running! 100% premium button UI.")
    app.run_polling()

if __name__ == "__main__":
    main()
