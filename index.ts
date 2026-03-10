// Запуск Python бота через bun
import { $ } from "bun";

console.log("🚀 Запуск Telegram бота DexterLogovo Support...");
console.log("📢 Канал: https://t.me/DexterLogovo");

// Запускаем бота через venv
await $`./venv/bin/python bot.py`;
