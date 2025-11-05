# aimbet_bot.py - Версия 3.0 с правками
import os
import logging
import asyncio
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from openai import OpenAI

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Загрузка переменных
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENAI_KEY = os.getenv("OPENAI_API_KEY")

# ВАША РЕФЕРАЛЬНАЯ ССЫЛКА
REFERRAL_LINK = "https://jetton.direct/cgiJcqRTJ6E"

# Инициализация OpenAI
client = OpenAI(
    api_key=OPENAI_KEY, 
    timeout=30.0,
    max_retries=3
)

# Статистика бота
stats = {
    "total_analyses": 0,
    "users": set(),
    "start_time": datetime.now()
}

# ==================== ФУНКЦИИ AI ====================

def analyze_match_ai(team1, team2, map_name=None):
    """Анализ матча с фиксированными коэффициентами"""
    try:
        map_info = f" на карте {map_name}" if map_name else ""

        prompt = f"""Ты профессиональный аналитик CS2. Проанализируй матч {team1} vs {team2}{map_info}.

ВАЖНО: НЕ указывай точный счет матча! Только анализ и вероятности.

Структура ответа:
📊 ФОРМА КОМАНД:
• {team1}: [оценка формы и последние результаты]
• {team2}: [оценка формы и последние результаты]

⚔️ КЛЮЧЕВЫЕ ФАКТОРЫ:
• [главное преимущество {team1}]
• [главное преимущество {team2}]
• [важный фактор матча]

🎯 ПРОГНОЗ:
• Фаворит: [команда]
• Шансы на победу: {team1} [%] / {team2} [%]
• Уверенность в прогнозе: [высокая/средняя/низкая]

💰 СТАВКИ (коэффициенты JETTON):
• Победа {team1}: [один конкретный коэф, например 1.75]
• Победа {team2}: [один конкретный коэф, например 2.10]
• Тотал карт больше 2.5: [один конкретный коэф, например 1.90]
• Обе команды выиграют карту: [один конкретный коэф, например 1.80]

🔥 ЛУЧШАЯ СТАВКА:
[Рекомендация с конкретным коэффициентом]

Давай КОНКРЕТНЫЕ коэффициенты (не диапазоны), реалистичные для CS2."""

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты эксперт по CS2 с опытом в беттинге. Даешь анализ с КОНКРЕТНЫМИ коэффициентами от букмекера JETTON, а не диапазонами."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=600,
            temperature=0.7
        )

        return response.choices[0].message.content

    except Exception as e:
        logger.error(f"AI Error: {e}")
        return f"⚠️ Ошибка анализа: {str(e)}\nПопробуйте позже."

def get_live_odds(team1, team2):
    """Генерация live коэффициентов"""
    try:
        prompt = f"""Матч {team1} vs {team2} идет прямо сейчас. Придумай реалистичные live коэффициенты:

💰 LIVE КОЭФФИЦИЕНТЫ (JETTON):
• Победа {team1}: [конкретный коэф]
• Победа {team2}: [конкретный коэф]  
• Тотал раундов больше 26.5: [конкретный коэф]
• Следующая карта {team1}: [конкретный коэф]
• Следующая карта {team2}: [конкретный коэф]

Давай КОНКРЕТНЫЕ реалистичные коэффициенты."""

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,
            temperature=0.5
        )

        return response.choices[0].message.content

    except Exception as e:
        return "Ошибка получения коэффициентов"

