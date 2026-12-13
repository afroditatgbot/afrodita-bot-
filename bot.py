import asyncio
import logging
import os
import psycopg2
from psycopg2 import pool
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiohttp import web

# ==========================================
# ВСТАВЬ СВОЙ ТОКЕН И СТРОКУ ПОДКЛЮЧЕНИЯ!
TOKEN = "9052563800:AAHCEU7SH2BOXreMarnWyky98UG6Cyj12Xc"
DATABASE_URL = "postgresql://neondb_owner:npg_jwDPFV4dWGR3@ep-lingering-smoke-bek0qffa-pooler.c-9.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
# ==========================================

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

# --- ВОПРОСЫ (Обновленный Блок 1) ---
QUESTIONS = {
    "block1": [
        "Я легко завожу новые знакомства и чувствую себя комфортно в шумных компаниях.",
        "Мне сложно долго находиться в одиночестве, мне нужны люди вокруг.",
        "Я предпочитаю работать в команде, а не в одиночку.",
        "Я первым иду на контакт с незнакомыми людьми.",
        "Я часто чувствую тревогу или беспокойство без явной причины.",
        "Меня легко вывести из себя.",
        "Я часто переживаю о том, что случится в будущем.",
        "Мне трудно расслабиться, даже когда я знаю, что все дела сделаны.",
        "Я предпочитаю спонтанность и риск, а не четкий план на каждый день.",
        "Я быстро меняю свое мнение под влиянием эмоций."
    ],
    "block2": ["Если партнер не отвечает, я паникую.", "Мне становится тесно, если партнер рядом 24/7.", "Я боюсь, что меня разлюбят.", "В конфликтах я ухожу в себя.", "Я легко прошу прощения и обсуждаю проблемы.", "Мне важно, чтобы партнер постоянно доказывал любовь."],
    "block3": ["Мне важнее объятия, чем слова поддержки.", "Любовь — это помощь в быту.", "Лучший подарок — время наедине.", "Я чувствую любовь через подарки.", "Без слов «я тебя люблю» отношения теряют смысл.", "Важно одинаковое понимание романтики."],
    "block4": ["Я почти всегда готов(а) к сексу, даже спонтанно.", "Мне комфортно, если секс 2-3 раза в неделю.", "Без секса неделю я чувствую дискомфорт.", "Я открыт(а) к экспериментам.", "Я предпочитаю классический секс.", "Мне интересен опыт с третьим человеком.", "Нормально, если партнер смотрит порно без меня.", "Я готов(а) обсуждать сексуальные фантазии."],
    "block5": ["В семье должен быть общий бюджет.", "У нас должен быть раздельный бюджет.", "Один человек должен контролировать финансы.", "Я готов(а) тратить время на уборку каждый день.", "Я хочу детей в ближайшие 2-3 года.", "Я за традиционные роли."],
    "block6": ["В выходные я предпочитаю активный отдых.", "Мне нравится проводить время в шумных компаниях.", "Я люблю творческие занятия.", "Я регулярно занимаюсь спортом.", "Я предпочитаю читать книги и смотреть документалки.", "Идеальный вечер — дома с партнером за фильмом."]
}

# --- ПУЛ ПОДКЛЮЧЕНИЙ ---
db_pool = None

def get_conn():
    return db_pool.getconn()

def release_conn(conn):
    db_pool.putconn(conn)

