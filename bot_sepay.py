from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
import asyncio
import json
import os

# --- Cấu hình ---
BOT_TOKEN = "8248011569:AAE3M47eLa-en0DLtmsTcRncucE5POku-G4"
CHANNEL_ID = "@your_channel"  # hoặc ID nhóm
WEBHOOK_PATH = "/webhook"
WEBAPP_HOST = "0.0.0.0"
WEBAPP_PORT = 8080

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# /start kiểm tra bot
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer("✅ Bot SePay hoạt động!")

# Hàm xử lý webhook từ SePay
async def handle_sepay(request: web.Request):
    try:
        data = await request.json()
        print("📩 Webhook SePay:", json.dumps(data, indent=2, ensure_ascii=False))

        # Kiểm tra có tiền vào
        amount = data.get("amount_in", 0)
        desc = data.get("content", "").upper()

        # Tùy chỉnh điều kiện kích hoạt
        if amount >= 50000 and "THANH TOAN" in desc:
            invite = await bot.create_chat_invite_link(CHANNEL_ID, member_limit=1)
            print("🔗 Link mời:", invite.invite_link)

            # Gửi thông báo cho admin hoặc nhóm log
            await bot.send_message(
                chat_id=YOUR_ADMIN_CHAT_ID,  # Thay bằng ID Telegram admin
                text=f"💰 Nhận {amount}₫\n📝 Nội dung: {desc}\n🔗 Link: {invite.invite_link}"
            )
        return web.Response(text="OK")

    except Exception as e:
        print("❌ Lỗi webhook:", e)
        return web.Response(text="ERROR")

# Chạy server webhook
async def main():
    app = web.Application()
    app.router.add_post(WEBHOOK_PATH, handle_sepay)

    setup_application(app, dp, bot=bot)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, WEBAPP_HOST, WEBAPP_PORT)
    await site.start()
    print(f"🚀 Webhook chạy tại http://{WEBAPP_HOST}:{WEBAPP_PORT}{WEBHOOK_PATH}")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())