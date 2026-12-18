=import asyncio
import logging
import random
import urllib.parse
import httpx
import os
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, Message, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, WebAppInfo
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# --- НАСТРОЙКИ ---
BOT_TOKEN = "9007748492:AAHdJVg--Z1HmN3aV8jidpimQlKoD8VQZ6Q"
WEATHER_API_KEY = "8c6cec524cbf2309357f5884348b64c5"
ADMIN_ID = 8199510946
SITE_URL = "https://kulievamir352-hue.github.io/PythonProject0909/"

try:
    with open("key.txt", "r", encoding="utf-8") as f:
        OPENROUTER_API_KEY = f.read().strip()
except:
    OPENROUTER_API_KEY = ""

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

captcha_data = {}

class Form(StatesGroup):
    waiting_for_captcha = State()
    waiting_for_city = State()
    waiting_for_ai = State()
    waiting_for_broadcast = State()
    waiting_for_game = State()

def add_user(user_id):
    if not os.path.exists("users.txt"):
        with open("users.txt", "w") as f:
            f.write(str(user_id) + "\n")
        return
    with open("users.txt", "r") as f:
        users = f.read().splitlines()
    if str(user_id) not in users:
        with open("users.txt", "a") as f:
            f.write(str(user_id) + "\n")

def get_users():
    if not os.path.exists("users.txt"):
        return []
    with open("users.txt", "r") as f:
        return f.read().splitlines()

def is_admin(user_id):
    return user_id == ADMIN_ID

def main_menu(user_id):
    kb = [
        [KeyboardButton(text="🌐 Открыть сайт", web_app=WebAppInfo(url=SITE_URL))],
        [KeyboardButton(text="ℹ️ Помощь")]
    ]
    if is_admin(user_id):
        kb.append([KeyboardButton(text="⚙️ Админка")])
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

# --- СТАРТ С КАПЧЕЙ ---
@dp.message(Command("start"))
async def start_message(message: Message, state: FSMContext):
    add_user(message.from_user.id)
    a = random.randint(1, 10)
    b = random.randint(1, 10)
    captcha_data[message.from_user.id] = a + b
    await message.answer(f"🤖 Привет! Это DEEPSEEK бот. Чтобы продолжить, реши пример:\n\nСколько будет {a} + {b}? Напиши только число.")
    await state.set_state(Form.waiting_for_captcha)

@dp.message(Form.waiting_for_captcha)
async def check_captcha(message: Message, state: FSMContext):
    user_id = message.from_user.id
    correct_answer = captcha_data.get(user_id)
    
    if not correct_answer:
        await message.answer("Напиши /start заново.")
        return

    try:
        user_answer = int(message.text)
    except ValueError:
        await message.answer("Нужно ввести число! Попробуй еще раз:")
        return
    
    if user_answer == correct_answer:
        await state.clear()
        del captcha_data[user_id]
        
        if os.path.exists("uspex.jpg"):
            try:
                await message.answer_photo(photo=FSInputFile("uspex.jpg"), caption="✅ Капча пройдена! Добро пожаловать в DEEPSEEK.")
            except:
                await message.answer("✅ Капча пройдена! Добро пожаловать в DEEPSEEK.")
        else:
            try:
                await message.answer_photo(photo="https://i.ibb.co/6PZqXqz/uspex.jpg", caption="✅ Капча пройдена! Добро пожаловать в DEEPSEEK.")
            except:
                await message.answer("✅ Капча пройдена! Добро пожаловать в DEEPSEEK.")
            
        await message.answer("Выбирай действие 👇", reply_markup=main_menu(user_id))
    else:
        await message.answer("❌ Неверно. Попробуй еще раз:")

