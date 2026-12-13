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
TOKEN = "9052563800:AAHCEU7SH2BOXreMarnWyky98UG6Cyj12Xc"
DATABASE_URL ="postgresql://neondb_owner:npg_jwDPFV4dWGR3@ep-lingering-smoke-bek0qffa-pooler.c-9.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
ADMIN_ID = 8875219736
CHANNEL_LINK = "https://t.me/afrofita_bot_news" # Ссылка на канал
# ==========================================

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

# --- ВОПРОСЫ (54 штуки) ---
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
    "block2": [
        "Я часто боюсь, что партнер может меня разлюбить или бросить.",
        "Если партнер не отвечает на сообщение несколько часов, я начинаю паниковать.",
        "Мне нужно постоянное подтверждение того, что меня любят.",
        "Я часто чувствую себя неуверенно в отношениях.",
        "Я сильно переживаю, когда мы в ссоре, и не могу думать ни о чем другом.",
        "Мне становится тесно, если партнер хочет проводить со мной 24/7.",
        "В конфликтах я предпочитаю уйти в себя и помолчать, чем выяснять отношения.",
        "Я предпочитаю сохранять независимость и не рассказывать партнеру всё о себе.",
        "Мне сложно открыто говорить о своих чувствах.",
        "Я часто отталкиваю партнера, когда он становится слишком близко."
    ],
    "block3": [
        "Мне важнее, когда партнер обнимает меня, чем когда говорит слова поддержки.",
        "Я считаю, что настоящая любовь — это постоянная помощь в быту.",
        "Лучший подарок для меня — это совместно проведенное время наедине.",
        "Я чувствую любовь, когда партнер дарит мне неожиданные подарки.",
        "Я считаю, что без постоянных слов «я тебя люблю» отношения теряют смысл.",
        "Мне важно, чтобы партнер разделял мои хобби и проводил со мной много времени.",
        "Я ценю, когда партнер делает что-то по дому без моих просьб.",
        "Мне важно слышать слова благодарности и восхищения от партнера."
    ],
    "block4": [
        "Я почти всегда готов(а) к сексу, даже спонтанно.",
        "Мне комфортно, если секс происходит 2-3 раза в неделю.",
        "Для меня секс — это важная потребность, и если его нет неделю, я чувствую дискомфорт.",
        "Я открыт(а) к экспериментам в постели (игрушки, ролевые игры).",
        "Я предпочитаю классический секс без извращений.",
        "Мне интересен опыт с третьим человеком (ЖМЖ, МЖМ), если партнер будет не против.",
        "Я считаю нормальным, если партнер смотрит порно и мастурбирует без меня.",
        "Я готов(а) обсуждать свои сексуальные фантазии с партнером.",
        "Для меня измена — это абсолютное табу, без исключений.",
        "Я считаю, что секс — это не главное в отношениях, важнее духовная близость."
    ],
    "block5": [
        "В семье должен быть общий бюджет (все деньги в одной кассе).",
        "У нас должен быть раздельный бюджет: каждый тратит свои деньги так, как хочет.",
        "Один человек в паре должен полностью контролировать финансы.",
        "Я готов(а) тратить время на уборку и порядок каждый день.",
        "Я хочу детей в ближайшие 2-3 года, это важная часть моей жизни.",
        "Я придерживаюсь традиционных ролей: мужчина — добытчик, женщина — хранительница очага.",
        "Я считаю, что карьера важнее семьи.",
        "Я готов(а) помогать партнеру финансово, даже если это в ущерб мне."
    ],
    "block6": [
        "В выходные я предпочитаю активный отдых (походы, спорт), а не лежать дома.",
        "Мне нравится проводить свободное время в шумных компаниях или на мероприятиях.",
        "Я люблю творческие занятия (рисование, музыка, фотография).",
        "Я регулярно занимаюсь спортом (фитнес, бег, единоборства).",
        "Я предпочитаю проводить свободное время за чтением книг или просмотром документалок.",
        "Мой идеальный вечер — это дома с партнером за хорошим фильмом.",
        "Я люблю путешествовать и открывать новые места.",
        "Мне важно, чтобы у нас с партнером были общие интересы и увлечения."
    ]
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
    cur.execute("""
        SELECT b1q10, b2q10, b3q8, b4q10, b5q8, b6q8 
        FROM users WHERE user_id = %s
    """, (user_id,))
    row = cur.fetchone()
    release_conn(conn)
    if not row:
        return False
    return all(val is not None for val in row)

