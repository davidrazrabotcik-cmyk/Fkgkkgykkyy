"""
Telegram Bot для технической поддержки канала DexterLogovo
@author DexterLogovo Support Team
"""

import asyncio
import logging
import json
import os
from datetime import datetime
from typing import Optional, Dict, Any

from aiogram import Bot, Dispatcher, Router, F, types
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message, CallbackQuery, InlineQuery, InlineQueryResultArticle,
    InputTextMessageContent, InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, WebAppInfo
)
from aiogram.utils.markdown import hbold, hlink, hcode
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramBadRequest

# Конфигурация
BOT_TOKEN = "8746439316:AAEKomCT9xMDcmXizgdcPk6AAHCejKT6-Yo"
ADMIN_ID = 7694543415
CHANNEL_URL = "https://t.me/DexterLogovo"
CHANNEL_NAME = "@DexterLogovo"

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('bot.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# Инициализация бота
bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher()
router = Router()

# Хранилище данных пользователей и тикетов
DATA_FILE = "bot_data.json"

# Загрузка данных
def load_data() -> Dict[str, Any]:
    """Загружает данные из файла"""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Ошибка загрузки данных: {e}")
    return {"users": {}, "tickets": {}, "stats": {"total_tickets": 0, "resolved_tickets": 0}}

# Сохранение данных
def save_data(data: Dict[str, Any]):
    """Сохраняет данные в файл"""
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Ошибка сохранения данных: {e}")

# Глобальные данные
bot_data = load_data()

# Функции для работы с пользователями
def get_or_create_user(user_id: int, username: str = None, first_name: str = None) -> Dict:
    """Получает или создает профиль пользователя"""
    user_id_str = str(user_id)
    if user_id_str not in bot_data["users"]:
        bot_data["users"][user_id_str] = {
            "user_id": user_id,
            "username": username or "Unknown",
            "first_name": first_name or "Пользователь",
            "registration_date": datetime.now().isoformat(),
            "tickets_count": 0,
            "is_banned": False,
            "warnings": 0
        }
        save_data(bot_data)
    return bot_data["users"][user_id_str]

def update_user(user_id: int, **kwargs):
    """Обновляет данные пользователя"""
    user_id_str = str(user_id)
    if user_id_str in bot_data["users"]:
        bot_data["users"][user_id_str].update(kwargs)
        save_data(bot_data)

# Клавиатуры
def get_main_keyboard(is_admin: bool = False) -> ReplyKeyboardMarkup:
    """Главная клавиатура"""
    keyboard = [
        [KeyboardButton(text="📋 Профиль"), KeyboardButton(text="💬 Написать в поддержку")],
        [KeyboardButton(text="ℹ️ Информация"), KeyboardButton(text="📢 Наш канал")],
    ]
    if is_admin:
        keyboard.append([KeyboardButton(text="🔐 Админ-панель")])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_admin_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура администратора"""
    keyboard = [
        [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="👥 Пользователи")],
        [KeyboardButton(text="📝 Открытые тикеты"), KeyboardButton(text="📤 Рассылка")],
        [KeyboardButton(text="🔙 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с кнопкой отмены"""
    keyboard = [[KeyboardButton(text="❌ Отмена")]]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_support_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура в режиме поддержки"""
    keyboard = [
        [KeyboardButton(text="✅ Завершить диалог")],
        [KeyboardButton(text="🔙 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_inline_channel_button() -> InlineKeyboardMarkup:
    """Inline кнопка для перехода на канал"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Перейти на канал", url=CHANNEL_URL)]
    ])

