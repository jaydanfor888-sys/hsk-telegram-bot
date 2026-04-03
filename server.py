import os
import json
import logging
import asyncio
from datetime import datetime
from dotenv import load_dotenv

from aiohttp import web
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import database

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("No BOT_TOKEN provided in .env file")

# Setup logging
logging.basicConfig(level=logging.INFO)

# Initializations
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler()

# NGROK HTTPS URL (User will configure this later)
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://your-ngrok-url.ngrok-free.app")
if not WEBAPP_URL.endswith("index.html"):
    WEBAPP_URL = WEBAPP_URL.rstrip("/") + "/index.html"
    
BASE_URL = WEBAPP_URL.replace("/index.html", "")
WEBHOOK_PATH = "/webhook"
WEBHOOK_URL = f"{BASE_URL}{WEBHOOK_PATH}"

# Load course data safely
COURSE_DATA = {}
def load_data():
    global COURSE_DATA
    if os.path.exists("course_data.json"):
        with open("course_data.json", "r", encoding="utf-8") as f:
            COURSE_DATA = json.load(f)

# --- BOT HANDLERS ---

@dp.message(CommandStart())
async def command_start_handler(message: Message):
    user_id = message.from_user.id
    database.init_db()
    is_new = database.add_user(user_id)
    
    markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🎓 Открыть Mini App (Курс & Настройки)", 
                             web_app=WebAppInfo(url=WEBAPP_URL))
    ]])
    
    if is_new:
        await message.answer("👋 Привет! Добро пожаловать интенсив HSK 2 ➡️ 4!\n\n"
                             "Мы используем Telegram Mini App. Нажми кнопку ниже, чтобы открыть свои карточки Anki и "
                             "настроить удобное время получения оповещений.", reply_markup=markup)
    else:
        user = database.get_user(user_id)
        await message.answer(f"С возвращением! Ты на Дне {user['current_day']} из 35.\n"
                             "Открой приложение для продолжения:", reply_markup=markup)

# --- SCHEDULER: RUNS EVERY MINUTE ---
async def tick_scheduler():
    load_data() # Reload data in case it was generated
    now = datetime.now()
    current_time_str = now.strftime("%H:%M")
    
    users = database.get_all_users()
    for user in users:
        user_id = user['user_id']
        day = str(user['current_day'])
        
        if day not in COURSE_DATA:
            continue
            
        stage_to_send = None
        if user['morning_time'] == current_time_str:
            stage_to_send = "morning"
        elif user['day_time'] == current_time_str:
            stage_to_send = "day"
        elif user['evening_time'] == current_time_str:
            stage_to_send = "evening"
            
        if stage_to_send and stage_to_send in COURSE_DATA[day]:
            msg = COURSE_DATA[day][stage_to_send]
            if isinstance(msg, dict):
                # if msg structure has separate text, though we expect text
                text_to_send = msg.get("text", "...")
            else:
                text_to_send = msg
                
            try:
                await bot.send_message(chat_id=user_id, text=text_to_send, parse_mode="Markdown")
            except Exception as e:
                logging.error(f"Failed sending scheduled to {user_id}: {e}")
            
            # Increment day after evening msg
            if stage_to_send == "evening":
                database.increment_user_day(user_id)

# --- AIOHTTP WEB SERVER (API + STATIC WEBAPP) ---
routes = web.RouteTableDef()

@routes.get('/api/user')
async def api_get_user(request):
    user_id = request.query.get("user_id")
    if not user_id: return web.json_response({"error": "No user_id"}, status=400)
    user = database.get_user(user_id)
    if not user: return web.json_response({"error": "User not found"}, status=404)
    return web.json_response(user)

@routes.get('/api/flashcards')
async def api_get_flashcards(request):
    day = request.query.get("day")
    load_data()
    if not day or day not in COURSE_DATA:
        return web.json_response([])
    return web.json_response(COURSE_DATA.get(day, {}).get("words", []))

@routes.post('/api/settings')
async def api_post_settings(request):
    data = await request.json()
    user_id = data.get("user_id")
    morn = data.get("morning_time")
    day = data.get("day_time")
    eve = data.get("evening_time")
    if user_id and morn and day and eve:
        database.update_user_times(user_id, morn, day, eve)
        return web.json_response({"status": "ok"})
    return web.json_response({"error": "Invalid data"}, status=400)

# --- MAIN LOOP (WEBHOOK & AIOHTTP SERVER) ---
async def main():
    database.init_db()
    load_data()
    
    scheduler.add_job(tick_scheduler, "cron", minute="*")
    scheduler.start()
    
    app = web.Application()
    app.add_routes(routes)
    app.router.add_static('/', './webapp', name='webapp')
    
    # Configure aiogram webhook handler
    webhook_requests_handler = SimpleRequestHandler(dispatcher=dp, bot=bot)
    webhook_requests_handler.register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)
    
    # Set the webhook URL in Telegram
    try:
        await bot.set_webhook(url=WEBHOOK_URL)
        logging.info(f"Webhook set to {WEBHOOK_URL}")
    except Exception as e:
        logging.error(f"Failed to set webhook: {e}")
    
    runner = web.AppRunner(app)
    await runner.setup()
    
    port = int(os.environ.get("PORT", 8000))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    
    print(f"Bot Webhook and Web Server are running on port {port}...")
    
    # Keep the server running
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