# --- УМНАЯ МАТЕМАТИКА ---
def calculate_compatibility(block, ans1_list, ans2_list):
    scale = {"yes": 5, "rather_yes": 4, "neutral": 3, "rather_no": 2, "no": 1}
    
    if block == 1:
        total = 0
        for i in range(10):
            try:
                v1, v2 = scale[ans1_list[i]], scale[ans2_list[i]]
                diff = abs(v1 - v2)
                if diff == 0: total += 20
                elif diff == 1: total += 60
                elif diff >= 2: total += 100
            except KeyError: pass
        return total / 10

    elif block == 2:
        def get_type(ans_list):
            anxiety = sum(scale[ans_list[i]] for i in range(5)) / 5
            avoidance = sum(scale[ans_list[i]] for i in range(5, 10)) / 5
            if anxiety < 3 and avoidance < 3: return "secure"
            elif anxiety >= 3 and avoidance < 3: return "anxious"
            elif anxiety < 3 and avoidance >= 3: return "avoidant"
            else: return "fearful"
        
        t1 = get_type(ans1_list)
        t2 = get_type(ans2_list)
        matrix = {
            ("secure", "secure"): 100, ("secure", "anxious"): 90,
            ("secure", "avoidant"): 80, ("secure", "fearful"): 70,
            ("anxious", "anxious"): 40, ("anxious", "avoidant"): 10,
            ("anxious", "fearful"): 20, ("avoidant", "avoidant"): 30,
            ("avoidant", "fearful"): 20, ("fearful", "fearful"): 10
        }
        t1, t2 = sorted([t1, t2])
        return matrix.get((t1, t2), 50)

    elif block == 3:
        total = 0
        for i in range(8):
            try:
                diff = abs(scale[ans1_list[i]] - scale[ans2_list[i]])
                total += 100 - (diff * 25)
            except KeyError: pass
        return total / 8

    elif block == 4:
        if scale.get(ans1_list[8]) >= 4 and scale.get(ans2_list[8]) <= 2: return 0
        if scale.get(ans1_list[5]) >= 4 and scale.get(ans2_list[5]) <= 2: return 0
        total = 0
        for i in range(10):
            try:
                diff = abs(scale[ans1_list[i]] - scale[ans2_list[i]])
                total += 100 - (diff * 25)
            except KeyError: pass
        return total / 10

    elif block == 5:
        if scale.get(ans1_list[4]) >= 4 and scale.get(ans2_list[4]) <= 2: return 0
        if scale.get(ans1_list[0]) >= 4 and scale.get(ans2_list[1]) >= 4: return 10
        total = 0
        for i in range(8):
            try:
                diff = abs(scale[ans1_list[i]] - scale[ans2_list[i]])
                total += 100 - (diff * 25)
            except KeyError: pass
        return total / 8

    elif block == 6:
        total = 0
        for i in range(8):
            try:
                diff = abs(scale[ans1_list[i]] - scale[ans2_list[i]])
                total += 100 - (diff * 25)
            except KeyError: pass
        return total / 8
    
    return 50

def find_best_match(user_id):
    conn = get_conn()
    cur = conn.cursor()
    
    cols = []
    for b in range(1, 7):
        for q in range(1, len(QUESTIONS[f"block{b}"]) + 1):
            cols.append(f"b{b}q{q}")
    cols_str = ", ".join(cols)
    
    cur.execute(f"SELECT {cols_str} FROM users WHERE user_id = %s", (user_id,))
    me = cur.fetchone()
    if not me or me[0] is None:
        release_conn(conn)
        return None
    
    cur.execute(f"SELECT user_id, name, age, city, {cols_str} FROM users WHERE user_id != %s AND b1q1 IS NOT NULL", (user_id,))
    others = cur.fetchall()
    
    best_match = None
    best_score = 0
    
    me_blocks = {}
    idx = 0
    for b in range(1, 7):
        me_blocks[b] = me[idx:idx+len(QUESTIONS[f"block{b}"])]
        idx += len(QUESTIONS[f"block{b}"])
    
    for other in others:
        other_blocks = {}
        idx = 4
        for b in range(1, 7):
            other_blocks[b] = other[idx:idx+len(QUESTIONS[f"block{b}"])]
            idx += len(QUESTIONS[f"block{b}"])
        
        total_score = 0
        for b in range(1, 7):
            total_score += calculate_compatibility(b, me_blocks[b], other_blocks[b])
        
        avg_score = total_score / 6
        
        if avg_score >= 80 and avg_score > best_score:
            best_score = avg_score
            best_match = {"user_id": other[0], "name": other[1], "age": other[2], "city": other[3], "score": avg_score}
            
    release_conn(conn)
    return best_match

