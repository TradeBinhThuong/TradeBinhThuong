import os
import time
import requests
from flask import Flask, request
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import asyncio
import threading

# ================== CẤU HÌNH ==================
BOT_TOKEN = "8248011569:AAE3M47eLa-en0DLtmsTcRncucE5POku-G4"
CHANNEL_ID = -1003274070592  # ID nhóm/kenh telegram (âm)
ADMIN_ID = 1700907984  # Telegram ID của bạn (để bot gửi log)
SEPAY_API_KEY = "NHTLQMEFW5TV6LBP4BERXMDIJ0YTFKQSNY3ZVR8LIPEGV4NDC90W1CADIEUKTR5J"
PRICE_REQUIRED = 1068000  # Giá 1.068.000đ
DURATION_DAYS = 30  # Thời hạn 30 ngày
# ==============================================

app = Flask(__name__)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Bộ nhớ tạm lưu user và hạn dùng
user_subscriptions = {}  # {user_id: expire_timestamp}


# =============== NHẬN WEBHOOK SEPAY ===============
@app.route('/sepay-webhook', methods=['POST'])
def sepay_webhook():
    data = request.get_json()
    print("🔔 Nhận webhook:", data)

    if not data or "description" not in data:
        return {"message": "invalid data"}, 400

    # Lấy user_id từ nội dung chuyển khoản
    description = data["description"]
    try:
        if "user:" in description:
            user_id = int(description.split("user:")[1])
        else:
            return {"message": "missing user_id"}, 400
    except Exception as e:
        print("❌ Không lấy được user_id:", e)
        return {"message": "invalid description"}, 400

    amount = float(data.get("amount", 0))
    if amount >= PRICE_REQUIRED:
        expire_time = time.time() + DURATION_DAYS * 24 * 3600
        user_subscriptions[user_id] = expire_time

        asyncio.run(add_user_to_channel(user_id))
        asyncio.run(bot.send_message(ADMIN_ID, f"✅ User {user_id} đã thanh toán {amount}đ — được thêm vào nhóm {CHANNEL_ID}."))
        asyncio.run(bot.send_message(user_id, f"🎉 Cảm ơn bạn đã thanh toán {amount}đ!\nBạn đã được thêm vào nhóm trong {DURATION_DAYS} ngày."))
    else:
        asyncio.run(bot.send_message(ADMIN_ID, f"⚠️ User {user_id} thanh toán {amount}đ (chưa đủ {PRICE_REQUIRED}đ)."))

    return {"message": "ok"}, 200


# =============== LỆNH /start ===============
@dp.message(Command("start"))
async def start(message: types.Message):
    text = (
        "👋 Xin chào!\n"
        f"Để tham gia nhóm, vui lòng chuyển khoản {PRICE_REQUIRED:,}đ với nội dung:\n\n"
        f"💳 *Nội dung:* `user:{message.from_user.id}`\n\n"
        "Sau khi thanh toán, bot sẽ tự động thêm bạn vào nhóm ✅"
    )
    await message.answer(text, parse_mode="Markdown")


# =============== HÀM THÊM VÀ KICK USER ===============
async def add_user_to_channel(user_id: int):
    try:
        await bot.unban_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        await bot.invite_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        print(f"✅ Đã thêm user {user_id} vào nhóm.")
    except Exception as e:
        print("❌ Lỗi khi thêm user:", e)


async def kick_expired_users():
    while True:
        now = time.time()
        expired = [uid for uid, exp in user_subscriptions.items() if exp < now]

        for user_id in expired:
            try:
                await bot.ban_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
                await bot.send_message(user_id, "⛔️ Gói của bạn đã hết hạn (30 ngày). Vui lòng thanh toán lại để tiếp tục.")
                del user_subscriptions[user_id]
                print(f"⛔️ Đã kick user {user_id} vì hết hạn.")
            except Exception as e:
                print("Lỗi khi kick user:", e)

        await asyncio.sleep(3600)  # Kiểm tra mỗi 1h


# =============== CHẠY SONG SONG ===============
def run_flask():
    app.run(host="0.0.0.0", port=8080)


async def main():
    threading.Thread(target=run_flask).start()
    asyncio.create_task(kick_expired_users())
    await dp.start_polling(bot)


if name == "__main__":
    asyncio.run(main())