def init_db():
    global db_pool
    db_pool = psycopg2.pool.SimpleConnectionPool(1, 20, DATABASE_URL)
    
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id BIGINT PRIMARY KEY,
            name TEXT, age TEXT, city TEXT, gender TEXT, orientation TEXT, photo_id TEXT,
            b1q1 TEXT, b1q2 TEXT, b1q3 TEXT, b1q4 TEXT, b1q5 TEXT, b1q6 TEXT, b1q7 TEXT, b1q8 TEXT, b1q9 TEXT, b1q10 TEXT,
            b2q1 TEXT, b2q2 TEXT, b2q3 TEXT, b2q4 TEXT, b2q5 TEXT, b2q6 TEXT,
            b3q1 TEXT, b3q2 TEXT, b3q3 TEXT, b3q4 TEXT, b3q5 TEXT, b3q6 TEXT,
            b4q1 TEXT, b4q2 TEXT, b4q3 TEXT, b4q4 TEXT, b4q5 TEXT, b4q6 TEXT, b4q7 TEXT, b4q8 TEXT,
            b5q1 TEXT, b5q2 TEXT, b5q3 TEXT, b5q4 TEXT, b5q5 TEXT, b5q6 TEXT,
            b6q1 TEXT, b6q2 TEXT, b6q3 TEXT, b6q4 TEXT, b6q5 TEXT, b6q6 TEXT
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS matches (
            id SERIAL PRIMARY KEY,
            user1_id BIGINT,
            user2_id BIGINT,
            status TEXT DEFAULT 'pending',
            UNIQUE(user1_id, user2_id)
        )
    ''')
    conn.commit()
    release_conn(conn)

def is_profile_created(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM users WHERE user_id = %s", (user_id,))
    user = cur.fetchone()
    release_conn(conn)
    return user is not None

def is_block_passed(user_id, block):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(f"SELECT b{block}q1 FROM users WHERE user_id = %s", (user_id,))
    row = cur.fetchone()
    release_conn(conn)
    return row is not None and row[0] is not None

def is_all_tests_passed(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT b1q1, b2q1, b3q1, b4q1, b5q1, b6q1 FROM users WHERE user_id = %s", (user_id,))
    row = cur.fetchone()
    release_conn(conn)
    if not row:
        return False
    return all(val is not None for val in row)

# --- УМНЫЙ АЛГОРИТМ (Темперамент) ---
def calculate_compatibility(ans1, ans2):
    scale = {"yes": 5, "rather_yes": 4, "neutral": 3, "rather_no": 2, "no": 1}
    try:
        v1 = scale[ans1]
        v2 = scale[ans2]
    except KeyError:
        return 0
    
    diff = abs(v1 - v2)
    if diff == 0: return 20  # Оба одинаковые - плохо (или шумно, или скучно)
    elif diff == 1: return 60
    elif diff >= 2: return 100 # Отличный контраст
    return 0

def find_best_match(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT b1q1, b1q2, b1q3, b1q4, b1q5, b1q6, b1q7, b1q8, b1q9, b1q10 FROM users WHERE user_id = %s", (user_id,))
    me = cur.fetchone()
    if not me or me[0] is None:
        release_conn(conn)
        return None
    
    cur.execute("SELECT user_id, name, age, city, b1q1, b1q2, b1q3, b1q4, b1q5, b1q6, b1q7, b1q8, b1q9, b1q10 FROM users WHERE user_id != %s AND b1q1 IS NOT NULL", (user_id,))
    others = cur.fetchall()
    
    best_match = None
    best_score = 0
    
    for other in others:
        total_score = 0
        # Вопросы 1-4 (Экстраверсия) - ищем контраст
        for i in range(4):
            total_score += calculate_compatibility(me[i], other[4+i])
            
        # Вопросы 5-8 (Нейротизм) - ищем контраст (спокойный+тревожный=хорошо, оба тревожные=плохо)
        # Тут логика чуть другая, но для простоты используем ту же функцию контраста
        for i in range(4, 8):
            total_score += calculate_compatibility(me[i], other[4+i])
            
        # Вопросы 9-10 (Открытость) - ищем сходство (оба рисковые=хорошо)
        for i in range(8, 10):
            if me[i] == other[4+i]:
                total_score += 100
            else:
                total_score += 30 # Штраф за разницу
                
        avg_score = total_score / 10
        
        if avg_score > best_score:
            best_score = avg_score
            best_match = {"user_id": other[0], "name": other[1], "age": other[2], "city": other[3], "score": avg_score}
            
    release_conn(conn)
    return best_match

# --- СОСТОЯНИЯ ---
class Form(StatesGroup):
    name = State()
    age = State()
    city = State()
    gender = State()
    orientation = State()
    photo = State()
    for b in range(1, 7):
        for q in range(1, len(QUESTIONS[f"block{b}"]) + 1):
            locals()[f"b{b}q{q}"] = State()

# --- ГЛАВНОЕ МЕНЮ ---
def get_main_menu(user_id):
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Заполнить анкету", callback_data="menu_anketa")
    
    if not is_all_tests_passed(user_id):
        builder.button(text="🧠 Пройти тесты", callback_data="menu_tests")
        
    builder.button(text="🔍 Найти пару", callback_data="menu_find")
    builder.button(text="👤 Мой профиль", callback_data="menu_profile")
    builder.adjust(1)
    return builder.as_markup()

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    
    if is_all_tests_passed(message.from_user.id):
        welcome_text = (
            f"С возвращением, {message.from_user.first_name}! 🌹\n"
            "Я уже знаю о твоих тайнах, темпераменте и желаниях. Мы можем искать твою судьбу."
        )
    else:
        welcome_text = (
            f"Приветствую, {message.from_user.first_name}! 🌹\n"
            "Я — Афродита, богиня любви.\n\n"
            "Я не ищу тебе «кого-нибудь». Я ищу того самого человека, с которым твои душа и разум зазвучат в унисон.\n\n"
            "🔮 Поиск требует времени. Возможно, твой человек ещё не зарегистрирован, но он уже на пути к тебе. Чтобы я начала поиски, заполни анкету и пройди тесты. Отвечай честно — я не терплю фальши."
        )
        
    await message.answer(welcome_text, reply_markup=get_main_menu(message.from_user.id))

# --- КОМАНДА СТАТИСТИКИ ---
@dp.message(Command("afroditainfo"))
async def cmd_info(message: types.Message):
    conn = get_conn()
    cur = conn.cursor()
    
    cur.execute("SELECT COUNT(*) FROM users")
    total_users = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM users WHERE b1q1 IS NOT NULL")
    tested_users = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM matches WHERE status = 'both_yes'")
    total_matches = cur.fetchone()[0]
    
    release_conn(conn)
    
    text = (
        "📊 **Статистика Афродиты:**\n\n"
        f"👥 Всего анкет: {total_users}\n"
        f"✅ Прошли все тесты: {tested_users}\n"
        f"💞 Взаимных симпатий: {total_matches}"
    )
    await message.answer(text, parse_mode="Markdown")

# --- АНКЕТА ---
@dp.callback_query(F.data == "menu_anketa")
async def menu_anketa(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Как тебя зовут?")
    await state.set_state(Form.name)
    await callback.answer()

@dp.message(Form.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Сколько тебе лет?")
    await state.set_state(Form.age)

@dp.message(Form.age)
async def process_age(message: types.Message, state: FSMContext):
    try:
        age = int(message.text)
        if age < 18:
            await message.answer("Твое сердце еще слишком юно для этого бота. 🌹 Приходи, когда повзрослеешь (18+).")
            await state.clear()
            return
    except ValueError:
        await message.answer("Пожалуйста, введи свой возраст цифрами (например, 25).")
        return

    await state.update_data(age=str(age))
    await message.answer("Из какого ты города?")
    await state.set_state(Form.city)

@dp.message(Form.city)
async def process_city(message: types.Message, state: FSMContext):
    await state.update_data(city=message.text)
    builder = InlineKeyboardBuilder()
    builder.button(text="Мужской", callback_data="gender_male")
    builder.button(text="Женский", callback_data="gender_female")
    await message.answer("Твой пол?", reply_markup=builder.as_markup())
    await state.set_state(Form.gender)

@dp.callback_query(Form.gender)
async def process_gender(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(gender=callback.data)
    builder = InlineKeyboardBuilder()
    builder.button(text="Гетеро", callback_data="orient_hetero")
    builder.button(text="Гомо", callback_data="orient_homo")
    builder.button(text="Би", callback_data="orient_bi")
    await callback.message.edit_text("Твоя сексуальная ориентация?", reply_markup=builder.as_markup())
    await state.set_state(Form.orientation)

@dp.callback_query(Form.orientation)
async def process_orientation(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(orientation=callback.data)
    await callback.message.edit_text("Отправь свое фото (одним сообщением с картинкой).")
    await state.set_state(Form.photo)

@dp.message(Form.photo, F.photo)
async def process_photo(message: types.Message, state: FSMContext):
    photo_id = message.photo[-1].file_id
    data = await state.get_data()
    
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (user_id, name, age, city, gender, orientation, photo_id) VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT (user_id) DO UPDATE SET name=EXCLUDED.name, age=EXCLUDED.age, city=EXCLUDED.city, gender=EXCLUDED.gender, orientation=EXCLUDED.orientation, photo_id=EXCLUDED.photo_id",
        (message.from_user.id, data['name'], data['age'], data['city'], data['gender'], data['orientation'], photo_id)
    )
    conn.commit()
    release_conn(conn)
    
    await message.answer("Анкета с фото сохранена! Теперь можешь пройти тесты.", reply_markup=get_main_menu(message.from_user.id))
    await state.clear()

# --- ТЕСТЫ ---
@dp.callback_query(F.data == "menu_tests")
async def menu_tests(callback: types.CallbackQuery, state: FSMContext):
    if not is_profile_created(callback.from_user.id):
        await callback.message.answer("Сначала покажи мне себя, смертный. 🌹 Заполни анкету (кнопка «📝 Заполнить анкету»), и тогда я открою тебе тайны тестов!", reply_markup=get_main_menu(callback.from_user.id))
        await callback.answer()
        return

    if is_all_tests_passed(callback.from_user.id):
        await callback.message.answer(
            "Я уже знаю о твоем темпераменте, сексе, любимых хобби и ценностях. 🌹\n"
            "Тесты нельзя проходить дважды. Если хочешь изменить данные — удали анкету в профиле.", 
            reply_markup=get_main_menu(callback.from_user.id)
        )
        await callback.answer()
        return

    builder = InlineKeyboardBuilder()
    block_names = {
        1: "1. Темперамент", 2: "2. Привязанность", 3: "3. Языки любви",
        4: "4. Секс и Границы", 5: "5. Ценности и Быт", 6: "6. Хобби и Досуг"
    }
    
    has_available_blocks = False
    for b in range(1, 7):
        if not is_block_passed(callback.from_user.id, b):
            builder.button(text=block_names[b], callback_data=f"start_b{b}")
            has_available_blocks = True
            
    if not has_available_blocks:
        await callback.answer("Все тесты уже пройдены!", show_alert=True)
        return

    builder.adjust(2)
    await callback.message.edit_text(
        "Прежде чем я начну искать близкую тебе душу, ты должен рассказать мне о себе. С чего продолжим?", 
        reply_markup=builder.as_markup()
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("start_b"))
async def start_block(callback: types.CallbackQuery, state: FSMContext):
    block_num = int(callback.data.replace("start_b", ""))
    
    if is_block_passed(callback.from_user.id, block_num):
        await callback.answer("Ты уже проходил этот блок! Я всё помню. 🌹", show_alert=True)
        return
        
    await state.update_data(current_block=block_num, current_q=1)
    await ask_question(callback.message, block_num, 1, state)
    await callback.answer()

async def ask_question(message: types.Message, block: int, q_num: int, state: FSMContext):
    q_text = QUESTIONS[f"block{block}"][q_num-1]
    builder = InlineKeyboardBuilder()
    builder.button(text="Согласен", callback_data="yes")
    builder.button(text="Скорее да", callback_data="rather_yes")
    builder.button(text="Нейтрально", callback_data="neutral")
    builder.button(text="Скорее нет", callback_data="rather_no")
    builder.button(text="Не согласен", callback_data="no")
    builder.adjust(2)
    await message.answer(f"Блок {block}, Вопрос {q_num}/{len(QUESTIONS[f'block{block}'])}:\n\n{q_text}", reply_markup=builder.as_markup())
    await state.set_state(getattr(Form, f"b{block}q{q_num}"))

@dp.callback_query(F.data.in_({"yes", "rather_yes", "neutral", "rather_no", "no"}))
async def process_answer(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    block = data.get('current_block')
    q_num = data.get('current_q')
    
    if not block or not q_num:
        await callback.answer("Ошибка. Начни тест заново.", show_alert=True)
        return

    col_name = f"b{block}q{q_num}"
    await state.update_data(**{col_name: callback.data})
    await callback.message.edit_text(f"Блок {block}, Вопрос {q_num}: Ответ принят ✅")
    await callback.answer()
    
    q_num += 1
    await state.update_data(current_q=q_num)
    total_q = len(QUESTIONS[f"block{block}"])
    
    if q_num <= total_q:
        await ask_question(callback.message, block, q_num, state)
    else:
        final_data = await state.get_data()
        
        conn = get_conn()
        cur = conn.cursor()
        cols = ", ".join([f"b{block}q{i} = %s" for i in range(1, total_q + 1)])
        values = [final_data.get(f"b{block}q{i}") for i in range(1, total_q + 1)]
        values.append(callback.from_user.id)
        
        cur.execute(f"UPDATE users SET {cols} WHERE user_id = %s", values)
        conn.commit()
        release_conn(conn)
        
        if is_all_tests_passed(callback.from_user.id):
            msg = "Блок пройден! 🎉 И это был последний блок. Теперь я знаю о тебе всё! Можешь искать пару."
        else:
            msg = f"Блок {block} пройден! 🌟 Можешь пройти следующий блок или искать пару."
            
        await callback.message.answer(msg, reply_markup=get_main_menu(callback.from_user.id))
        await state.clear()

# --- ПОИСК ПАРЫ ---
@dp.callback_query(F.data == "menu_find")
async def menu_find(callback: types.CallbackQuery, state: FSMContext):
    if not is_profile_created(callback.from_user.id):
        await callback.message.answer("Сначала покажи мне себя, смертный. 🌹 Заполни анкету, и я начну искать твою судьбу.", reply_markup=get_main_menu(callback.from_user.id))
        await callback.answer()
        return

    if not is_all_tests_passed(callback.from_user.id):
        await callback.message.answer("Ты не прошел все тесты! 🌹 Я не могу искать пару, пока не узнаю тебя полностью. Пройди оставшиеся блоки в разделе «🧠 Пройти тесты»!", reply_markup=get_main_menu(callback.from_user.id))
        await callback.answer()
        return

    match = find_best_match(callback.from_user.id)
    
    if not match:
        await callback.message.answer(
            "Я просмотрела смертных, но пока не вижу достойного тебя. 🏛️\n\n"
            "Не спеши. Настоящая любовь не терпит суеты. Возможно, твоя половинка еще не заполнила анкету. Загляни позже.", 
            reply_markup=get_main_menu(callback.from_user.id)
        )
    else:
        conn = get_conn()
        cur = conn.cursor()
        
        cur.execute("SELECT status FROM matches WHERE (user1_id = %s AND user2_id = %s) OR (user1_id = %s AND user2_id = %s)", 
                    (callback.from_user.id, match['user_id'], match['user_id'], callback.from_user.id))
        existing = cur.fetchone()
        
        if existing:
            status = existing[0]
            if status == 'both_yes':
                await callback.message.answer("Вы уже нашли друг друга! Проверьте чат.")
                release_conn(conn)
                return
            elif status in ['user1_yes', 'user2_yes']:
                await callback.message.answer("Запрос уже отправлен. Ждем ответа от второго человека.")
                release_conn(conn)
                return

        cur.execute("INSERT INTO matches (user1_id, user2_id, status) VALUES (%s, %s, 'pending')", 
                    (callback.from_user.id, match['user_id']))
        conn.commit()
        release_conn(conn)

        text = (f"Я нашла для тебя человека! 🌹\n\n"
                f"Имя: {match['name']}\n"
                f"Возраст: {match['age']}\n"
                f"Город: {match['city']}\n\n"
                f"Ваша совместимость: {match['score']:.0f}%\n\n"
                f"Хочешь посмотреть, кто это? Если да, я спрошу у него тоже.")
        
        builder = InlineKeyboardBuilder()
        builder.button(text="❤️ Да, интересно", callback_data=f"accept_match_{match['user_id']}")
        builder.button(text="❌ Нет, в меню", callback_data="back_to_menu")
        builder.adjust(1)
        
        await callback.message.answer(text, reply_markup=builder.as_markup())
    await callback.answer()

# --- ОБРАБОТКА СОГЛАСИЯ ---
@dp.callback_query(F.data.startswith("accept_match_"))
async def accept_match(callback: types.CallbackQuery, state: FSMContext):
    target_id = int(callback.data.replace("accept_match_", ""))
    user_id = callback.from_user.id
    
    conn = get_conn()
    cur = conn.cursor()
    
    cur.execute("SELECT user1_id, user2_id, status FROM matches WHERE (user1_id = %s AND user2_id = %s) OR (user1_id = %s AND user2_id = %s)", 
                (user_id, target_id, target_id, user_id))
    match_row = cur.fetchone()
    
    if not match_row:
        await callback.answer("Ошибка: запрос не найден.", show_alert=True)
        release_conn(conn)
        return

    u1, u2, status = match_row
    
    if status == 'both_yes':
        await callback.message.answer("Вы уже согласились! Проверьте чат.")
        release_conn(conn)
        return

    if (u1 == user_id and status == 'pending') or (u2 == user_id and status == 'pending'):
        new_status = 'user1_yes' if u1 == user_id else 'user2_yes'
        cur.execute("UPDATE matches SET status = %s WHERE (user1_id = %s AND user2_id = %s) OR (user1_id = %s AND user2_id = %s)", 
                    (new_status, user_id, target_id, target_id, user_id))
        conn.commit()
        release_conn(conn)
        
        builder = InlineKeyboardBuilder()
        builder.button(text="❤️ Да, интересно", callback_data=f"accept_match_{user_id}")
        builder.button(text="❌ Нет, в меню", callback_data="back_to_menu")
        
        await bot.send_message(target_id, 
            "У меня для тебя новость! 🌹 Я нашла человека, который очень подходит тебе по совместимости.\n"
            "Хочешь посмотреть, кто это?", 
            reply_markup=builder.as_markup())
        
        await callback.message.edit_text("Отлично! Я отправила ему запрос. Ждем ответа.", reply_markup=get_main_menu(user_id))
        
    elif (u1 == user_id and status == 'user2_yes') or (u2 == user_id and status == 'user1_yes'):
        cur.execute("UPDATE matches SET status = 'both_yes' WHERE (user1_id = %s AND user2_id = %s) OR (user1_id = %s AND user2_id = %s)", 
                    (user_id, target_id, target_id, user_id))
        conn.commit()
        release_conn(conn)
        
        cur.execute("SELECT name, age, city, photo_id FROM users WHERE user_id = %s", (target_id,))
        user = cur.fetchone()
        
        text = (f"УРА! Вы оба согласились! 🎉\n\n"
                f"Знакомься:\n"
                f"Имя: {user[0]}\n"
                f"Возраст: {user[1]}\n"
                f"Город: {user[2]}\n\n"
                f"Чтобы связаться, нажми на кнопку ниже.")
        
        builder = InlineKeyboardBuilder()
        builder.button(text="❤️ Написать", url=f"tg://user?id={target_id}")
        builder.adjust(1)
        
        if user[3]:
            await callback.message.answer_photo(photo=user[3], caption=text, reply_markup=builder.as_markup())
        else:
            await callback.message.answer(text, reply_markup=builder.as_markup())
            
        cur.execute("SELECT name, age, city, photo_id FROM users WHERE user_id = %s", (user_id,))
        user1 = cur.fetchone()
        
        text1 = (f"УРА! Вы оба согласились! 🎉\n\n"
                f"Знакомься:\n"
                f"Имя: {user1[0]}\n"
                f"Возраст: {user1[1]}\n"
                f"Город: {user1[2]}\n\n"
                f"Чтобы связаться, нажми на кнопку ниже.")
        
        builder1 = InlineKeyboardBuilder()
        builder1.button(text="❤️ Написать", url=f"tg://user?id={user_id}")
        builder1.adjust(1)
        
        if user1[3]:
            await bot.send_photo(chat_id=target_id, photo=user1[3], caption=text1, reply_markup=builder1.as_markup())
        else:
            await bot.send_message(chat_id=target_id, text=text1, reply_markup=builder1.as_markup())
            
    else:
        await callback.message.answer("Вы уже согласились! Проверьте чат.")
        release_conn(conn)

    await callback.answer()

# --- МОЙ ПРОФИЛЬ ---
@dp.callback_query(F.data == "menu_profile")
async def menu_profile(callback: types.CallbackQuery, state: FSMContext):
    if not is_profile_created(callback.from_user.id):
        await callback.message.answer("У тебя пока нет профиля. Нажми «📝 Заполнить анкету», чтобы создать его!", reply_markup=get_main_menu(callback.from_user.id))
        await callback.answer()
        return

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name, age, city, photo_id FROM users WHERE user_id = %s", (callback.from_user.id,))
    user = cur.fetchone()
    release_conn(conn)
    
    text = f"Твой профиль:\nИмя: {user[0]}\nВозраст: {user[1]}\nГород: {user[2]}"
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🗑 Удалить анкету", callback_data="delete_profile")
    builder.button(text="⬅️ Назад в меню", callback_data="back_to_menu")
    builder.adjust(1)
    
    if user[3]:
        await callback.message.answer_photo(photo=user[3], caption=text, reply_markup=builder.as_markup())
    else:
        await callback.message.answer(text, reply_markup=builder.as_markup())
    await callback.answer()

# --- ПОДТВЕРЖДЕНИЕ УДАЛЕНИЯ ---
@dp.callback_query(F.data == "delete_profile")
async def confirm_delete(callback: types.CallbackQuery, state: FSMContext):
    text = ("Ты уверен, что хочешь удалить анкету? 🌹\n\n"
            "Возможно, твоя половинка уже ищет тебя. Если ты уйдешь, эта встреча может не случиться.")
    
    builder = InlineKeyboardBuilder()
    builder.button(text="Да, удалить", callback_data="confirm_delete_yes")
    builder.button(text="Нет, я остаюсь", callback_data="back_to_menu")
    builder.adjust(1)
    
    await callback.message.answer(text, reply_markup=builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data == "confirm_delete_yes")
async def delete_profile(callback: types.CallbackQuery, state: FSMContext):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE user_id = %s", (callback.from_user.id,))
    conn.commit()
    release_conn(conn)
    
    await callback.message.answer("Твоя анкета и все ответы удалены. 🌹 Ты можешь создать новую в любой момент.")
    await callback.answer()

# --- КНОПКА НАЗАД ---
@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Возвращаемся в главное меню.", reply_markup=get_main_menu(callback.from_user.id))
    await callback.answer()

# --- ВЕБ-СЕРВЕР ---
async def handle(request):
    return web.Response(text="Афродита жива и работает!")

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', int(os.environ.get('PORT', 8080)))
    await site.start()

async def main():
    init_db()
    await start_web_server()
    print("Афродита пробудилась и готова искать пары!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Афродита уснула...")
