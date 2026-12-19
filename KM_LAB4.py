#БЕЗ ВПН МОЖЕТ НЕ РАБОТАТЬ
import telebot #предварительно установить библиотеку pyTelegramBotAPI
from telebot import types
from secrets import secrets
from datetime import datetime
import json
import os
import copy

token = secrets.get('BOT_API_TOKEN')
bot = telebot.TeleBot(token)

FILE_NAME = "notes.json"

# Получение текущей даты и времени
def get_time():
    return datetime.now().strftime("%d.%m.%Y %H:%M:%S")

# Загрузка заметок
def load_notes():
    if os.path.exists(FILE_NAME):
        with open(FILE_NAME, "r", encoding="utf-8") as file:
            return json.load(file)
    return {}

# Сохранение заметок
def save_notes(notes):
    with open(FILE_NAME, "w", encoding="utf-8") as file:
        json.dump(notes, file, ensure_ascii=False, indent=4)

notes = load_notes()

# Главное меню
def main_menu(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    create_button = types.KeyboardButton("Создать")
    show_button = types.KeyboardButton("Мои заметки")
    markup.add(create_button, show_button)
    bot.send_message(message.chat.id, "Выберите действие:", reply_markup=markup)


# Команда старт
@bot.message_handler(commands=['start'])
def start_message(message):
    bot.send_message(message.chat.id,
        "Добро пожаловать, {0.first_name}!".format(message.from_user))
    main_menu(message)


# Создание заметки
@bot.message_handler(func=lambda message: message.text == "Создать")
def create_note(message):
    msg = bot.send_message(message.chat.id, "Введите название заметки.")
    bot.register_next_step_handler(msg, enter_note_title)


def enter_note_title(message):
    main_menu(message)
    title = message.text
    msg = bot.send_message(message.chat.id, "Теперь введите текст заметки.")
    bot.register_next_step_handler(msg, lambda message: save_new_note(message, title))


def save_new_note(message, title):
    main_menu(message)

    user_id = str(message.from_user.id)

    if user_id not in notes:
        notes[user_id] = []

    notes[user_id].append({"title": title, "text": message.text,
        "created_at": get_time(), "updated_at": get_time()})
    save_notes(notes)
    bot.send_message(message.chat.id, "Заметка успешно создана!")
    main_menu(message)


# Просмотр заметок
@bot.message_handler(func=lambda message: message.text == "Мои заметки")
def show_notes(message):
    user_id = str(message.from_user.id)

    if user_id not in notes or len(notes[user_id]) == 0:
        bot.send_message(message.chat.id, "У вас пока нет заметок.")
        main_menu(message)
        return

    markup = types.InlineKeyboardMarkup()

    for i in range(len(notes[user_id])):
        button = types.InlineKeyboardButton(text=notes[user_id][i]["title"], callback_data=f"note_{i}")
        markup.add(button)

    bot.send_message(message.chat.id, "Ваши заметки:", reply_markup=markup)


# Выбор заметки
@bot.callback_query_handler(func=lambda call: call.data.startswith("note_"))
def select_note(call):
    user_id = str(call.from_user.id)
    index = int(call.data.split("_")[1])

    if user_id not in notes or index >= len(notes[user_id]):
        bot.answer_callback_query(call.id, "Заметка не найдена.")
        return

    note = notes[user_id][index]
    markup = types.InlineKeyboardMarkup()
    edit_title_button = types.InlineKeyboardButton(
        "Изменить название", callback_data=f"edit_title_{index}")

    edit_text_button = types.InlineKeyboardButton(
        "Изменить текст", callback_data=f"edit_text_{index}")

    delete_button = types.InlineKeyboardButton(
        "Удалить", callback_data=f"delete_{index}")

    markup.add(edit_title_button)
    markup.add(edit_text_button)
    markup.add(delete_button)

    bot.send_message(call.message.chat.id,
        f"Название: {note['title']}\n\n"
        f"Текст: {note['text']}\n\n"
        f"Создана: {note['created_at']}\n"
        f"Изменена: {note['updated_at']}",
        reply_markup=markup)

    bot.answer_callback_query(call.id)


# Изменение названия
@bot.callback_query_handler(func=lambda call: call.data.startswith("edit_title_"))
def edit_title(call):
    index = int(call.data.split("_")[2])
    user_id = str(call.from_user.id)

    if user_id not in notes or index >= len(notes[user_id]):
        bot.answer_callback_query(call.id, "Заметка не найдена.")
        return

    msg = bot.send_message(call.message.chat.id, "Введите новое название заметки.")
    bot.register_next_step_handler(msg, lambda message: save_new_title(message, index))
    bot.answer_callback_query(call.id)


def save_new_title(message, index):
    main_menu(message)

    user_id = str(message.from_user.id)

    if user_id not in notes or index >= len(notes[user_id]):
        bot.send_message(message.chat.id, "Заметка не найдена.")
        main_menu(message)
        return

    notes[user_id][index]["title"] = message.text
    notes[user_id][index]["updated_at"] = get_time()
    save_notes(notes)
    bot.send_message(message.chat.id, "Название успешно изменено!")
    main_menu(message)


# Изменение текста
@bot.callback_query_handler(func=lambda call: call.data.startswith("edit_text_"))
def edit_text(call):
    index = int(call.data.split("_")[2])
    user_id = str(call.from_user.id)

    if user_id not in notes or index >= len(notes[user_id]):
        bot.answer_callback_query(call.id, "Заметка не найдена.")
        return

    msg = bot.send_message(call.message.chat.id, "Введите новый текст заметки.")
    bot.register_next_step_handler(msg, lambda message: save_new_text(message, index))
    bot.answer_callback_query(call.id)


def save_new_text(message, index):
    if not message.text or message.text == "Отмена":
        bot.send_message(message.chat.id, "Изменение отменено.")
        main_menu(message)
        return

    user_id = str(message.from_user.id)

    if user_id not in notes or index >= len(notes[user_id]):
        bot.send_message(message.chat.id, "Заметка не найдена.")
        main_menu(message)
        return

    notes[user_id][index]["text"] = message.text
    notes[user_id][index]["updated_at"] = get_time()
    save_notes(notes)
    bot.send_message(message.chat.id, "Текст заметки успешно изменён!")
    main_menu(message)


# Удаление заметки
@bot.callback_query_handler(func=lambda call: call.data.startswith("delete_"))
def delete_note(call):
    index = int(call.data.split("_")[1])
    user_id = str(call.from_user.id)

    if user_id not in notes or index >= len(notes[user_id]):
        bot.answer_callback_query(call.id, "Заметка не найдена.")
        return

    notes[user_id].pop(index)
    save_notes(notes)
    bot.send_message(call.message.chat.id, "Заметка успешно удалена!")

# Обработка неизвестных команд
@bot.message_handler(content_types=['text'])
def unknown_message(message):
    bot.send_message(message.chat.id, "Такой команды нет. Используйте кнопки меню.")


# Запуск бота
bot.polling(none_stop=True, interval=0)
