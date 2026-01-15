
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from core.config import settings
from core.container import Container
from core.middleware import ContainerMiddleware

async def main():
    """Главная функция запуска бота"""
    
    # Создаем DI контейнер
    container = Container()
    container.config.from_dict(settings.model_dump())
    
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()
    
    # Регистрируем middleware для инъекции контейнера
    dp.message.middleware(ContainerMiddleware(container))
    dp.callback_query.middleware(ContainerMiddleware(container))
    
    # Импортируем и регистрируем роутеры
    try:
        # Теперь Python найдет handler как пакет внутри bot/
        from handler.start import router as start_router
        from handler.player import router as player_router
        
        dp.include_router(start_router)
        dp.include_router(player_router)
        
        print("✅ Роутеры зарегистрированы успешно")
    except ImportError as e:
        print(f"❌ Ошибка импорта: {e}")
        return
    
    # Удаляем вызов start из core.start, так как мы сами регистрируем роутеры
    try:
        print("🤖 Бот запускается...")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())