# --- ЛИЧНАЯ СОВМЕСТИМОСТЬ С АДМИНОМ ---
def check_compatibility_with_admin(target_id):
    conn = get_conn()
    cur = conn.cursor()
    cols = []
    for b in range(1, 7):
        for q in range(1, len(QUESTIONS[f"block{b}"]) + 1):
            cols.append(f"b{b}q{q}")
    cols_str = ", ".join(cols)
    
    cur.execute(f"SELECT {cols_str} FROM users WHERE user_id = %s", (ADMIN_ID,))
    admin_row = cur.fetchone()
    
    cur.execute(f"SELECT {cols_str} FROM users WHERE user_id = %s", (target_id,))
    target_row = cur.fetchone()
    release_conn(conn)
    
    if not admin_row or not target_row:
        return None
        
    admin_blocks = {}
    target_blocks = {}
    idx = 0
    for b in range(1, 7):
        admin_blocks[b] = admin_row[idx:idx+len(QUESTIONS[f"block{b}"])]
        target_blocks[b] = target_row[idx:idx+len(QUESTIONS[f"block{b}"])]
        idx += len(QUESTIONS[f"block{b}"])
        
    total_score = 0
    for b in range(1, 7):
        total_score += calculate_compatibility(b, admin_blocks[b], target_blocks[b])
        
    return total_score / 6

async def check_and_notify_match(user_id):
    try:
        match = find_best_match(user_id)
        if not match:
            return False
        
        conn = get_conn()
        cur = conn.cursor()
        
        cur.execute("SELECT status FROM matches WHERE (user1_id = %s AND user2_id = %s) OR (user1_id = %s AND user2_id = %s)", (user_id, match['user_id'], match['user_id'], user_id))
        existing = cur.fetchone()
        if existing:
            release_conn(conn)
            return False
            
        cur.execute("INSERT INTO matches (user1_id, user2_id, status) VALUES (%s, %s, 'pending')", (user_id, match['user_id']))
        conn.commit()
        release_conn(conn)
        
        text = (f"Я нашла для тебя человека! 🌹\n\n"
                f"Имя: {match['name']}\n"
                f"Возраст: {match['age']}\n"
                f"Город: {match['city']}\n\n"
                f"Совместимость: {match['score']:.0f}%\n\n"
                f"Хочешь посмотреть, кто это?")
        
        builder = InlineKeyboardBuilder()
        builder.button(text="❤️ Да, интересно", callback_data=f"accept_match_{match['user_id']}")
        builder.button(text="❌ Нет, в меню", callback_data="back_to_menu")
        builder.adjust(1)
        
        await bot.send_message(user_id, text, reply_markup=builder.as_markup())
        return True
    except Exception as e:
        print(f"ОШИБКА В check_and_notify_match: {e}")
        return False

# --- СОСТОЯНИЯ ---
class Form(StatesGroup):
    name = State()
    age = State()
    city = State()
    gender = State()
    orientation = State()
    photo = State()
    edit_name = State()
    edit_age = State()
    edit_city = State()
    edit_photo = State()
    # Тесты
    b1q1 = State(); b1q2 = State(); b1q3 = State(); b1q4 = State(); b1q5 = State(); b1q6 = State(); b1q7 = State(); b1q8 = State(); b1q9 = State(); b1q10 = State()
    b2q1 = State(); b2q2 = State(); b2q3 = State(); b2q4 = State(); b2q5 = State(); b2q6 = State(); b2q7 = State(); b2q8 = State(); b2q9 = State(); b2q10 = State()
    b3q1 = State(); b3q2 = State(); b3q3 = State(); b3q4 = State(); b3q5 = State(); b3q6 = State(); b3q7 = State(); b3q8 = State()
    b4q1 = State(); b4q2 = State(); b4q3 = State(); b4q4 = State(); b4q5 = State(); b4q6 = State(); b4q7 = State(); b4q8 = State(); b4q9 = State(); b4q10 = State()
    b5q1 = State(); b5q2 = State(); b5q3 = State(); b5q4 = State(); b5q5 = State(); b5q6 = State(); b5q7 = State(); b5q8 = State()
    b6q1 = State(); b6q2 = State(); b6q3 = State(); b6q4 = State(); b6q5 = State(); b6q6 = State(); b6q7 = State(); b6q8 = State()

