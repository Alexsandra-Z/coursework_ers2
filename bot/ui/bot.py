import logging
import asyncio
from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from telegram import ReplyKeyboardRemove

from bot.keyboards import (
    create_player_keyboard,
    create_gender_keyboard,
    create_genre_keyboard,
    create_empty_keyboard
)


try:
    from service.contracts import (
        UserRepositoryProtocol,
        InteractionRepositoryProtocol,
        RecommendationModelProtocol
    )
    user_repository: UserRepositoryProtocol = None
    interaction_repository: InteractionRepositoryProtocol = None
    recommendation_model: RecommendationModelProtocol = None
except ImportError:
    user_repository = None
    interaction_repository = None
    recommendation_model = None

(START, Q_GENDER, Q_AGE, Q_GENRE, PLAYER) = range(5)

# ==================== НАЧАЛО И АНКЕТА ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Начало работы бота"""
    context.user_data.clear()
    
    await update.message.reply_text(
        "🎵 Добро пожаловать в музыкального бота!\n\n"
        "Для персонализированных рекомендаций пройдите небольшую анкету",
        reply_markup=create_empty_keyboard(),
    )
    
    await update.message.reply_text(
        "Выберите ваш пол:",
        reply_markup=create_gender_keyboard()
    )
    
    return Q_GENDER

