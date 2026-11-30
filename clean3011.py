"""30.11.2026 (Тетяна): видалити в адмінів повідомлення «Агента оновлено» зі старими посиланнями (test/hochu/site/cons/jan).
Шукає до 12 повідомлень перед закріпом links3011: пересилає кожне собі ж (без звуку), читає текст, одразу видаляє копію;
якщо це «Агента оновлено» з посиланнями, видаляє оригінал. flag clean3011."""
import logging

import config as C
import db

log = logging.getLogger("clean3011")


async def job(ctx):
    if db.flag_get("clean3011") == "1":
        return
    db.flag_set("clean3011", "1")
    for a in C.ADMIN_IDS:
        try:
            ch = await ctx.bot.get_chat(a)
            pin = ch.pinned_message.message_id if ch.pinned_message else None
            if not pin:
                continue
            for mid in range(pin - 1, max(pin - 13, 0), -1):
                try:
                    f = await ctx.bot.forward_message(a, a, mid, disable_notification=True)
                except Exception:
                    continue
                txt = f.text or f.caption or ""
                try:
                    await ctx.bot.delete_message(a, f.message_id)
                except Exception:
                    pass
                if txt.startswith("🔄 Агента оновлено") and "start=jan" in txt:
                    await ctx.bot.delete_message(a, mid)
                    log.info("clean3011 %s: видалено %s", a, mid)
        except Exception as e:
            log.warning("clean3011 %s: %s", a, e)