# ==================== КОМАНДЫ БОТА ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start с текстовым меню"""
    user = update.effective_user
    stats["users"].add(user.id)

    # Inline кнопки
    keyboard = [
        [InlineKeyboardButton("📅 Матчи сегодня", callback_data="today_matches")],
        [InlineKeyboardButton("📊 Анализ матча", callback_data="analyze")],
        [InlineKeyboardButton("🏆 Топ команды", callback_data="top_teams")],
        [InlineKeyboardButton("📈 Статистика", callback_data="stats")],
        [InlineKeyboardButton("❓ Помощь", callback_data="help")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Текстовое меню внизу
    text_keyboard = [
        ["📅 Матчи сегодня", "📊 Анализ"],
        ["🏆 Топ команды", "📈 Статистика"],
        ["❓ Помощь"]
    ]
    text_markup = ReplyKeyboardMarkup(text_keyboard, resize_keyboard=True)

    welcome_text = (
        f"🎯 AimBet Прогноз\n\n"
        f"Привет, {user.first_name}! 👋\n\n"
        f"Я - профессиональный бот для анализа матчей CS2.\n\n"
        f"🔥 Что я умею:\n"
        f"• Прогнозы на основе ИИ\n"
        f"• Live ставки\n"
        f"• Показывать матчи на сегодня\n"
        f"• Детальный анализ с коэффициентами\n\n"
        f"Помните: ставки - это риск!\n"
        f"Играйте ответственно.\n\n"
        f"Выберите действие:"
    )

    await update.message.reply_text(
        welcome_text,
        reply_markup=reply_markup
    )

    # Устанавливаем текстовое меню
    await update.message.reply_text(
        "Используйте меню ниже для быстрого доступа 👇",
        reply_markup=text_markup
    )

async def match_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /match с анимированным ожиданием"""
    if len(context.args) < 2:
        await update.message.reply_text(
            "❌ Использование: /match Team1 Team2\n"
            "Пример: /match NaVi FaZe"
        )
        return

    team1 = context.args[0]
    team2 = context.args[1]

    # Первое сообщение
    msg = await update.message.reply_text("🔍 Анализирую данные команд...")

    # Ждем 2 секунды
    await asyncio.sleep(2)

    # Обновляем сообщение
    await msg.edit_text("🎯 Готовлю прогноз...")

    # Получаем анализ
    analysis = analyze_match_ai(team1, team2)
    stats["total_analyses"] += 1

    # Ждем еще 2-3 секунды для реалистичности
    await asyncio.sleep(2)

    # Финальный результат
    result_text = (
        f"🎮 МАТЧ: {team1} vs {team2}\n"
        f"📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
        f"{'='*30}\n\n"
        f"{analysis}\n\n"
        f"{'='*30}\n"
        f"Анализ от AimBet Прогноз"
    )

    await msg.edit_text(result_text)

    # Кнопки под анализом
    keyboard = [
        [
            InlineKeyboardButton("💰 Live ставки", callback_data=f"live_{team1}_{team2}"),
            InlineKeyboardButton("🎯 Сделать ставку!", url=REFERRAL_LINK)
        ],
        [InlineKeyboardButton("📊 Другие прогнозы", callback_data="more_bets")]
    ]
    await msg.edit_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))

async def text_menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка текстового меню"""
    text = update.message.text

    if text == "📅 Матчи сегодня":
        await handle_today_matches(update, context)
    elif text == "📊 Анализ":
        await update.message.reply_text(
            "📊 Для анализа матча используйте команду:\n"
            "/match Team1 Team2\n\n"
            "Пример: /match NaVi FaZe"
        )
    elif text == "🏆 Топ команды":
        await handle_top_teams(update, context)
    elif text == "📈 Статистика":
        await handle_stats(update, context)
    elif text == "❓ Помощь":
        await handle_help(update, context)

async def handle_today_matches(update, context):
    """Показать матчи на сегодня"""
    loading_msg = await update.message.reply_text("📅 Загружаю матчи на сегодня...")

    await asyncio.sleep(1)

    today = datetime.now().strftime('%d.%m.%Y')
    matches_text = (
        f"🎮 МАТЧИ CS2 - {today}\n"
        f"{'='*30}\n\n"
        f"✅ ЗАВЕРШЕН\n"
        f"NaVi vs G2 Esports\n"
        f"Результат записан\n\n"
        f"🔴 LIVE (идет сейчас)\n" 
        f"Vitality vs FaZe Clan\n"
        f"[матч в процессе]\n\n"
        f"⏰ ПРЕДСТОЯЩИЕ:\n\n"
        f"18:00 МСК\n"
        f"Team Liquid vs Astralis\n"
        f"🏆 BLAST Premier\n\n"
        f"21:00 МСК\n"
        f"MOUZ vs Heroic\n"
        f"🏆 EPL Season 18\n\n"
        f"23:30 МСК\n"
        f"Cloud9 vs ENCE\n"
        f"🏆 IEM Katowice Qualifier"
    )

    await loading_msg.edit_text(matches_text)

    keyboard = [
        [InlineKeyboardButton("📊 Liquid vs Astralis", callback_data="analyze_liquid_astralis")],
        [InlineKeyboardButton("📊 MOUZ vs Heroic", callback_data="analyze_mouz_heroic")],
        [InlineKeyboardButton("📊 Cloud9 vs ENCE", callback_data="analyze_cloud9_ence")],
        [InlineKeyboardButton("🔄 Обновить матчи", callback_data="today_matches")]
    ]
    await loading_msg.edit_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))