def get_profile_inline_keyboard(user_id: int) -> InlineKeyboardMarkup:
    """Inline клавиатура для профиля"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📊 Мои тикеты", callback_data=f"my_tickets_{user_id}"),
            InlineKeyboardButton(text="🔄 Обновить", callback_data=f"refresh_profile_{user_id}")
        ]
    ])

# Состояния пользователей (в памяти)
user_states: Dict[int, str] = {}  # user_id -> state
active_support_chats: Dict[int, int] = {}  # admin_id -> user_id (для ответов)

# Хендлеры
@router.message(CommandStart())
async def cmd_start(message: Message):
    """Обработка команды /start"""
    user = message.from_user
    user_data = get_or_create_user(user.id, user.username, user.first_name)
    
    if user_data.get("is_banned", False):
        await message.answer("⛔ Вы заблокированы в боте!")
        return
    
    is_admin = user.id == ADMIN_ID
    
    welcome_text = f"""
🦁 <b>Добро пожаловать в DexterLogovo Support!</b>

Привет, {hbold(user.first_name)}! 👋

Это официальный бот технической поддержки канала {hlink("DexterLogovo", CHANNEL_URL)}.

<b>Что я умею:</b>
• 📋 Профиль - Просмотр вашей статистики
• 💬 Поддержка - Задать вопрос администрации
• ℹ️ Информация - Полезная информация
• 📢 Канал - Ссылка на наш канал

<i>Используйте кнопки меню для навигации или inline-режим: @LogovoDexteraSupportBot ваш вопрос</i>
"""
    
    await message.answer(
        welcome_text,
        reply_markup=get_main_keyboard(is_admin),
        disable_web_page_preview=True
    )
    logger.info(f"Пользователь {user.id} ({user.username}) запустил бота")

@router.message(F.text == "📋 Профиль")
async def show_profile(message: Message):
    """Показать профиль пользователя"""
    user = message.from_user
    user_data = get_or_create_user(user.id, user.username, user.first_name)
    
    reg_date = datetime.fromisoformat(user_data.get("registration_date", datetime.now().isoformat()))
    days_since_reg = (datetime.now() - reg_date).days
    
    status = "👤 Пользователь"
    if user.id == ADMIN_ID:
        status = "👑 Главный администратор"
    elif user_data.get("is_banned", False):
        status = "⛔ Заблокирован"
    
    profile_text = f"""
╔════════════════════════╗
║     📋 ВАШ ПРОФИЛЬ     ║
╚════════════════════════╝

<b>👤 Информация:</b>
├ ID: <code>{user.id}</code>
├ Username: @{user.username or 'не указан'}
├ Имя: {hbold(user.first_name)}
└ Статус: {status}

<b>📊 Статистика:</b>
├ Тикетов создано: {hbold(user_data.get('tickets_count', 0))}
├ Дней в боте: {hbold(days_since_reg)}
└ Предупреждений: {hbold(user_data.get('warnings', 0))}

<b>📅 Регистрация:</b>
└ {reg_date.strftime('%d.%m.%Y в %H:%M')}
"""
    
    await message.answer(
        profile_text,
        reply_markup=get_profile_inline_keyboard(user.id)
    )

@router.message(F.text == "ℹ️ Информация")
async def show_info(message: Message):
    """Показать информацию о боте и канале"""
    info_text = f"""
╔════════════════════════╗
║   ℹ️ ИНФОРМАЦИЯ О БОТЕ  ║
╚════════════════════════╝

🦁 <b>DexterLogovo Support Bot</b>
Версия: 2.0

<b>📌 О канале:</b>
DexterLogovo - это канал с качественным контентом. Подписывайтесь!

<b>🤖 Возможности бота:</b>
• Быстрая связь с поддержкой
• Система тикетов
• Inline-режим для отправки сообщений
• Профиль пользователя

<b>📱 Как связаться с поддержкой?</b>
1. Нажмите "💬 Написать в поддержку"
2. Напишите свой вопрос
3. Ожидайте ответа админа

<i>💡 Совет: Вы можете использовать inline-режим!
Просто напишите: @LogovoDexteraSupportBot ваш вопрос</i>

<b>🔗 Ссылки:</b>
• Канал: {hlink("DexterLogovo", CHANNEL_URL)}
• Поддержка: Этот бот
"""
    
    await message.answer(
        info_text,
        reply_markup=get_inline_channel_button(),
        disable_web_page_preview=True
    )

@router.message(F.text == "📢 Наш канал")
async def show_channel(message: Message):
    """Показать ссылку на канал"""
    channel_text = f"""
