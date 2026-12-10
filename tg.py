"""Tiny Telethon client for this account. Session string lives in .env (gitignored).

  py tg.py login                 one-time: prompts phone/code/2FA in YOUR terminal
  py tg.py dialogs [n]           list chats (id, unread, name, last message)
  py tg.py read <chat> [n]       last n messages (chat = id, @username, or exact title)
  py tg.py search <text> [n]     search your own chats
  py tg.py send <chat> <text> --yes   send; without --yes it only prints the draft

shortcut: no pagination and no media download, add when a task actually needs them.
"""

import asyncio
import pathlib
import sys

from telethon import TelegramClient
from telethon.sessions import StringSession

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows console chokes on Devanagari

ENV = pathlib.Path(__file__).with_name(".env")


def _env() -> dict:
    d = {}
    if ENV.exists():
        for line in ENV.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                d[k.strip()] = v.strip()
    return d


def _save_env(**kv):
    d = _env() | {k: str(v) for k, v in kv.items()}
    ENV.write_text("\n".join(f"{k}={v}" for k, v in d.items()) + "\n", encoding="utf-8")


def _phone(s: str) -> str:
    p = "".join(ch for ch in s.strip() if ch.isdigit() or ch == "+")
    if not p.startswith("+") or len(p) < 11:
        raise SystemExit(f"{s!r} needs a country code, e.g. +919962212128")
    return p


def _client(e: dict) -> TelegramClient:
    return TelegramClient(StringSession(e["TG_SESSION"]), int(e["TG_API_ID"]), e["TG_API_HASH"])


async def _entity(c, s: str):
    if s.lstrip("-").isdigit():
        return await c.get_entity(int(s))
    if s.startswith("@"):
        return await c.get_entity(s)
    async for d in c.iter_dialogs():
        if d.name.lower() == s.lower():
            return d.entity
    raise SystemExit(f"no chat named {s!r} — run `py tg.py dialogs` for exact titles")


def _line(m) -> str:
    txt = " ".join((m.message or "").split())
    if not txt and m.media:
        txt = f"[{type(m.media).__name__}]"
    if getattr(m, "post", False):
        who = "channel"
    else:
        who = getattr(m.sender, "username", None) or getattr(m.sender, "first_name", None) or m.sender_id
    return f"{m.date:%Y-%m-%d %H:%M}  {who}: {txt[:200]}"


async def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "dialogs"
    arg = lambda i, d=None: sys.argv[i] if len(sys.argv) > i else d

    if cmd == "login":
        e = _env()
        api_id = e.get("TG_API_ID") or input("api_id from my.telegram.org: ")
        api_hash = e.get("TG_API_HASH") or input("api_hash: ")
        c = TelegramClient(StringSession(), int(api_id), api_hash)
        await c.start(phone=_phone(input("phone with country code (e.g. +919962212128): ")))
        me = await c.get_me()
        _save_env(TG_API_ID=api_id, TG_API_HASH=api_hash, TG_SESSION=c.session.save())
        await c.disconnect()
        print(f"logged in as {me.first_name} (@{me.username}) — session saved to .env")
        return

    e = _env()
    if "TG_SESSION" not in e:
        raise SystemExit("no session yet — run `py tg.py login` first")

    async with _client(e) as c:
        if cmd == "dialogs":
            async for d in c.iter_dialogs(limit=int(arg(2, 25))):
                last = " ".join((d.message.message or "").split())[:80] if d.message else ""
                print(f"{d.id:>14}  unread={d.unread_count:<6} {d.name}  |  {last}")
        elif cmd == "read":
            ent = await _entity(c, arg(2))
            for m in reversed(await c.get_messages(ent, limit=int(arg(3, 20)))):
                print(_line(m))
        elif cmd == "search":
            n = int(arg(3, 20))
            async for m in c.iter_messages(None, search=arg(2), limit=n):
                print(f"{m.chat_id if hasattr(m, 'chat_id') else ''}  {_line(m)}")
        elif cmd == "send":
            ent, text = await _entity(c, arg(2)), arg(3)
            if "--yes" not in sys.argv:
                print(f"DRAFT to {arg(2)} (add --yes to send):\n{text}")
                return
            await c.send_message(ent, text)
            print(f"sent {len(text)} chars to {arg(2)}")
        else:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    asyncio.run(main())
