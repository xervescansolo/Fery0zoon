"""SQLite storage. One .db file in data/, created automatically at runtime."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  user_id INTEGER PRIMARY KEY,
  premium_until REAL DEFAULT 0,
  premium_lifetime INTEGER DEFAULT 0,
  secretmode INTEGER DEFAULT 0,
  footer_text TEXT DEFAULT '',
  footer_enabled INTEGER DEFAULT 1,
  color TEXT DEFAULT '',
  timezone TEXT DEFAULT 'UTC',
  lastfm TEXT DEFAULT '',
  paynote TEXT DEFAULT '',
  ltc_address TEXT DEFAULT '',
  c2i_rate REAL DEFAULT 0,
  i2c_rate REAL DEFAULT 0,
  upi_slots TEXT DEFAULT '{}',
  wallet_slots TEXT DEFAULT '{}',
  vouch_format TEXT DEFAULT '',
  vouch_msg TEXT DEFAULT '',
  exch_format TEXT DEFAULT '',
  exch_msg TEXT DEFAULT '',
  cvouch_format TEXT DEFAULT '',
  settings TEXT DEFAULT '{}',
  created_at REAL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS economy(
  user_id INTEGER PRIMARY KEY,
  wallet INTEGER DEFAULT 0,
  bank INTEGER DEFAULT 0,
  bank_capacity INTEGER DEFAULT 5000,
  last_daily REAL DEFAULT 0,
  last_bonus REAL DEFAULT 0,
  last_interest REAL DEFAULT 0,
  joinbonus INTEGER DEFAULT 0,
  stats TEXT DEFAULT '{}',
  juul TEXT DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS blacklist(
  user_id INTEGER PRIMARY KEY, reason TEXT DEFAULT '', added_by INTEGER DEFAULT 0, added_at REAL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS tags(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT, content TEXT,
  UNIQUE(user_id, name)
);
CREATE TABLE IF NOT EXISTS saved_embeds(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT, data TEXT,
  UNIQUE(user_id, name)
);
CREATE TABLE IF NOT EXISTS giveaways(
  id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER DEFAULT 0, channel_id INTEGER DEFAULT 0,
  message_id INTEGER DEFAULT 0, creator_id INTEGER, prize TEXT, winners INTEGER DEFAULT 1,
  ends_at REAL DEFAULT 0, participants TEXT DEFAULT '[]', ended INTEGER DEFAULT 0, winner_ids TEXT DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS gift_keys(
  key TEXT PRIMARY KEY, created_by INTEGER, duration_days INTEGER DEFAULT 30,
  lifetime INTEGER DEFAULT 0, redeemed_by INTEGER DEFAULT 0, redeemed_at REAL DEFAULT 0,
  revoked INTEGER DEFAULT 0, note TEXT DEFAULT '', created_at REAL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS premium_history(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, action TEXT, detail TEXT, at REAL
);
CREATE TABLE IF NOT EXISTS cvouch_products(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT, format TEXT DEFAULT '',
  UNIQUE(user_id, name)
);
CREATE TABLE IF NOT EXISTS guild_config(
  guild_id INTEGER PRIMARY KEY, prefix TEXT DEFAULT '', announce_channel INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS reports(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, kind TEXT, text TEXT, at REAL
);
CREATE TABLE IF NOT EXISTS afk(
  user_id INTEGER PRIMARY KEY, reason TEXT DEFAULT '', since REAL DEFAULT 0
);
"""

USER_COLUMNS = {
    "premium_until", "premium_lifetime", "secretmode", "footer_text", "footer_enabled",
    "color", "timezone", "lastfm", "paynote", "ltc_address", "c2i_rate", "i2c_rate",
    "upi_slots", "wallet_slots", "vouch_format", "vouch_msg", "exch_format", "exch_msg",
    "cvouch_format", "settings",
}


