from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from typing import Optional

def create_player_keyboard() -> InlineKeyboardMarkup:
    """
    Создает клавиатуру для музыкального плеера.
    """
    keyboard = [
        [
            InlineKeyboardButton("❤️", callback_data="interaction:like"),
            InlineKeyboardButton("💔", callback_data="interaction:dislike"),
            InlineKeyboardButton("➡️", callback_data="interaction:skip")
        ]
    ]
    
    return InlineKeyboardMarkup(keyboard)

def create_gender_keyboard() -> InlineKeyboardMarkup:
    """
    Создает клавиатуру для выбора пола в анкете.
    """
    keyboard = [
        [
            InlineKeyboardButton("Мужской", callback_data="gender_male"),
            InlineKeyboardButton("Женский", callback_data="gender_female")
        ]
    ]
    
    return InlineKeyboardMarkup(keyboard)

def create_genre_keyboard() -> InlineKeyboardMarkup:
    """
    Создает клавиатуру для выбора музыкального жанра в анкете.
    """
    keyboard = [
        [
            InlineKeyboardButton("🎸 Рок", callback_data="genre_rock"),
            InlineKeyboardButton("🎵 Поп", callback_data="genre_pop")
        ],
        [
            InlineKeyboardButton("🎹 Классика", callback_data="genre_classical"),
            InlineKeyboardButton("🎶 Электроника", callback_data="genre_electronic")
        ],
        [
            InlineKeyboardButton("🎤 Хип-хоп", callback_data="genre_hiphop"),
            InlineKeyboardButton("🎷 Джаз", callback_data="genre_jazz")
        ],
        [
            InlineKeyboardButton("🎻 Метал", callback_data="genre_metal"),
            InlineKeyboardButton("🔄 Смешанный", callback_data="genre_mixed")
        ]
    ]
    
    return InlineKeyboardMarkup(keyboard)

def create_track_list_keyboard(
    tracks: list, 
    current_page: int = 0, 
    tracks_per_page: int = 10,
    list_type: str = "liked"
) -> Optional[InlineKeyboardMarkup]:
    """
    Создает клавиатуру для просмотра списка треков с пагинацией.
    
    Args:
        tracks: Список треков
        current_page: Текущая страница
        tracks_per_page: Количество треков на странице
        list_type: Тип списка ('liked' или 'disliked')
    
    Returns:
        InlineKeyboardMarkup или None если треков нет
    """
    if not tracks:
        return None
    
    total_pages = (len(tracks) + tracks_per_page - 1) // tracks_per_page
    
    # Если указанная страница выходит за пределы, корректируем
    if current_page >= total_pages:
        current_page = total_pages - 1
    
    start_idx = current_page * tracks_per_page
    end_idx = min(start_idx + tracks_per_page, len(tracks))
    
    # Создаем кнопки для треков на текущей странице
    keyboard_buttons = []
    for i in range(start_idx, end_idx):
        track = tracks[i]
        # Ограничиваем длину названия, чтобы кнопка не была слишком длинной
        track_name = str(track).replace('.mp3', '').replace('.MP3', '')
        if len(track_name) > 30:
            track_name = track_name[:27] + "..."
        
        keyboard_buttons.append([
            InlineKeyboardButton(
                f"{i+1}. {track_name}",
                callback_data=f"view_track_{list_type}_{i}"
            )
        ])
    
    # Добавляем кнопки пагинации, если есть несколько страниц
    pagination_buttons = []
    
    if total_pages > 1:
        if current_page > 0:
            pagination_buttons.append(
                InlineKeyboardButton("◀️ Назад", callback_data=f"page_{list_type}_{current_page-1}")
            )
        
        pagination_buttons.append(
            InlineKeyboardButton(f"{current_page+1}/{total_pages}", callback_data=f"page_info_{list_type}")
        )
        
        if current_page < total_pages - 1:
            pagination_buttons.append(
                InlineKeyboardButton("Вперед ▶️", callback_data=f"page_{list_type}_{current_page+1}")
            )
        
        if pagination_buttons:
            keyboard_buttons.append(pagination_buttons)
    
    # Добавляем кнопку возврата в главное меню
    keyboard_buttons.append([
        InlineKeyboardButton("🔙 Назад в меню", callback_data="menu_back")
    ])
    
    return InlineKeyboardMarkup(keyboard_buttons)

def create_yes_no_keyboard(yes_data: str = "yes", no_data: str = "no") -> InlineKeyboardMarkup:
    """
    Создает клавиатуру с кнопками Да/Нет.
    
    Args:
        yes_data: callback_data для кнопки "Да"
        no_data: callback_data для кнопки "Нет"
    
    Returns:
        InlineKeyboardMarkup
    """
    keyboard = [
        [
            InlineKeyboardButton("✅ Да", callback_data=yes_data),
            InlineKeyboardButton("❌ Нет", callback_data=no_data)
        ]
    ]
    
    return InlineKeyboardMarkup(keyboard)

def create_empty_keyboard() -> InlineKeyboardMarkup:
    """
    Создает пустую клавиатуру (убирает кнопки).
    
    Returns:
        InlineKeyboardMarkup
    """
    return InlineKeyboardMarkup([])