╔════════════════════════╗
║    📢 НАШ КАНАЛ        ║
╚════════════════════════╝

🦁 <b>DexterLogovo</b>

Подписывайтесь на наш Telegram-канал!

Здесь вы найдёте:
• Интересный контент
• Полезные материалы  
• Обновления и новости
• И многое другое!

👉 {hlink("Подписаться на канал", CHANNEL_URL)}
"""
    
    await message.answer(
        channel_text,
        reply_markup=get_inline_channel_button(),
        disable_web_page_preview=True
    )

@router.message(F.text == "💬 Написать в поддержку")
async def start_support(message: Message):
    """Начало диалога с поддержкой"""
    user = message.from_user
    user_data = get_or_create_user(user.id, user.username, user.first_name)
    
    if user_data.get("is_banned", False):
        await message.answer("⛔ Вы заблокированы в боте!")
        return
    
    user_states[user.id] = "support_chat"
    
    support_text = """
╔════════════════════════╗
║  💬 РЕЖИМ ПОДДЕРЖКИ     ║
╚════════════════════════╝

Теперь вы можете написать ваш вопрос, и он будет отправлен администрации.

<i>Напишите ваше сообщение ниже. Админ ответит вам в ближайшее время.</i>

⚠️ <b>Правила:</b>
• Пишите по делу
• Не спамьте
• Уважайте администрацию
"""
    
    await message.answer(
        support_text,
        reply_markup=get_cancel_keyboard()
    )

@router.message(F.text == "❌ Отмена")
async def cancel_action(message: Message):
    """Отмена текущего действия"""
    user = message.from_user
    user_states.pop(user.id, None)
    is_admin = user.id == ADMIN_ID
    
    await message.answer(
        "❌ Действие отменено. Возвращаюсь в главное меню.",
        reply_markup=get_main_keyboard(is_admin)
    )

@router.message(F.text == "🔙 Главное меню")
async def back_to_main(message: Message):
    """Возврат в главное меню"""
    user = message.from_user
    user_states.pop(user.id, None)
    is_admin = user.id == ADMIN_ID
    
    await message.answer(
        "🏠 Главное меню",
        reply_markup=get_main_keyboard(is_admin)
    )

# Обработка сообщений в режиме поддержки
@router.message()
async def handle_message(message: Message):
    """Обработка всех сообщений"""
    user = message.from_user
    user_data = get_or_create_user(user.id, user.username, user.first_name)
    
    # Проверка на бан
    if user_data.get("is_banned", False) and user.id != ADMIN_ID:
        await message.answer("⛔ Вы заблокированы в боте!")
        return
    
    # Если пользователь в режиме поддержки
    if user_states.get(user.id) == "support_chat":
        # Создаем тикет
        ticket_id = f"ticket_{user.id}_{datetime.now().timestamp()}"
        
        if "tickets" not in bot_data:
            bot_data["tickets"] = {}
        
        bot_data["tickets"][ticket_id] = {
            "user_id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "message": message.text,
            "timestamp": datetime.now().isoformat(),
            "status": "open",
            "replies": []
        }
        bot_data["stats"]["total_tickets"] = bot_data["stats"].get("total_tickets", 0) + 1
        update_user(user.id, tickets_count=user_data.get("tickets_count", 0) + 1)
        save_data(bot_data)
        
        # Отправляем админу
        admin_message = f"""
╔════════════════════════╗
║  📨 НОВОЕ СООБЩЕНИЕ     ║
╚════════════════════════╝

<b>👤 От:</b> {hbold(user.first_name)}
<b>├ Username:</b> @{user.username or 'нет'}
<b>└ ID:</b> <code>{user.id}</code>

<b>💬 Сообщение:</b>
{message.text}

<b>📅 Время:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}

