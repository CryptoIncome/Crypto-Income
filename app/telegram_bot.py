import os, asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message
from app.feed import PAIRS, get_feed
from app.strategy import analyze

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
DEMO = os.getenv("DEMO_MODE", "true").lower() == "true"
dp = Dispatcher()
feed = get_feed(DEMO)

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "🟢 CRYPTO INCOME — OTC Signals\\n"
        "Режим: сигналы בלבד, без автоторговли.\\n"
        "Команды: /pairs, /signal, /history\\n"
        + ("⚠️ DEMO: синтетические данные, не котировки Pocket Option." if DEMO else "Источник данных требует проверки.")
    )

@dp.message(Command("pairs"))
async def pairs(message: Message):
    await message.answer("Доступные инструменты:\\n" + "\\n".join(PAIRS))

@dp.message(Command("signal"))
async def signal(message: Message):
    symbol = PAIRS[0]
    try:
        result = analyze(feed.candles(symbol))
        await message.answer(
            f"CRYPTO INCOME | {symbol}\\n"
            f"Сигнал: {result['side']}\\n"
            f"Оценка условий: {result['score']}/100\\n"
            f"Экспирация: 30 секунд\\n"
            f"{result['reason']}\\n"
            + ("DEMO DATA — не использовать для реальной торговли." if DEMO else "Проверьте источник котировок.")
        )
    except Exception as exc:
        await message.answer(f"Сигнал недоступен: {exc}")

@dp.message(Command("history"))
async def history(message: Message):
    await message.answer("История в стартовой версии не сохраняется между перезапусками. Веб-панель показывает текущую сессию.")

async def main():
    if not TOKEN:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN in .env")
    bot = Bot(TOKEN)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