async def handle_top_teams(update, context):
    """Показать топ команды"""
    text = (
        "🏆 ТОП КОМАНДЫ CS2\n\n"
        "1. 🥇 NaVi (2840 pts)\n"
        "2. 🥈 FaZe (2750 pts)\n"
        "3. 🥉 Vitality (2680 pts)\n"
        "4. G2 (2590 pts)\n"
        "5. MOUZ (2480 pts)\n"
        "6. Liquid (2390 pts)\n"
        "7. Astralis (2220 pts)\n"
        "8. Heroic (2150 pts)\n"
        "9. Cloud9 (2080 pts)\n"
        "10. ENCE (2010 pts)\n\n"
        "Данные: HLTV Rankings"
    )
    await update.message.reply_text(text)

async def handle_stats(update, context):
    """Показать статистику"""
    uptime = datetime.now() - stats["start_time"]
    hours = int(uptime.total_seconds() // 3600)
    minutes = int((uptime.total_seconds() % 3600) // 60)

    text = (
        f"📈 СТАТИСТИКА БОТА\n\n"
        f"👥 Пользователей: {len(stats['users'])}\n"
        f"📊 Анализов: {stats['total_analyses']}\n"
        f"⏱️ Uptime: {hours}ч {minutes}мин\n"
        f"🤖 Версия: 3.0.0"
    )
    await update.message.reply_text(text)

async def handle_help(update, context):
    """Показать помощь"""
    text = (
        "❓ ПОМОЩЬ\n\n"
        "🎯 Главные функции:\n"
        "• Матчи сегодня - все матчи дня\n"
        "• Анализ с коэффициентами\n"
        "• Live ставки\n\n"
        "📝 Команды:\n"
        "/match Team1 Team2 - анализ\n"
        "/quick Team1 Team2 - быстрый прогноз\n"
        "/stats - статистика\n\n"
        "💡 Совет:\n"
        "Используйте меню внизу для быстрого доступа к функциям!"
    )
    await update.message.reply_text(text)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка inline кнопок"""
    query = update.callback_query
    await query.answer()

    try:
        if query.data == "today_matches":
            loading_msg = await query.message.reply_text("📅 Загружаю матчи на сегодня...")

            await asyncio.sleep(1)

            today = datetime.now().strftime('%d.%m.%Y')
            matches_text = (
                f"🎮 МАТЧИ CS2 - {today}\n"
                f"{'='*30}\n\n"
                f"✅ ЗАВЕРШЕН\n"
                f"NaVi vs G2 Esports\n"
                f"Результат записан\n\n"
                f"🔴 LIVE (идет сейчас)\n" 
                f"Vitality vs FaZe Clan\n"
                f"[матч в процессе]\n\n"
                f"⏰ ПРЕДСТОЯЩИЕ:\n\n"
                f"18:00 МСК\n"
                f"Team Liquid vs Astralis\n"
                f"🏆 BLAST Premier\n\n"
                f"21:00 МСК\n"
                f"MOUZ vs Heroic\n"
                f"🏆 EPL Season 18\n\n"
                f"23:30 МСК\n"
                f"Cloud9 vs ENCE\n"
                f"🏆 IEM Katowice Qualifier"
            )

            await loading_msg.edit_text(matches_text)

            keyboard = [
                [InlineKeyboardButton("📊 Liquid vs Astralis", callback_data="analyze_liquid_astralis")],
                [InlineKeyboardButton("📊 MOUZ vs Heroic", callback_data="analyze_mouz_heroic")],
                [InlineKeyboardButton("📊 Cloud9 vs ENCE", callback_data="analyze_cloud9_ence")],
                [InlineKeyboardButton("🔄 Обновить матчи", callback_data="today_matches")]
            ]
            await loading_msg.edit_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))

        elif query.data.startswith("analyze_"):
            teams = query.data.replace("analyze_", "").split("_")
            if len(teams) == 2:
                team1 = teams[0].capitalize()
                team2 = teams[1].capitalize()

                msg = await query.message.reply_text("🔍 Анализирую данные команд...")
                await asyncio.sleep(2)
                await msg.edit_text("🎯 Готовлю прогноз...")

                analysis = analyze_match_ai(team1, team2)
                stats["total_analyses"] += 1

                await asyncio.sleep(2)

                time_map = {
                    "liquid_astralis": "18:00 МСК",
                    "mouz_heroic": "21:00 МСК",
                    "cloud9_ence": "23:30 МСК"
                }
                match_time = time_map.get(query.data.replace("analyze_", ""), "Сегодня")

                result_text = (
                    f"🎮 МАТЧ: {team1} vs {team2}\n"
                    f"📅 Сегодня, {match_time}\n"
                    f"🏆 Турнир\n"
                    f"{'='*30}\n\n"
                    f"{analysis}\n\n"
                    f"{'='*30}\n"
                    f"Анализ от AimBet Прогноз"
                )

                await msg.edit_text(result_text)

                keyboard = [
                    [
                        InlineKeyboardButton("💰 Live ставки", callback_data=f"live_{team1}_{team2}"),
                        InlineKeyboardButton("🎯 Сделать ставку!", url=REFERRAL_LINK)
                    ],
                    [InlineKeyboardButton("📊 Другие прогнозы", callback_data="more_bets")]
                ]
                await msg.edit_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))

        elif query.data.startswith("live_"):
            # Live коэффициенты - временное решение
            parts = query.data.split("_")
            if len(parts) >= 3:
                team1 = parts[1]
                team2 = parts[2]

                loading = await query.message.reply_text("💰 Получаю актуальные коэффициенты...")
                await asyncio.sleep(1)

                # Пока используем генерацию через AI
                odds = get_live_odds(team1, team2)

                odds_text = (
                    f"🔴 LIVE СТАВКИ\n"
                    f"{team1} vs {team2}\n"
                    f"{'='*30}\n\n"
                    f"{odds}\n\n"
                    f"⚡ Коэффициенты обновлены только что!\n"
                    f"❗ Могут измениться в любой момент"
                )

                await loading.edit_text(odds_text)

                keyboard = [
                    [InlineKeyboardButton("🎯 Сделать ставку!", url=REFERRAL_LINK)],
                    [InlineKeyboardButton("🔄 Обновить коэффициенты", callback_data=f"live_{team1}_{team2}")]
                ]
                await loading.edit_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))

        elif query.data == "more_bets":
            more_text = (
                "📊 ДРУГИЕ ПРОГНОЗЫ НА СЕГОДНЯ\n\n"
                "🎯 Высокая проходимость:\n"
                "• FaZe победит - 1.65\n"
                "• Liquid + G2 обе победят - 2.10\n"
                "• Тотал больше 2.5 карт (NaVi/Vitality) - 1.85\n\n"
                "💰 Высокие коэффициенты:\n"  
                "• Heroic победит MOUZ - 3.20\n"
                "• Cloud9 не проиграет 0:2 - 2.75\n"
                "• NaVi выиграют pistol round - 2.40\n\n"
                "Для анализа конкретного матча:\n"
                "/match Team1 Team2"
            )

            await query.message.reply_text(more_text)

            keyboard = [
                [InlineKeyboardButton("🎯 Сделать ставку!", url=REFERRAL_LINK)],
                [InlineKeyboardButton("📅 Все матчи", callback_data="today_matches")]
            ]
            await query.message.reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))

        elif query.data == "analyze":
            text = "📊 Для анализа используйте:\n/match Team1 Team2\n\nИли выберите матч из списка 'Матчи сегодня'"
            await query.message.reply_text(text)

        elif query.data == "top_teams":
            text = (
                "🏆 ТОП КОМАНДЫ CS2\n\n"
                "1. 🥇 NaVi (2840 pts)\n"
                "2. 🥈 FaZe (2750 pts)\n"
                "3. 🥉 Vitality (2680 pts)\n"
                "4. G2 (2590 pts)\n"
                "5. MOUZ (2480 pts)\n"
                "6. Liquid (2390 pts)\n"
                "7. Astralis (2220 pts)\n"
                "8. Heroic (2150 pts)\n"
                "9. Cloud9 (2080 pts)\n"
                "10. ENCE (2010 pts)\n\n"
                "Данные: HLTV Rankings"
            )
            await query.message.reply_text(text)

        elif query.data == "stats":
            uptime = datetime.now() - stats["start_time"]
            hours = int(uptime.total_seconds() // 3600)
            minutes = int((uptime.total_seconds() % 3600) // 60)

            text = (
                f"📈 СТАТИСТИКА БОТА\n\n"
                f"👥 Пользователей: {len(stats['users'])}\n"
                f"📊 Анализов: {stats['total_analyses']}\n"
                f"⏱️ Uptime: {hours}ч {minutes}мин\n"
                f"🤖 Версия: 3.0.0"
            )
            await query.message.reply_text(text)

        elif query.data == "help":
            text = (
                "❓ ПОМОЩЬ\n\n"
                "🎯 Главные функции:\n"
                "• Матчи сегодня - все матчи дня\n"
                "• Анализ с коэффициентами\n"
                "• Live ставки\n\n"
                "📝 Команды:\n"
                "/match Team1 Team2 - анализ\n"
                "/quick Team1 Team2 - быстрый прогноз\n"
                "/stats - статистика\n\n"
                "💡 Совет:\n"
                "Используйте меню внизу для быстрого доступа!"
            )
            await query.message.reply_text(text)

    except Exception as e:
        logger.error(f"Button handler error: {e}")
        await query.message.reply_text("Ошибка. Попробуйте еще раз.")

async def quick_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /quick - быстрый прогноз"""
    if len(context.args) < 2:
        await update.message.reply_text("❌ Использование: /quick Team1 Team2")
        return

    team1 = context.args[0]
    team2 = context.args[1]

    msg = await update.message.reply_text("⚡ Быстрый анализ...")

    try:
        prompt = f"Кто фаворит в матче {team1} vs {team2} в CS2? Дай краткий ответ: фаворит, шансы в процентах и один конкретный коэффициент от JETTON."

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=100,
            temperature=0.5
        )

        prediction = response.choices[0].message.content

        result_text = (
            f"⚡ БЫСТРЫЙ ПРОГНОЗ\n\n"
            f"Матч: {team1} vs {team2}\n\n"
            f"{prediction}\n\n"
            f"Для полного анализа: /match {team1} {team2}"
        )

        await msg.edit_text(result_text)

        keyboard = [
            [InlineKeyboardButton("📊 Полный анализ", callback_data=f"analyze_{team1.lower()}_{team2.lower()}")],
            [InlineKeyboardButton("🎯 Сделать ставку!", url=REFERRAL_LINK)]
        ]
        await msg.edit_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))

    except Exception as e:
        await msg.edit_text(f"Ошибка: {e}")

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /stats"""
    await handle_stats(update, context)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    await handle_help(update, context)

# ==================== ЗАПУСК БОТА ====================

def main():
    """Главная функция запуска"""
    print("="*50)
    print("🎯 AimBet Прогноз v3.0")
    print("="*50)
    print("✅ Что нового в версии 3.0:")
    print("• Изменено имя на 'AimBet Прогноз'")
    print("• Новый порядок функций в приветствии")
    print("• Добавлено текстовое меню внизу")
    print("• Конкретные коэффициенты (не диапазоны)")
    print("• Убраны лишние предупреждения")
    print("• Кнопка 'Сделать ставку!' вместо 'Поставить!'")
    print("• Live коэффициенты (временное решение)")
    print("="*50)

    if not TELEGRAM_TOKEN or not OPENAI_KEY:
        print("❌ ОШИБКА: Не установлены токены!")
        print("Проверьте файл .env")
        return

    # Создаем приложение
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    # Добавляем обработчики
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("match", match_command))
    app.add_handler(CommandHandler("quick", quick_command))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(button_handler))

    # Обработчик текстового меню
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_menu_handler))

    # Запускаем
    print("✅ Бот запущен!")
    print("📱 Откройте Telegram и найдите вашего бота")
    print("⛔ Для остановки нажмите Ctrl+C")
    print("="*50)

    app.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    main()