<i>Ответьте на это сообщение (Reply) для ответа пользователю</i>
"""
        
        try:
            await bot.send_message(
                ADMIN_ID,
                admin_message,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [
                        InlineKeyboardButton(text="📝 Ответить", callback_data=f"reply_{user.id}"),
                        InlineKeyboardButton(text="⛔ Бан", callback_data=f"ban_{user.id}")
                    ]
                ])
            )
            
            await message.answer(
                "✅ Ваше сообщение отправлено администрации!\n\n"
                "Ожидайте ответа. Вы можете продолжить писать сообщения.\n\n"
                "<i>Нажмите '✅ Завершить диалог' когда закончите.</i>",
                reply_markup=get_support_keyboard()
            )
            
            logger.info(f"Тикет от пользователя {user.id}: {message.text[:50]}...")
            
        except Exception as e:
            logger.error(f"Ошибка отправки админу: {e}")
            await message.answer("❌ Произошла ошибка. Попробуйте позже.")
    
    # Если это админ и не в режиме поддержки
    elif user.id == ADMIN_ID and user_states.get(user.id) != "support_chat":
        # Проверяем, является ли это ответом на сообщение
        if message.reply_to_message:
            # Ищем ID пользователя в тексте replied сообщения
            replied_text = message.reply_to_message.text or message.reply_to_message.caption or ""
            
            # Ищем ID в тексте
            target_user_id = None
            for line in replied_text.split('\n'):
                if 'ID:' in line or '└ ID:' in line:
                    try:
                        # Извлекаем ID
                        id_part = line.split('ID:')[-1].strip()
                        # Убираем HTML теги если есть
                        id_part = id_part.replace('<code>', '').replace('</code>', '').strip()
                        target_user_id = int(id_part)
                        break
                    except:
                        continue
            
            if target_user_id:
                try:
                    target_user_data = get_or_create_user(target_user_id)
                    
                    user_message = f"""
╔════════════════════════╗
║  📬 ОТВЕТ АДМИНА        ║
╚════════════════════════╝

<b>💬 Ответ:</b>
{message.text}

<b>📅 Время:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}

<i>Вы можете продолжить диалог или нажать '✅ Завершить диалог'</i>
"""
                    
                    await bot.send_message(target_user_id, user_message)
                    await message.answer(f"✅ Ответ отправлен пользователю {target_user_id}")
                    logger.info(f"Админ ответил пользователю {target_user_id}")
                    
                except Exception as e:
                    logger.error(f"Ошибка отправки ответа: {e}")
                    await message.answer(f"❌ Не удалось отправить ответ: {e}")
    
    # Если админ пишет обычное сообщение (не reply)
    elif user.id == ADMIN_ID:
        await message.answer(
            "💡 Для ответа пользователю используйте Reply (ответ) на его сообщение.\n\n"
            "Или используйте кнопки меню для навигации.",
            reply_markup=get_main_keyboard(True)
        )

@router.message(F.text == "✅ Завершить диалог")
async def end_support_chat(message: Message):
    """Завершение диалога поддержки"""
    user = message.from_user
    user_states.pop(user.id, None)
    is_admin = user.id == ADMIN_ID
    
    await message.answer(
        "✅ Диалог завершён. Спасибо за обращение!\n\n"
        "Если у вас появятся новые вопросы, вы всегда можете написать нам снова.",
        reply_markup=get_main_keyboard(is_admin)
    )

# Inline-режим
@router.inline_query()
async def inline_query_handler(inline_query: InlineQuery):
    """Обработка inline-запросов"""
    query = inline_query.query.strip()
    user = inline_query.from_user
    
    if not query:
        # Если запрос пустой, показываем подсказку
        results = [
            InlineQueryResultArticle(
                id="help",
                title="💬 Написать в поддержку",
                description="Введите ваш вопрос после @LogovoDexteraSupportBot",
                input_message_content=InputTextMessageContent(
                    message_text="Выберите действие:",
                ),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="💬 Написать в поддержку", callback_data="inline_support")]
                ])
            )
        ]
    else:
        # Если есть текст, создаем сообщение для отправки
        results = [
            InlineQueryResultArticle(
                id="send_support",
                title=f"📨 Отправить: {query[:30]}{'...' if len(query) > 30 else ''}",
                description="Нажмите для отправки в поддержку DexterLogovo",
                input_message_content=InputTextMessageContent(
                    message_text=f"""