# --- ОБРАБОТКА ДАННЫХ ОТ САЙТА (WebApp) ---
@dp.message(F.web_app_data)
async def web_app_data(message: Message):
    data_raw = message.web_app_data.data
    try:
        data = json.loads(data_raw)
        action = data.get("action")
    except:
        action = data_raw
        
    if action == "ai":
        await message.answer("Задай свой вопрос:")
        await dp.fsm.get_context(bot, message.chat.id, message.from_user.id).set_state(Form.waiting_for_ai)
    elif action == "weather":
        await message.answer("Напиши название города (на английском):")
        await dp.fsm.get_context(bot, message.chat.id, message.from_user.id).set_state(Form.waiting_for_city)
    elif action == "game":
        await message.answer("Я загадал число от 1 до 100. Напиши число или 'выход'.")
        await dp.fsm.get_context(bot, message.chat.id, message.from_user.id).set_state(Form.waiting_for_game)
    elif action == "admin":
        if is_admin(message.from_user.id):
            await admin_panel(message)
        else:
            await message.answer("У тебя нет доступа к админке.")
    elif action == "help":
        await help_message(message)
    else:
        await message.answer(f"Получено действие: {action}")

# --- ПОМОЩЬ ---
@dp.message(F.text == "ℹ️ Помощь")
async def help_message(message: Message):
    await message.answer("Я умею:\n1. Открывать сайт (Mini App) — там все кнопки.\n2. Отвечать на вопросы (ИИ).\n3. Показывать погоду.\n4. Играть в угадай число.")

# --- АДМИНКА ---
@dp.message(F.text == "⚙️ Админка")
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("У тебя нет доступа к админке.")
        return
        
    users = get_users()
    text = f"⚙️ **Админ-панель**\n\n👥 Всего пользователей: {len(users)}\n\nВыбери действие:"
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Сделать рассылку", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="📋 Список ID", callback_data="admin_list")]
    ])
    await message.answer(text, reply_markup=markup, parse_mode='Markdown')

