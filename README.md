# DexterLogovo Support Bot

Полноценный Telegram-бот для технической поддержки на aiogram 3.

## 🚀 Быстрый старт

### Локальный запуск

1. Создайте виртуальное окружение:
   python3 -m venv venv
   
2. Активируйте его:
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate    # Windows
   
3. Установите зависимости:
   pip install -r requirements.txt

4. Отредактируйте bot.py (укажите свой токен и Admin ID)

5. Запустите бота:
   python bot.py

## ☁️ Деплой на Render.com

1. Создайте новый репозиторий на GitHub и загрузите туда файлы бота
2. Зайдите на render.com и создайте новый Web Service
3. Подключите ваш GitHub репозиторий
4. Render автоматически определит Python из runtime.txt
5. Установите Environment Variables:
   - BOT_TOKEN=ваш_токен
   - ADMIN_ID=ваш_admin_id
6. Деплой!

### Важные файлы для Render:

- **runtime.txt** - версия Python (3.11.4)
- **Procfile** - команда для запуска (worker: python bot.py)
- **requirements.txt** - зависимости

## ⚙️ Настройка

Отредактируйте следующие переменные в начале файла bot.py:
- BOT_TOKEN - токен вашего бота (или используйте env переменную)
- ADMIN_ID - ID администратора
- CHANNEL_URL - ссылка на канал
- CHANNEL_NAME - название канала

## 📋 Команды бота

| Команда | Описание |
|---------|----------|
| /start | Запустить бота |
| /help | Показать помощь |
| /profile | Ваш профиль |
| /support | Написать в поддержку |

## 💬 Inline-режим

Пользователи могут отправлять сообщения в поддержку из любого чата:
@LogovoDexteraSupportBot ваш вопрос

## 📁 Структура проекта

telegram-bot/
├── bot.py            # Основной код бота
├── requirements.txt  # Зависимости Python
├── runtime.txt       # Версия Python для Render
├── Procfile          # Команда запуска для Render
├── README.md         # Этот файл
└── .env.example      # Пример переменных окружения

## 🔧 Решение проблем

### Ошибка "metadata-generation-failed" на Render
Эта ошибка возникает если использовать Python 3.14+. 
В файле runtime.txt указана версия 3.11.4 которая имеет готовые бинарные пакеты (wheels) для всех зависимостей.

### Ошибка "Read-only file system"
Возникает при попытке компиляции pydantic-core из исходников.
Решение: используйте Python 3.11 из runtime.txt

## 📞 Контакты

Канал: https://t.me/DexterLogovo
Бот: @LogovoDexteraSupportBot