╔════════════════════════╗
║  📨 СООБЩЕНИЕ В ПОДДЕРЖКУ ║
╚════════════════════════╝

<b>👤 От:</b> {hbold(user.first_name)}
<b>├ Username:</b> @{user.username or 'нет'}
<b>└ ID:</b> <code>{user.id}</code>

<b>💬 Сообщение:</b>
{query}

<b>📅 Время:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}
""",
                    parse_mode=ParseMode.HTML
                ),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [
                        InlineKeyboardButton(text="📝 Ответить", callback_data=f"reply_{user.id}"),
                        InlineKeyboardButton(text="⛔ Бан", callback_data=f"ban_{user.id}")
                    ]
                ])
            )
        ]
    
    try:
        await inline_query.answer(results, cache_time=1)
    except Exception as e:
        logger.error(f"Ошибка inline-запроса: {e}")

# Callback handlers
@router.callback_query(F.data.startswith("reply_"))
async def callback_reply(callback: CallbackQuery):
    """Обработка кнопки ответа"""
    user_id = int(callback.data.split("_")[1])
    
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Только админ может отвечать!", show_alert=True)
        return
    
    await callback.message.answer(
        f"📝 Напишите ответ для пользователя {user_id}:\n\n"
        f"<i>Или используйте Reply на любое сообщение пользователя</i>",
        reply_markup=get_cancel_keyboard()
    )
    user_states[callback.from_user.id] = f"replying_{user_id}"
    await callback.answer()

@router.callback_query(F.data.startswith("ban_"))
async def callback_ban(callback: CallbackQuery):
    """Обработка бана пользователя"""
    user_id = int(callback.data.split("_")[1])
    
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Только админ может банить!", show_alert=True)
        return
    
    update_user(user_id, is_banned=True)
    
    try:
        await bot.send_message(user_id, "⛔ Вы были заблокированы в боте!")
    except:
        pass
    
    await callback.message.edit_text(
        callback.message.text + "\n\n⛔ <b>ПОЛЬЗОВАТЕЛЬ ЗАБЛОКИРОВАН</b>"
    )
    await callback.answer("✅ Пользователь заблокирован!", show_alert=True)
    logger.info(f"Пользователь {user_id} заблокирован")

@router.callback_query(F.data.startswith("refresh_profile_"))
async def callback_refresh_profile(callback: CallbackQuery):
    """Обновление профиля"""
    user_id = int(callback.data.split("_")[-1])
    
    if callback.from_user.id != user_id:
        await callback.answer("⛔ Это не ваш профиль!", show_alert=True)
        return
    
    user_data = get_or_create_user(user_id)
    reg_date = datetime.fromisoformat(user_data.get("registration_date", datetime.now().isoformat()))
    days_since_reg = (datetime.now() - reg_date).days
    
    status = "👤 Пользователь"
    if user_id == ADMIN_ID:
        status = "👑 Главный администратор"
    
    profile_text = f"""
╔════════════════════════╗
║     📋 ВАШ ПРОФИЛЬ     ║
╚════════════════════════╝

<b>👤 Информация:</b>
├ ID: <code>{user_id}</code>
├ Username: @{user_data.get('username', 'не указан')}
├ Имя: {hbold(user_data.get('first_name', 'Пользователь'))}
└ Статус: {status}

<b>📊 Статистика:</b>
├ Тикетов создано: {hbold(user_data.get('tickets_count', 0))}
├ Дней в боте: {hbold(days_since_reg)}
└ Предупреждений: {hbold(user_data.get('warnings', 0))}