# --- МЕНЮ ---
def get_main_menu(user_id):
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Заполнить анкету", callback_data="menu_anketa")
    if not is_all_tests_passed(user_id):
        builder.button(text="🧠 Пройти тесты", callback_data="menu_tests")
    builder.button(text="🔍 Найти пару", callback_data="menu_find")
    builder.button(text="👤 Мой профиль", callback_data="menu_profile")
    builder.button(text="📢 Новости", url=CHANNEL_LINK)
    builder.adjust(1)
    return builder.as_markup()

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    if is_all_tests_passed(message.from_user.id):
        welcome_text = f"С возвращением, {message.from_user.first_name}! 🌹\nЯ уже знаю о твоих тайнах, темпераменте и желаниях. Мы можем искать твою судьбу."
    else:
        welcome_text = (
            f"Приветствую, {message.from_user.first_name}! 🌹\n"
            "Я — Афродита, богиня любви.\n\n"
            "Я не ищу тебе «кого-нибудь». Я ищу того самого человека, с которым твои душа и разум зазвучат в унисон.\n\n"
            "🔮 Поиск требует времени. Возможно, твой человек ещё не зарегистрирован, но он уже на пути к тебе. Чтобы я начала поиски, заполни анкету и пройди тесты. Отвечай честно — я не терплю фальши."
        )
    await message.answer(welcome_text, reply_markup=get_main_menu(message.from_user.id))