class Database:
    def __init__(self, data_dir: Path):
        data_dir.mkdir(parents=True, exist_ok=True)
        self.path = data_dir / "fery0zoon.db"
        self._lock = threading.Lock()
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        with self._lock:
            self.conn.executescript(SCHEMA)
            self.conn.commit()

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        with self._lock:
            cur = self.conn.execute(sql, params)
            self.conn.commit()
            return cur

    def query(self, sql: str, params: tuple = ()) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    def one(self, sql: str, params: tuple = ()) -> dict[str, Any] | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    # ---- users / config ----
    def user(self, user_id: int) -> dict[str, Any]:
        row = self.one("SELECT * FROM users WHERE user_id=?", (user_id,))
        if not row:
            self.execute(
                "INSERT OR IGNORE INTO users(user_id, created_at) VALUES(?,?)",
                (user_id, time.time()),
            )
            row = self.one("SELECT * FROM users WHERE user_id=?", (user_id,))
        return row or {"user_id": user_id}

    def set_user(self, user_id: int, **fields: Any) -> None:
        self.user(user_id)
        clean = {k: v for k, v in fields.items() if k in USER_COLUMNS}
        if not clean:
            return
        sets = ", ".join(f"{k}=?" for k in clean)
        self.execute(f"UPDATE users SET {sets} WHERE user_id=?", (*clean.values(), user_id))

    def user_json(self, user_id: int, column: str) -> dict:
        try:
            return json.loads(self.user(user_id).get(column) or "{}")
        except Exception:
            return {}

    def set_user_json(self, user_id: int, column: str, value: dict) -> None:
        self.set_user(user_id, **{column: json.dumps(value)})

    def is_premium(self, user_id: int) -> bool:
        u = self.user(user_id)
        return bool(u.get("premium_lifetime")) or float(u.get("premium_until") or 0) > time.time()

    def grant_premium(self, user_id: int, days: int = 30, lifetime: bool = False, detail: str = "") -> float:
        u = self.user(user_id)
        if lifetime:
            self.set_user(user_id, premium_lifetime=1)
            until = 0.0
        else:
            base = max(time.time(), float(u.get("premium_until") or 0))
            until = base + days * 86400
            self.set_user(user_id, premium_until=until)
        self.execute(
            "INSERT INTO premium_history(user_id,action,detail,at) VALUES(?,?,?,?)",
            (user_id, "grant", detail or (f"{days}d" if not lifetime else "lifetime"), time.time()),
        )
        return until

    def revoke_premium(self, user_id: int, detail: str = "") -> None:
        self.set_user(user_id, premium_until=0, premium_lifetime=0)
        self.execute(
            "INSERT INTO premium_history(user_id,action,detail,at) VALUES(?,?,?,?)",
            (user_id, "revoke", detail, time.time()),
        )

    def is_blacklisted(self, user_id: int) -> bool:
        return self.one("SELECT user_id FROM blacklist WHERE user_id=?", (user_id,)) is not None

    # ---- economy ----
    def eco(self, user_id: int) -> dict[str, Any]:
        row = self.one("SELECT * FROM economy WHERE user_id=?", (user_id,))
        if not row:
            self.execute("INSERT OR IGNORE INTO economy(user_id) VALUES(?)", (user_id,))
            row = self.one("SELECT * FROM economy WHERE user_id=?", (user_id,))
        return row or {"user_id": user_id, "wallet": 0, "bank": 0, "bank_capacity": 5000}

    def set_eco(self, user_id: int, **fields: Any) -> None:
        self.eco(user_id)
        allowed = {"wallet", "bank", "bank_capacity", "last_daily", "last_bonus",
                   "last_interest", "joinbonus", "stats", "juul"}
        clean = {k: v for k, v in fields.items() if k in allowed}
        if clean:
            sets = ", ".join(f"{k}=?" for k in clean)
            self.execute(f"UPDATE economy SET {sets} WHERE user_id=?", (*clean.values(), user_id))

    def add_coins(self, user_id: int, amount: int) -> int:
        e = self.eco(user_id)
        new = int(e["wallet"]) + int(amount)
        self.set_eco(user_id, wallet=new)
        return new

    def eco_stats(self, user_id: int) -> dict:
        try:
            return json.loads(self.eco(user_id).get("stats") or "{}")
        except Exception:
            return {}

    def bump_stat(self, user_id: int, key: str, amount: int = 1) -> dict:
        stats = self.eco_stats(user_id)
        stats[key] = int(stats.get(key, 0)) + amount
        self.set_eco(user_id, stats=json.dumps(stats))
        return stats

    # ---- guild config ----
    def guild_prefix(self, guild_id: int, default: str) -> str:
        row = self.one("SELECT prefix FROM guild_config WHERE guild_id=?", (guild_id,))
        return (row or {}).get("prefix") or default

    def set_guild_prefix(self, guild_id: int, prefix: str) -> None:
        self.execute(
            "INSERT INTO guild_config(guild_id,prefix) VALUES(?,?) "
            "ON CONFLICT(guild_id) DO UPDATE SET prefix=excluded.prefix",
            (guild_id, prefix),
        )