<b>📅 Регистрация:</b>
└ {reg_date.strftime('%d.%m.%Y в %H:%M')}
"""
    
    await callback.message.edit_text(
        profile_text,
        reply_markup=get_profile_inline_keyboard(user_id)
    )
    await callback.answer("✅ Профиль обновлён!")

@router.callback_query(F.data.startswith("my_tickets_"))
async def callback_my_tickets(callback: CallbackQuery):
    """Показать тикеты пользователя"""
    user_id = int(callback.data.split("_")[-1])
    
    if callback.from_user.id != user_id:
        await callback.answer("⛔ Это не ваши тикеты!", show_alert=True)
        return
    
    user_tickets = []
    for ticket_id, ticket in bot_data.get("tickets", {}).items():
        if ticket.get("user_id") == user_id:
            user_tickets.append(ticket)
    
    if not user_tickets:
        await callback.answer("📭 У вас нет тикетов", show_alert=True)
        return
    
    tickets_text = f"""
╔════════════════════════╗
║    📝 ВАШИ ТИКЕТЫ       ║
╚════════════════════════╝

Всего тикетов: {len(user_tickets)}

"""
    for i, ticket in enumerate(user_tickets[-5:], 1):  # Показываем последние 5
        status_emoji = "✅" if ticket.get("status") == "resolved" else "⏳"
        tickets_text += f"{i}. {status_emoji} {ticket.get('message', '')[:50]}...\n"
        tickets_text += f"   📅 {ticket.get('timestamp', '')[:10]}\n\n"
    
    await callback.message.answer(tickets_text)
    await callback.answer()

# Админ-панель
@router.message(F.text == "🔐 Админ-панель")
async def admin_panel(message: Message):
    """Админ-панель"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ Доступ запрещён!")
        return
    
    stats = bot_data.get("stats", {})
    users_count = len(bot_data.get("users", {}))
    
    admin_text = f"""
╔════════════════════════╗
║   🔐 АДМИН-ПАНЕЛЬ      ║
╚════════════════════════╝

<b>📊 Статистика:</b>
├ Всего пользователей: {hbold(users_count)}
├ Всего тикетов: {hbold(stats.get('total_tickets', 0))}
└ Решённых тикетов: {hbold(stats.get('resolved_tickets', 0))}

<i>Выберите действие:</i>
"""
    
    await message.answer(admin_text, reply_markup=get_admin_keyboard())

@router.message(F.text == "📊 Статистика")
async def admin_stats(message: Message):
    """Статистика для админа"""
    if message.from_user.id != ADMIN_ID:
        return
    
    stats = bot_data.get("stats", {})
    users = bot_data.get("users", {})
    
    # Подсчёт пользователей за сегодня
    today = datetime.now().date()
    today_users = sum(
        1 for u in users.values() 
        if datetime.fromisoformat(u.get("registration_date", datetime.now().isoformat())).date() == today
    )
    
    stats_text = f"""
╔════════════════════════╗
║     📊 СТАТИСТИКА       ║
╚════════════════════════╝

<b>👥 Пользователи:</b>
├ Всего: {hbold(len(users))}
├ Новых сегодня: {hbold(today_users)}
└ Забаненных: {hbold(sum(1 for u in users.values() if u.get('is_banned', False)))}

<b>💬 Тикеты:</b>
├ Всего: {hbold(stats.get('total_tickets', 0))}
├ Открытых: {hbold(sum(1 for t in bot_data.get('tickets', {}).values() if t.get('status') == 'open'))}
└ Решённых: {hbold(stats.get('resolved_tickets', 0))}

<b>📅 Сегодня:</b> {datetime.now().strftime('%d.%m.%Y')}
"""
    
    await message.answer(stats_text)