@dp.callback_query(F.data == "admin_list")
async def admin_list(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    users = get_users()
    if not users:
        await call.message.edit_text("Список пуст.")
        return
    text = "📋 **Список пользователей:**\n\n" + "\n".join([f"`{u}`" for u in users])
    await call.message.edit_text(text, parse_mode='Markdown')

@dp.callback_query(F.data == "admin_broadcast")
async def admin_broadcast(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await call.message.edit_text("Напиши текст для рассылки:")
    await state.set_state(Form.waiting_for_broadcast)

@dp.message(Form.waiting_for_broadcast)
async def send_broadcast(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    users = get_users()
    success = 0
    for u in users:
        try:
            await bot.send_message(chat_id=int(u), text=message.text)
            success += 1
        except:
            pass
    await message.answer(f"✅ Рассылка завершена. Отправлено: {success} из {len(users)}.")

# --- ПОГОДА ---
@dp.message(Form.waiting_for_city)
async def get_weather(message: Message, state: FSMContext):
    city = message.text.strip()
    await state.clear()
    msg = await message.answer("⏳ Ищу города с таким названием...")
    
    try:
        async with httpx.AsyncClient() as client:
            geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(city)}&count=5&language=en&format=json"
            geo_resp = await client.get(geo_url, timeout=10.0)
            
            if geo_resp.status_code == 200:
                data = geo_resp.json()
                results = data.get("results", [])
                
                if not results:
                    await msg.edit_text("Город не найден. Попробуй другое название.")
                    return
                
                markup = InlineKeyboardMarkup(inline_keyboard=[])
                for res in results:
                    city_name = res.get("name", "Unknown")
                    country = res.get("country", "")
                    admin = res.get("admin1", "")
                    lat = res.get("latitude")
                    lon = res.get("longitude")
                    
                    display_text = f"{city_name}, {country}"
                    if admin and admin != city_name:
                        display_text = f"{city_name} ({admin}), {country}"
                    
                    callback_data = f"weather_{lat}_{lon}_{city_name}"
                    markup.inline_keyboard.append([InlineKeyboardButton(text=display_text, callback_data=callback_data)])
                
                await msg.edit_text("Выбери нужный город из списка:", reply_markup=markup)
            else:
                await msg.edit_text("Ошибка поиска города. Попробуй позже.")
    except Exception as e:
        await msg.edit_text(f"Ошибка: {e}")

@dp.callback_query(F.data.startswith("weather_"))
async def process_weather_choice(call: CallbackQuery):
    parts = call.data.split("_")
    lat = parts[1]
    lon = parts[2]
    city_name = parts[3]
    
    await call.answer("Загружаю точную погоду...")
    await call.message.edit_text(f"⏳ Запрашиваю данные с метеостанций для {city_name}...")
    
    try:
        async with httpx.AsyncClient() as client:
            weather_url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric&lang=ru"
            weather_resp = await client.get(weather_url, timeout=10.0)
            
            if weather_resp.status_code == 200:
                data = weather_resp.json()
                temp = data['main']['temp']
                feels_like = data['main']['feels_like']
                humidity = data['main']['humidity']
                pressure = data['main']['pressure']
                wind_speed = data['wind']['speed']
                desc = data['weather'][0]['description']
                
                pressure_mm = int(pressure * 0.75006)
                wind_kmh = round(wind_speed * 3.6, 1)
                
                text = (
                    f"🌤 **Точная погода в {city_name}**\n\n"
                    f"🌡 Температура: {temp}°C (ощущается как {feels_like}°C)\n"
                    f"☁️ Состояние: {desc.capitalize()}\n"
                    f"💧 Влажность: {humidity}%\n"
                    f"💨 Ветер: {wind_kmh} км/ч\n"
                    f"🎚 Давление: {pressure_mm} мм рт. ст."
                )
                await call.message.edit_text(text, parse_mode='Markdown')
            else:
                await call.message.edit_text(f"Ошибка API: {weather_resp.status_code}. Ключ еще не активирован.")
    except Exception as e:
        await call.message.edit_text(f"Ошибка получения погоды: {e}")

# --- ИИ ---
@dp.message(Form.waiting_for_ai)
async def handle_ai(message: Message, state: FSMContext):
    await state.clear()
    if not OPENROUTER_API_KEY:
        await message.answer("Ошибка: нет файла key.txt с ключом.")
        return

    await bot.send_chat_action(message.chat.id, 'typing')
    headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}", "Content-Type": "application/json"}
    data = {"model": "openrouter/free", "messages": [{"role": "user", "content": message.text}]}
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data, timeout=15.0)
            resp_data = response.json()
            
            if "choices" in resp_data:
                answer = resp_data["choices"][0]["message"]["content"]
                if len(answer) > 4000:
                    for i in range(0, len(answer), 4000):
                        await message.answer(answer[i:i+4000])
                else:
                    await message.answer(answer)
            else:
                await message.answer(f"Ошибка: {resp_data}")
    except Exception as e:
        await message.answer("Сервер перегружен.")
        print(f"[-] Ошибка ИИ: {e}")

# --- УГАДАЙ ЧИСЛО ---
@dp.message(Form.waiting_for_game)
async def game_guess(message: Message, state: FSMContext):
    if not message.text.isdigit():
        if message.text.lower() == "выход":
            await state.clear()
            await message.answer("Вышел из игры.", reply_markup=main_menu(message.from_user.id))
            return
        await message.answer("Введи число или 'выход'")
        return
        
    guess = int(message.text)
    data = await state.get_data()
    secret = data.get("secret", 50)
    attempts = data.get("attempts", 0) + 1
    await state.update_data(attempts=attempts)
    
    if guess < secret:
        await message.answer(f"📉 Больше! (Попытка: {attempts})")
    elif guess > secret:
        await message.answer(f"📈 Меньше! (Попытка: {attempts})")
    else:
        await message.answer(f"🎉 УГАДАЛ! Это было число {secret}.\nПопыток: {attempts}", reply_markup=main_menu(message.from_user.id))
        await state.clear()

@dp.message()
async def default_message(message: Message):
    await message.answer("Я тебя не понял. Напиши /start.")

# --- ВЕБ-СЕРВЕР ДЛЯ RENDER ---
class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running")

def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), SimpleHTTPRequestHandler)
    print(f"[*] Веб-сервер запущен на порту {port}")
    server.serve_forever()

async def main():
    logging.basicConfig(level=logging.INFO)
    print("[*] Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    threading.Thread(target=run_web_server, daemon=True).start()
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")
