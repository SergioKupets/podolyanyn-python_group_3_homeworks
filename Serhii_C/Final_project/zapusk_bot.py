import os
import django
# Цей блок повинен бути першим, щоб налаштувати оточення Django
# перед тим, як ми імпортуємо будь-які Django-залежні компоненти.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Final_project.settings")
django.setup()

# --- Імпорт залежних від Django модулів ---
from django.conf import settings
from tourist_bot.models import Excursion
from tourist_bot.ai_utils import call_gemini_api
from tourist_bot.views import excursions_list

# --- Імпорт Telegram та інших утиліт ---
from asgiref.sync import sync_to_async
import asyncio
from typing import Iterable
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters


# Налаштування токена (зчитується з Django settings)
TELEGRAM_TOKEN = getattr(settings, 'TELEGRAM_TOKEN', "")
# TELEGRAM_TOKEN = ""

async def start(update, context):
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Привіт! Я AI-гід вашої туристичної компанії. Запитайте мене про наші екскурсії, їхні ціни, умови чи відгуки!"
    )


async def handle_any_message(update, context):
    if update.message.text:
        user_query = update.message.text
        prompt = await  excursions_list(user_query)
        response = await call_gemini_api(prompt)
        await update.message.reply_text(response)

def prepering_data_for_ai(excursions: Iterable[Excursion]):
    context_parts = []
    for excursion in excursions:
        type_display = excursion.get_type_display()
        excursion_block = (
            # f"--- ПОЧАТОК ЕКСКУРСІЇ: {excursion.title} ---\n"
            f"Заголовок: {excursion.title}\n"
            f"Тип: {type_display}\n"
            f"Ціна: {excursion.price}\n"
            f"Обід включено: {'Так' if excursion.is_lunch_included else 'Ні'}\n"
            f"Ключові слова (для пошуку): {excursion.keyword}\n"
            f"\n"
            f"Детальний опис:\n{excursion.description}\n"
            f"\n"
            f"Умови і оплата (включно з посиланнями): \n{excursion.conditions}\n"
            f"\n"
            f"Відгуки клієнтів: \n{excursion.vidguki}\n"
            f"--- КІНЕЦЬ ЕКСКУРСІЇ ---\n"
        )
        context_parts.append(excursion_block)
    return "\n\n".join(context_parts)


def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler('start', start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND | filters.VOICE, handle_any_message))

    print("🤖 Бот запущено. Очікую повідомлень...")
    app.run_polling()


if __name__ == "__main__":
    main()