@router.message(F.text == "👥 Пользователи")
async def admin_users(message: Message):
    """Список пользователей"""
    if message.from_user.id != ADMIN_ID:
        return
    
    users = bot_data.get("users", {})
    users_list = list(users.values())[-10:]  # Последние 10
    
    if not users_list:
        await message.answer("📭 Пользователей пока нет")
        return
    
    users_text = "╔════════════════════════╗\n║   👥 ПОЛЬЗОВАТЕЛИ      ║\n╚════════════════════════╝\n\n"
    
    for i, user in enumerate(users_list, 1):
        status = "👑" if user.get("user_id") == ADMIN_ID else ("⛔" if user.get("is_banned") else "👤")
        users_text += f"{i}. {status} {user.get('first_name', 'Unknown')}\n"
        users_text += f"   @{user.get('username', 'нет')} | ID: {user.get('user_id')}\n\n"
    
    await message.answer(users_text)

@router.message(F.text == "📝 Открытые тикеты")
async def admin_open_tickets(message: Message):
    """Открытые тикеты"""
    if message.from_user.id != ADMIN_ID:
        return
    
    open_tickets = [
        t for t in bot_data.get("tickets", {}).values() 
        if t.get("status") == "open"
    ]
    
    if not open_tickets:
        await message.answer("✅ Нет открытых тикетов!")
        return
    
    tickets_text = f"""
╔════════════════════════╗
║  📝 ОТКРЫТЫЕ ТИКЕТЫ    ║
╚════════════════════════╝

Всего открытых: {len(open_tickets)}

"""
    for i, ticket in enumerate(open_tickets[-5:], 1):
        tickets_text += f"{i}. 👤 {ticket.get('first_name', 'Unknown')}\n"
        tickets_text += f"   💬 {ticket.get('message', '')[:40]}...\n"
        tickets_text += f"   📅 {ticket.get('timestamp', '')[:10]}\n\n"
    
    await message.answer(tickets_text)

@router.message(F.text == "📤 Рассылка")
async def admin_broadcast(message: Message):
    """Начало рассылки"""
    if message.from_user.id != ADMIN_ID:
        return
    
    user_states[message.from_user.id] = "broadcast"
    await message.answer(
        "📤 Введите сообщение для рассылки всем пользователям:",
        reply_markup=get_cancel_keyboard()
    )

# Обработка команды помощи
@router.message(Command("help"))
async def cmd_help(message: Message):
    """Команда помощи"""
    help_text = """
╔════════════════════════╗
║      📚 ПОМОЩЬ          ║
╚════════════════════════╝

<b>Доступные команды:</b>
/start - Запустить бота
/help - Показать помощь
/profile - Ваш профиль
/support - Написать в поддержку

<b>Inline-режим:</b>
@LogovoDexteraSupportBot ваш вопрос

<i>Используйте кнопки меню для удобной навигации!</i>
"""
    await message.answer(help_text)

@router.message(Command("profile"))
async def cmd_profile(message: Message):
    """Команда профиля"""
    await show_profile(message)

@router.message(Command("support"))
async def cmd_support(message: Message):
    """Команда поддержки"""
    await start_support(message)

# Главная функция
async def main():
    """Запуск бота"""
    logger.info("🚀 Запуск бота DexterLogovo Support...")
    logger.info(f"📢 Канал: {CHANNEL_URL}")
    logger.info(f"👑 Admin ID: {ADMIN_ID}")
    
    # Регистрация роутера
    dp.include_router(router)
    
    # Установка команд бота
    await bot.set_my_commands([
        types.BotCommand(command="start", description="🚀 Запустить бота"),
        types.BotCommand(command="help", description="📚 Помощь"),
        types.BotCommand(command="profile", description="📋 Ваш профиль"),
        types.BotCommand(command="support", description="💬 Написать в поддержку"),
    ])
    
    # Установка описания бота
    await bot.set_my_description(
        f"🦁 DexterLogovo Support Bot\n\n"
        f"Официальный бот технической поддержки канала {CHANNEL_NAME}\n\n"
        f"Используйте inline-режим: @LogovoDexteraSupportBot ваш вопрос"
    )
    
    # Запуск polling
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