# --- АДМИН-ПАНЕЛЬ ---
@dp.message(Command("peoplecheck"))
async def cmd_peoplecheck(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав для этой команды. 🌹")
        return

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT user_id, name, age, city, photo_id FROM users ORDER BY user_id LIMIT 1")
    user = cur.fetchone()
    release_conn(conn)

    if not user:
        await message.answer("В базе пока нет анкет.")
        return

    text = f"Анкета:\nИмя: {user[1]}\nВозраст: {user[2]}\nГород: {user[3]}"
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 Посмотреть ответы", callback_data=f"admin_view_{user[0]}")
    builder.button(text="💘 Совместимость со мной", callback_data=f"admin_comp_{user[0]}")
    builder.button(text="🔮 Пророчество", callback_data=f"admin_prophecy_{user[0]}")
    builder.button(text="❤️ Написать", url=f"tg://user?id={user[0]}")
    builder.button(text="🗑 Удалить", callback_data=f"admin_del_{user[0]}")
    builder.button(text="➡️ Далее", callback_data=f"next_user_{user[0]}")
    builder.button(text="⬅️ В меню", callback_data="back_to_menu")
    builder.adjust(1, 1, 1, 1, 2, 1)
    
    if user[4]:
        await message.answer_photo(photo=user[4], caption=text, reply_markup=builder.as_markup())
    else:
        await message.answer(text, reply_markup=builder.as_markup())

@dp.callback_query(F.data.startswith("admin_prophecy_"))
async def admin_prophecy(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет прав.", show_alert=True)
        return
    
    target_id = int(callback.data.replace("admin_prophecy_", ""))
    prophecy_text = (
        "🔮 **Пророчество от Афродиты**\n\n"
        "Смертный, я вижу твою анкету. Но я чувствую фальшь. "
        "Пожалуйста, поставь свое **настоящее фото** и укажи **настоящее имя**. "
        "Я ищу для тебя реального человека, а не маску. "
        "Только с честностью ты найдешь свою судьбу."
    )
    try:
        await bot.send_message(target_id, prophecy_text, parse_mode="Markdown")
        await callback.message.answer("✅ Пророчество отправлено.")
    except Exception as e:
        await callback.message.answer(f"❌ Не удалось отправить: {e}")
    await callback.answer()

@dp.callback_query(F.data.startswith("admin_view_"))
async def admin_view_answers(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет прав.", show_alert=True)
        return

    target_id = int(callback.data.replace("admin_view_", ""))
    conn = get_conn()
    cur = conn.cursor()
    
    cols = []
    for b in range(1, 7):
        for q in range(1, len(QUESTIONS[f"block{b}"]) + 1):
            cols.append(f"b{b}q{q}")
    cols_str = ", ".join(cols)
    
    cur.execute(f"SELECT {cols_str} FROM users WHERE user_id = %s", (target_id,))
    row = cur.fetchone()
    release_conn(conn)
    
    if not row:
        await callback.answer("Ошибка.", show_alert=True)
        return

    scale_text = {"yes": "Согл", "rather_yes": "Скор.да", "neutral": "Нейтр", "rather_no": "Скор.нет", "no": "Нет"}
    
    text = f"📝 **Ответы пользователя {target_id}:**\n\n"
    
    idx = 0
    for b in range(1, 7):
        text += f"**Блок {b}:**\n"
        for q in range(len(QUESTIONS[f"block{b}"])):
            ans = row[idx]
            ans_text = scale_text.get(ans, "—")
            text += f"{q+1}. {ans_text} | "
            if (q+1) % 4 == 0: text += "\n"
        text += "\n\n"
        idx += len(QUESTIONS[f"block{b}"])

    if len(text) > 4000:
        for i in range(0, len(text), 4000):
            await callback.message.answer(text[i:i+4000], parse_mode="Markdown")
    else:
        await callback.message.answer(text, parse_mode="Markdown")
    
    await callback.answer()

@dp.callback_query(F.data.startswith("admin_comp_"))
async def admin_comp_with_me(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет прав.", show_alert=True)
        return
    
    target_id = int(callback.data.replace("admin_comp_", ""))
    score = check_compatibility_with_admin(target_id)
    
    if score is None:
        await callback.answer("Недостаточно данных для расчета.", show_alert=True)
        return
        
    await callback.message.answer(f"💘 Твоя совместимость с этим человеком: **{score:.0f}%**", parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data.startswith("next_user_"))
async def next_user(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет прав.", show_alert=True)
        return

    last_id = int(callback.data.replace("next_user_", ""))
    
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT user_id, name, age, city, photo_id FROM users WHERE user_id > %s ORDER BY user_id LIMIT 1", (last_id,))
    user = cur.fetchone()
    release_conn(conn)

    if not user:
        await callback.message.answer("Это была последняя анкета. 🌹")
        return

    text = f"Анкета:\nИмя: {user[1]}\nВозраст: {user[2]}\nГород: {user[3]}"
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 Посмотреть ответы", callback_data=f"admin_view_{user[0]}")
    builder.button(text="💘 Совместимость со мной", callback_data=f"admin_comp_{user[0]}")
    builder.button(text="🔮 Пророчество", callback_data=f"admin_prophecy_{user[0]}")
    builder.button(text="❤️ Написать", url=f"tg://user?id={user[0]}")
    builder.button(text="🗑 Удалить", callback_data=f"admin_del_{user[0]}")
    builder.button(text="➡️ Далее", callback_data=f"next_user_{user[0]}")
    builder.button(text="⬅️ В меню", callback_data="back_to_menu")
    builder.adjust(1, 1, 1, 1, 2, 1)
    
    if user[4]:
        await callback.message.answer_photo(photo=user[4], caption=text, reply_markup=builder.as_markup())
    else:
        await callback.message.answer(text, reply_markup=builder.as_markup())

@dp.callback_query(F.data.startswith("admin_del_"))
async def admin_delete_user(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет прав.", show_alert=True)
        return
    
    target_id = int(callback.data.replace("admin_del_", ""))
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE user_id = %s", (target_id,))
    conn.commit()
    release_conn(conn)
    
    await callback.message.edit_text(f"Анкета {target_id} успешно удалена. 🗑", reply_markup=None)
    await callback.answer("Удалено!")
    await next_user(callback)

# --- СТАТИСТИКА ---
@dp.message(Command("afroditainfo"))
async def cmd_info(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    total_users = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM users WHERE b1q1 IS NOT NULL")
    tested_users = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM matches WHERE status = 'both_yes'")
    total_matches = cur.fetchone()[0]
    release_conn(conn)
    text = f"📊 **Статистика Афродиты:**\n\n👥 Всего анкет: {total_users}\n✅ Прошли все тесты: {tested_users}\n💞 Взаимных симпатий: {total_matches}"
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
    await callback.message.edit_text(
        "Отправь свое фото (одним сообщением с картинкой).\n\n"
        "🔮 Пожалуйста, используй **настоящее фото и имя**. Я ищу для тебя реального человека, а не маску.",
        parse_mode="Markdown"
    )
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
    await bot.send_message(ADMIN_ID, f"👤 **Новая анкета!**\nИмя: {data['name']}\nВозраст: {data['age']}\nГород: {data['city']}")
    await state.clear()

# --- РЕДАКТИРОВАНИЕ АНКЕТЫ ---
@dp.callback_query(F.data == "edit_profile")
async def edit_profile(callback: types.CallbackQuery, state: FSMContext):
    builder = InlineKeyboardBuilder()
    builder.button(text="Имя", callback_data="edit_name")
    builder.button(text="Возраст", callback_data="edit_age")
    builder.button(text="Город", callback_data="edit_city")
    builder.button(text="Фото", callback_data="edit_photo")
    builder.button(text="⬅️ Назад", callback_data="back_to_menu")
    builder.adjust(2, 2, 1)
    await callback.message.answer("Что ты хочешь изменить?", reply_markup=builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data == "edit_name")
async def edit_name(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Введи новое имя:")
    await state.set_state(Form.edit_name)
    await callback.answer()

@dp.message(Form.edit_name)
async def process_edit_name(message: types.Message, state: FSMContext):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE users SET name = %s WHERE user_id = %s", (message.text, message.from_user.id))
    conn.commit()
    release_conn(conn)
    await message.answer("Имя обновлено! 🌹", reply_markup=get_main_menu(message.from_user.id))
    await state.clear()

@dp.callback_query(F.data == "edit_age")
async def edit_age(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Введи новый возраст:")
    await state.set_state(Form.edit_age)
    await callback.answer()

@dp.message(Form.edit_age)
async def process_edit_age(message: types.Message, state: FSMContext):
    try:
        age = int(message.text)
        if age < 18:
            await message.answer("Твое сердце еще слишком юно для этого бота. 🌹 Приходи, когда повзрослеешь (18+).")
            await state.clear()
            return
    except:
        await message.answer("Введи цифрами...")
        return
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE users SET age = %s WHERE user_id = %s", (str(age), message.from_user.id))
    conn.commit()
    release_conn(conn)
    await message.answer("Возраст обновлен! 🌹", reply_markup=get_main_menu(message.from_user.id))
    await state.clear()

@dp.callback_query(F.data == "edit_city")
async def edit_city(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Введи новый город:")
    await state.set_state(Form.edit_city)
    await callback.answer()

@dp.message(Form.edit_city)
async def process_edit_city(message: types.Message, state: FSMContext):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE users SET city = %s WHERE user_id = %s", (message.text, message.from_user.id))
    conn.commit()
    release_conn(conn)
    await message.answer("Город обновлен! 🌹", reply_markup=get_main_menu(message.from_user.id))
    await state.clear()

@dp.callback_query(F.data == "edit_photo")
async def edit_photo(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Отправь новое фото:")
    await state.set_state(Form.edit_photo)
    await callback.answer()

@dp.message(Form.edit_photo, F.photo)
async def process_edit_photo(message: types.Message, state: FSMContext):
    photo_id = message.photo[-1].file_id
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE users SET photo_id = %s WHERE user_id = %s", (photo_id, message.from_user.id))
    conn.commit()
    release_conn(conn)
    await message.answer("Фото обновлено! 🌹", reply_markup=get_main_menu(message.from_user.id))
    await state.clear()

# --- ПРОФИЛЬ ---
@dp.callback_query(F.data == "menu_profile")
async def menu_profile(callback: types.CallbackQuery, state: FSMContext):
    if not is_profile_created(callback.from_user.id):
        await callback.message.answer("У тебя пока нет профиля. Нажми «📝 Заполнить анкету»!", reply_markup=get_main_menu(callback.from_user.id))
        await callback.answer()
        return
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name, age, city, photo_id FROM users WHERE user_id = %s", (callback.from_user.id,))
    user = cur.fetchone()
    release_conn(conn)
    text = f"Твой профиль:\nИмя: {user[0]}\nВозраст: {user[1]}\nГород: {user[2]}"
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Изменить данные", callback_data="edit_profile")
    builder.button(text="🗑 Удалить анкету", callback_data="delete_profile")
    builder.button(text="⬅️ Назад в меню", callback_data="back_to_menu")
    builder.adjust(1)
    if user[3]: await callback.message.answer_photo(photo=user[3], caption=text, reply_markup=builder.as_markup())
    else: await callback.message.answer(text, reply_markup=builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data == "delete_profile")
async def confirm_delete(callback: types.CallbackQuery, state: FSMContext):
    text = "Ты уверен, что хочешь удалить анкету? 🌹\n\nВозможно, твоя половинка уже ищет тебя."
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
    await callback.message.answer("Твоя анкета и все ответы удалены. 🌹")
    await callback.answer()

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
