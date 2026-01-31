import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
import sqlite3
from datetime import datetime


TOKEN = "8418534164:AAHMc6-vhY6qFdIgG1v973xzgYl7F4KbSqY"
ADMIN_ID = 5163813990

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())

conn = sqlite3.connect("leads.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_user_id INTEGER,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    created_at TEXT NOT NULL
)
""")
conn.commit()

class Form(StatesGroup):
    name = State()
    phone = State()

def is_valid_phone(phone: str) -> bool:
    return phone.startswith("+") and phone[1:].isdigit() and len(phone) >= 11


kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Услуги")],
        [KeyboardButton(text="Контакты")],
        [KeyboardButton(text="Цена")],
        [KeyboardButton(text="Оставить заявку")],
        [KeyboardButton(text="Последние заявки")],
         [KeyboardButton(text="Отмена")]



    ],
    resize_keyboard=True
)

@dp.message(CommandStart())
async def start(message: types.Message):
    await message.answer(
        "Добро пожаловать! Выберите пункт меню:",
        reply_markup=kb
    )

@dp.message(F.text == "Услуги")
async def services(message: types.Message):
    await message.answer("Мы делаем Telegram-ботов")

@dp.message(F.text == "Контакты")
async def contacts(message: types.Message):
    await message.answer("Почта: example@mail.com")

@dp.message(F.text == "Цена")
async def price(message: types.Message):
    await message.answer("Стоимость от 10 000 ₽")

@dp.message(F.text == "Оставить заявку")
async def start_form(message: types.Message, state: FSMContext):
    await message.answer("Как вас зовут?")
    await state.set_state(Form.name)

@dp.message(F.text == "Отмена")
async def cancel(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Действие отменено. Выберите пункт меню:",
        reply_markup=kb
    )

@dp.message(Form.name)
async def get_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Введите номер телефона:")
    await state.set_state(Form.phone)

@dp.message(Form.phone)
async def get_phone(message: types.Message, state: FSMContext):
    phone = message.text.strip()

    if not is_valid_phone(phone):
        await message.answer("Введите номер в формате +79998887766 или нажмите «Отмена»")
        return

    data = await state.get_data()
    name = data["name"]

    # сохраняем в SQLite
    cur.execute(
        "INSERT INTO leads (tg_user_id, name, phone, created_at) VALUES (?, ?, ?, ?)",
        (message.from_user.id, name, phone, datetime.now().isoformat(timespec="seconds"))
    )
    conn.commit()

    # отправляем админу
    text = (
        "📩 Новая заявка\n"
        f"Имя: {name}\n"
        f"Телефон: {phone}"
    )
    await bot.send_message(ADMIN_ID, text)

    # отвечаем пользователю и выходим из состояния
    await message.answer("Спасибо! Ваша заявка отправлена.")
    await state.clear()


@dp.message(F.text == "Последние заявки")
async def last_leads(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.answer("Нет доступа.")
        return

    await state.clear()  # важно: если бот ждал телефон, выходим из Form.phone

    cur.execute("SELECT name, phone, created_at FROM leads ORDER BY id DESC LIMIT 5")
    rows = cur.fetchall()

    if not rows:
        await message.answer("Пока заявок нет.")
        return

    text = "📋 Последние 5 заявок:\n"
    for name, phone, created_at in rows:
        text += f"\n• {created_at} — {name} — {phone}"

    await message.answer(text)


   
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

