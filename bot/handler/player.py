from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.enums import ParseMode
import logging
from pathlib import Path

from core.container import Container
from handler.keyboards import create_player_keyboard, create_empty_keyboard

router = Router()

class PlayerStates(StatesGroup):
    playing = State()

# Временный список треков (заглушка)
TRACKS = []

def load_tracks_from_filesystem():
    """Загружает треки из файловой системы (временное решение)"""
    global TRACKS
    music_dir = Path("data/fma_small")
    
    if not music_dir.exists():
        logging.error(f"Директория с музыкой не найдена: {music_dir}")
        return []
    
    tracks = []
    track_id = 0
    
    # Рекурсивно ищем mp3 файлы
    for mp3_file in music_dir.glob("**/*.mp3"):
        # Создаем упрощенный объект трека
        track = {
            'id': track_id,
            'path': str(mp3_file.absolute()),
            'title': mp3_file.stem,
            'artist': 'Unknown',
            'duration': 0,
            'album': 'Unknown'
        }
        tracks.append(track)
        track_id += 1
    
    logging.info(f"Загружено {len(tracks)} треков")
    return tracks

@router.message(Command("music"))
async def cmd_music(message: Message, state: FSMContext, container: Container):
    """Запуск музыкального плеера"""
    global TRACKS
    
    # Загружаем треки из файловой системы (так как TrackService пустой)
    if not TRACKS:
        TRACKS = load_tracks_from_filesystem()
    
    if not TRACKS:
        await message.answer(
            "❌ <b>Треки не найдены!</b>\n\n"
            "Убедитесь, что в папке data/fma_small/ есть mp3 файлы.",
            parse_mode=ParseMode.HTML
        )
        return
    
    await message.answer("🎧 <b>Запускаю музыкальный плеер...</b>", parse_mode=ParseMode.HTML)
    
    # Сохраняем данные в состоянии
    await state.update_data({
        'track_index': 0,
        'tracks': TRACKS
    })
    
    await state.set_state(PlayerStates.playing)
    await play_current_track(message, state)

async def play_current_track(message: Message, state: FSMContext):
    """Воспроизводит текущий трек"""
    data = await state.get_data()
    track_index = data.get('track_index', 0)
    tracks = data.get('tracks', [])
    
    if not tracks:
        await message.answer("❌ Нет треков для воспроизведения")
        await state.clear()
        return
    
    if track_index >= len(tracks):
        track_index = 0
    
    track = tracks[track_index]
    
    try:
        # Отправляем аудиофайл
        audio_file = FSInputFile(track['path'])
        
        await message.answer_audio(
            audio=audio_file,
            title=track['title'],
            performer=track['artist'],
            reply_markup=create_player_keyboard()
        )
        
    except Exception as e:
        logging.error(f"Ошибка при отправке трека: {e}")
        await message.answer(
            f"🎵 <b>Сейчас играет:</b> {track['title']}\n\n"
            "Нажмите кнопки ниже для взаимодействия:",
            reply_markup=create_player_keyboard(),
            parse_mode=ParseMode.HTML
        )

@router.callback_query(F.data.startswith("player:"), PlayerStates.playing)
async def handle_player_action(callback: CallbackQuery, state: FSMContext, container: Container):
    """Обработка действий в плеере"""
    await callback.answer()
    
    action = callback.data.split(":")[1]  # like, dislike, skip
    data = await state.get_data()
    
    # Сохраняем взаимодействие если это like или dislike
    if action in ['like', 'dislike']:
        interaction_service = container.interaction_service()
        
        try:
            current_track_index = data.get('track_index', 0)
            tracks = data.get('tracks', [])
            
            if tracks and current_track_index < len(tracks):
                track = tracks[current_track_index]
                
                # Пробуем сохранить взаимодействие
                # Нужен правильный InteractionAction
                await interaction_service.handle_user_interaction(
                    telegram_id=callback.from_user.id,
                    track_id=track['id'],
                    interaction_type=action.upper()  # "LIKE" или "DISLIKE"
                )
                
                if action == 'like':
                    await callback.answer("❤️ Лайк сохранен!")
                else:
                    await callback.answer("💔 Дизлайк сохранен!")
                    
        except Exception as e:
            logging.error(f"Ошибка сохранения взаимодействия: {e}")
            await callback.answer("⚠️ Не удалось сохранить")
    
    # Переключаем трек
    if action in ['skip', 'like', 'dislike']:
        current_index = data.get('track_index', 0)
        tracks = data.get('tracks', [])
        
        if not tracks:
            await callback.answer("❌ Нет треков")
            return
        
        next_index = (current_index + 1) % len(tracks)
        
        await state.update_data(track_index=next_index)
        
        # Удаляем старое сообщение
        try:
            await callback.message.delete()
        except:
            pass
        
        # Воспроизводим следующий трек
        await play_current_track(callback.message, state)

@router.message(Command("liked"))
async def cmd_liked(message: Message, container: Container):
    """Показывает понравившиеся треки"""
    user_service = container.user_service()
    
    try:
        # НЕТ МЕТОДА get_user_by_telegram_id!
        # Поэтому не можем получить user_id
        # Нужно как-то получить user_id, например через репозиторий
        
        # Пробуем через user_repository
        user_repository = container.user_repository()
        
        # Если в репозитории есть метод get_by_telegram_id
        try:
            user = await user_repository.get_by_telegram_id(message.from_user.id)
            if user:
                liked_tracks = await user_service.get_liked_tracks(user.id)
                
                if liked_tracks:
                    response = "❤️ <b>Вам понравились:</b>\n\n"
                    for i, track in enumerate(liked_tracks[:10], 1):
                        response += f"{i}. {track.title}\n"
                    await message.answer(response, parse_mode=ParseMode.HTML)
                else:
                    await message.answer("📭 У вас пока нет понравившихся треков")
            else:
                await message.answer("❌ Сначала заполните анкету через /start")
                
        except AttributeError:
            await message.answer("⚠️ Функция временно недоступна")
            
    except Exception as e:
        logging.error(f"Ошибка: {e}")
        await message.answer("❌ Ошибка при получении списка")

@router.message(Command("disliked"))
async def cmd_disliked(message: Message, container: Container):
    """Показывает непонравившиеся треки"""
    # Аналогично /liked
    await message.answer("⚠️ Функция временно недоступна")