async def handle_gender(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработка выбора пола"""
    query = update.callback_query
    await query.answer()
    
    gender_map = {
        'gender_male': 'мужской',
        'gender_female': 'женский'
    }
    
    gender = gender_map.get(query.data, 'мужской')
    context.user_data['gender'] = gender
    
    await query.edit_message_text(f"✅ Пол: {gender.capitalize()}\n\nУкажите ваш возраст (от 10 до 100):")
    
    return Q_AGE

async def handle_age(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработка возраста"""
    try:
        age = int(update.message.text.strip())
        
        if age < 10 or age > 100:
            await update.message.reply_text("Введите возраст от 10 до 100 лет:")
            return Q_AGE
        
        context.user_data['age'] = age
        
        await update.message.reply_text(
            f"✅ Возраст: {age} лет\n\n"
            "Выберите любимый жанр:",
            reply_markup=create_genre_keyboard()
        )
        
        return Q_GENRE
        
    except ValueError:
        await update.message.reply_text("Введите число:")
        return Q_AGE

async def handle_genre(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработка выбора жанра"""
    query = update.callback_query
    await query.answer()
    
    genre_map = {
        'genre_rock': 'рок',
        'genre_pop': 'поп',
        'genre_classical': 'классика',
        'genre_electronic': 'электроника',
        'genre_hiphop': 'хип-хоп',
        'genre_jazz': 'джаз',
        'genre_metal': 'метал',
        'genre_mixed': 'смешанный'
    }
    
    genre = genre_map.get(query.data, 'смешанный')
    context.user_data['genre'] = genre
    
    if user_repository:
        try:
            user_data = {
                'telegram_id': update.effective_user.id,
                'gender': context.user_data['gender'],
                'age': context.user_data['age'],
                'genre': genre
            }
            await user_repository.create(user_data)
        except Exception:
            pass
    
    await query.edit_message_text(
        f"✅ Анкета заполнена!\n\n"
        f"• Пол: {context.user_data['gender'].capitalize()}\n"
        f"• Возраст: {context.user_data['age']} лет\n"
        f"• Жанр: {genre.capitalize()}\n\n"
        f"Команды:\n"
        f"/music - музыкальный плеер\n"
        f"/liked - понравившиеся треки\n"
        f"/disliked - непонравившиеся треки"
    )
    
    return START

# ==================== ПЛЕЕР ====================

async def music(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Запуск музыкального плеера"""
    if 'genre' not in context.user_data:
        await update.message.reply_text("Сначала заполните анкету командой /start")
        return START
    
    await update.message.reply_text("🎧 Запускаю музыкальный плеер...")
    
    context.user_data['current_track_index'] = -1
    await send_next_track(update, context)
    
    return PLAYER

async def send_next_track(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправляет следующий трек"""
    current_index = context.user_data.get('current_track_index', -1)
    next_index = current_index + 1
    
    mp3_files = get_music_files()
    if not mp3_files:
        await update.message.reply_text("Треки не найдены")
        return
    
    if next_index >= len(mp3_files):
        next_index = 0
    
    track_info = get_track_by_index(next_index)
    if not track_info:
        return
    
    context.user_data['current_track_index'] = next_index
    context.user_data['current_track'] = track_info
    
    try:
        with open(track_info['path'], 'rb') as audio_file:
            message = await context.bot.send_audio(
                chat_id=update.effective_chat.id,
                audio=audio_file,
                title=track_info['display_name'],
                reply_markup=create_player_keyboard()
            )
        
        context.user_data['last_message_id'] = message.message_id
        context.user_data['last_chat_id'] = message.chat.id
        
        return message
    except Exception:
        await update.message.reply_text("Ошибка при загрузке трека")
        return None

async def handle_player_interaction(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработка взаимодействий в плеере"""
    query = update.callback_query
    await query.answer()
    
    interaction_type = query.data.split(':')[1]
    track_info = context.user_data.get('current_track')
    
    if track_info:
        interaction_data = {
            'user_id': update.effective_user.id,
            'track_data': track_info,
            'interaction_type': interaction_type,
        }
        
        if interaction_repository:
            try:
                await interaction_repository.create(interaction_data)
            except Exception:
                pass
    
    if interaction_type == 'like':
        await query.answer("❤️ Лайк сохранен!")
        return PLAYER
    
    elif interaction_type in ['dislike', 'skip']:
        loading_msg = await query.message.reply_text("🔄 Загружаю следующий трек...")
        
        current_index = context.user_data.get('current_track_index', -1)
        next_index = current_index + 1
        
        mp3_files = get_music_files()
        if mp3_files:
            if next_index >= len(mp3_files):
                next_index = 0
            
            next_track_info = get_track_by_index(next_index)
            
            if next_track_info:
                context.user_data['current_track_index'] = next_index
                context.user_data['current_track'] = next_track_info
                
                try:
                    await context.bot.delete_message(
                        chat_id=query.message.chat.id,
                        message_id=query.message.message_id
                    )
                    await context.bot.delete_message(
                        chat_id=loading_msg.chat.id,
                        message_id=loading_msg.message_id
                    )
                except:
                    pass
                
                try:
                    with open(next_track_info['path'], 'rb') as audio_file:
                        message = await context.bot.send_audio(
                            chat_id=update.effective_chat.id,
                            audio=audio_file,
                            title=next_track_info['display_name'],
                            reply_markup=create_player_keyboard()
                        )
                    
                    context.user_data['last_message_id'] = message.message_id
                    context.user_data['last_chat_id'] = message.chat.id
                except Exception:
                    pass
    
    return PLAYER

# ==================== ПРОСМОТР СПИСКОВ ====================

async def liked(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Показать понравившиеся треки"""
    if user_repository:
        try:
            user_id = await user_repository.get_user_id_by_telegram_id(update.effective_user.id)
            liked_tracks = await user_repository.get_liked_tracks(user_id)
            
            if not liked_tracks:
                await update.message.reply_text("У вас пока нет понравившихся треков.")
                return START
            
            message = "❤️ Вам понравились:\n\n"
            for i, track in enumerate(liked_tracks, 1):
                track_name = getattr(track, 'name', str(track))
                track_name = track_name.replace('.mp3', '').replace('.MP3', '')
                message += f"{i}. {track_name}\n"
            
            await update.message.reply_text(message)
            
        except Exception:
            await update.message.reply_text("Ошибка при получении списка")
    else:
        await update.message.reply_text("Функция лайков временно недоступна")
    
    return START

async def disliked(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Показать непонравившиеся треки"""
    if user_repository:
        try:
            user_id = await user_repository.get_user_id_by_telegram_id(update.effective_user.id)
            disliked_tracks = await user_repository.get_disliked_tracks(user_id)
            
            if not disliked_tracks:
                await update.message.reply_text("У вас пока нет непонравившихся треков.")
                return START
            
            message = "💔 Вам не понравились:\n\n"
            for i, track in enumerate(disliked_tracks, 1):
                track_name = getattr(track, 'name', str(track))
                track_name = track_name.replace('.mp3', '').replace('.MP3', '')
                message += f"{i}. {track_name}\n"
            
            await update.message.reply_text(message)
            
        except Exception:
            await update.message.reply_text("Ошибка при получении списка")
    else:
        await update.message.reply_text("Функция дизлайков временно недоступна")
    
    return START

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отмена текущей операции"""
    await update.message.reply_text(
        "Операция отменена. Используйте /start для начала работы.",
        reply_markup=ReplyKeyboardRemove()
    )
    return START