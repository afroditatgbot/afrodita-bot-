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

# --- ПУЛ ПОДКЛЮЧЕНИЙ К POSTGRESQL ---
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
            b1q1 TEXT, b1q2 TEXT, b1q3 TEXT, b1q4 TEXT, b1q5 TEXT, b1q6 TEXT,
            b2q1 TEXT, b2q2 TEXT, b2q3 TEXT, b2q4 TEXT, b2q5 TEXT, b2q6 TEXT,
            b3q1 TEXT, b3q2 TEXT, b3q3 TEXT, b3q4 TEXT, b3q5 TEXT, b3q6 TEXT,
            b4q1 TEXT, b4q2 TEXT, b4q3 TEXT, b4q4 TEXT, b4q5 TEXT, b4q6 TEXT, b4q7 TEXT, b4q8 TEXT,
            b5q1 TEXT, b5q2 TEXT, b5q3 TEXT, b5q4 TEXT, b5q5 TEXT, b5q6 TEXT,
            b6q1 TEXT, b6q2 TEXT, b6q3 TEXT, b6q4 TEXT, b6q5 TEXT, b6q6 TEXT
        )
    ''')
    conn.commit()
    release_conn(conn)

# --- ВОПРОСЫ ---
QUESTIONS = {
    "block1": ["Я легко завожу новые знакомства.", "Мне часто тревожно, и я накручиваю себя по пустякам.", "Я предпочитаю спонтанность и риск.", "Я быстро обижаюсь на критику.", "Мне сложно долго быть в одиночестве.", "Я принимаю решения логикой, а не эмоциями."],
    "block2": ["Если партнер не отвечает, я паникую.", "Мне становится тесно, если партнер рядом 24/7.", "Я боюсь, что меня разлюбят.", "В конфликтах я ухожу в себя.", "Я легко прошу прощения и обсуждаю проблемы.", "Мне важно, чтобы партнер постоянно доказывал любовь."],
    "block3": ["Мне важнее объятия, чем слова поддержки.", "Любовь — это помощь в быту.", "Лучший подарок — время наедине.", "Я чувствую любовь через подарки.", "Без слов «я тебя люблю» отношения теряют смысл.", "Важно одинаковое понимание романтики."],
    "block4": ["Я почти всегда готов(а) к сексу, даже спонтанно.", "Мне комфортно, если секс 2-3 раза в неделю.", "Без секса неделю я чувствую дискомфорт.", "Я открыт(а) к экспериментам.", "Я предпочитаю классический секс.", "Мне интересен опыт с третьим человеком.", "Нормально, если партнер смотрит порно без меня.", "Я готов(а) обсуждать сексуальные фантазии."],
    "block5": ["В семье должен быть общий бюджет.", "У нас должен быть раздельный бюджет.", "Один человек должен контролировать финансы.", "Я готов(а) тратить время на уборку каждый день.", "Я хочу детей в ближайшие 2-3 года.", "Я за традиционные роли."],
    "block6": ["В выходные я предпочитаю активный отдых.", "Мне нравится проводить время в шумных компаниях.", "Я люблю творческие занятия.", "Я регулярно занимаюсь спортом.", "Я предпочитаю читать книги и смотреть документалки.", "Идеальный вечер — дома с партнером за фильмом."]
}

# --- УМНЫЙ АЛГОРИТМ ---
def find_best_match(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT gender, orientation, b1q1, b2q1, b3q1, b4q1, b5q1, b6q1 FROM users WHERE user_id = %s", (user_id,))
    me = cur.fetchone()
    if not me or me[2] is None:
        release_conn(conn)
        return None
    
    my_gender, my_orient = me[0], me[1]
    my_answers = me[2:]
    
    cur.execute("SELECT user_id, name, age, city, gender, orientation, b1q1, b2q1, b3q1, b4q1, b5q1, b6q1 FROM users WHERE user_id != %s AND b1q1 IS NOT NULL", (user_id,))
    others = cur.fetchall()
    
    best_match = None
    best_score = 0
    
    for other in others:
        o_gender, o_orient = other[4], other[5]
        if not is_compatible_orientation(my_gender, my_orient, o_gender, o_orient):
            continue
            
        o_answers = other[6:]
        matches = sum(1 for a, b in zip(my_answers, o_answers) if a == b)
        score = (matches / 6) * 100
        
        if score > best_score:
            best_score = score
            best_match = {"name": other[1], "age": other[2], "city": other[3], "score": score}
            
    release_conn(conn)
    return best_match

def is_compatible_orientation(g1, o1, g2, o2):
    if o1 == "Гетеро" and o2 == "Гетеро" and g1 == g2: return False
    if o1 == "Гомо" and o2 == "Гомо" and g1 != g2: return False
    return True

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

# --- МЕНЮ ---
def get_main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Заполнить анкету", callback_data="menu_anketa")
    builder.button(text="🧠 Пройти тесты", callback_data="menu_tests")
    builder.button(text="🔍 Найти пару", callback_data="menu_find")
    builder.button(text="👤 Мой профиль", callback_data="menu_profile")
    builder.adjust(1)
    return builder.as_markup()

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    welcome_text = (
        f"Приветствую, {message.from_user.first_name}! 🌹\n"
        "Я — Афродита, богиня любви.\n\n"
        "Я не ищу тебе «кого-нибудь». Я ищу того самого человека, с которым твои душа и разум зазвучат в унисон.\n\n"
        "🔮 Поиск требует времени. Возможно, твой человек ещё не зарегистрирован, но он уже на пути к тебе. Чтобы я начала поиски, заполни анкету и пройди тесты. Отвечай честно — я не терплю фальши.\n\n"
        "Выбери действие в меню ниже:"
    )
    await message.answer(welcome_text, reply_markup=get_main_menu())

def is_profile_created(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM users WHERE user_id = %s", (user_id,))
    user = cur.fetchone()
    release_conn(conn)
    return user is not None

# --- АНКЕТА (С ПРОВЕРКОЙ 18+) ---
@dp.callback_query(F.data == "menu_anketa")
async def menu_anketa(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Как тебя зовут?")
    await state.set_state(Form.name)
    await callback.answer()

@dp.message(Form.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Сколько тебе лет? (Только для 18+)")
    await state.set_state(Form.age)

@dp.message(Form.age)
async def process_age(message: types.Message, state: FSMContext):
    try:
        age = int(message.text)
        if age < 18:
            await message.answer("Прости, смертный, но я ищу пару только для совершеннолетних (18+). 🌹 Приходи, когда повзрослеешь.")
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
    
    await message.answer("Анкета с фото сохранена! Теперь можешь пройти тесты.", reply_markup=get_main_menu())
    await state.clear()

# --- ТЕСТЫ (С ПРОВЕРКОЙ АНКЕТЫ) ---
@dp.callback_query(F.data == "menu_tests")
async def menu_tests(callback: types.CallbackQuery, state: FSMContext):
    if not is_profile_created(callback.from_user.id):
        await callback.message.answer("Сначала покажи мне себя, смертный. 🌹 Заполни анкету (кнопка «📝 Заполнить анкету»), и тогда я открою тебе тайны тестов!", reply_markup=get_main_menu())
        await callback.answer()
        return

    builder = InlineKeyboardBuilder()
    builder.button(text="1. Темперамент", callback_data="start_b1")
    builder.button(text="2. Привязанность", callback_data="start_b2")
    builder.button(text="3. Языки любви", callback_data="start_b3")
    builder.button(text="4. Секс и Границы", callback_data="start_b4")
    builder.button(text="5. Ценности и Быт", callback_data="start_b5")
    builder.button(text="6. Хобби и Досуг", callback_data="start_b6")
    builder.adjust(2)
    await callback.message.edit_text("Выбери блок тестов:", reply_markup=builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data.startswith("start_b"))
async def start_block(callback: types.CallbackQuery, state: FSMContext):
    block_num = int(callback.data.replace("start_b", ""))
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
        
        await callback.message.answer(f"Блок {block} пройден! 🌟 Можешь пройти следующий блок или искать пару.", reply_markup=get_main_menu())
        await state.clear()

# --- ПОИСК ПАРЫ ---
@dp.callback_query(F.data == "menu_find")
async def menu_find(callback: types.CallbackQuery, state: FSMContext):
    if not is_profile_created(callback.from_user.id):
        await callback.message.answer("Сначала покажи мне себя, смертный. 🌹 Заполни анкету, и я начну искать твою судьбу.", reply_markup=get_main_menu())
        await callback.answer()
        return

    match = find_best_match(callback.from_user.id)
    
    if not match:
        await callback.message.answer(
            "Я просмотрела смертных, но пока не вижу достойного тебя. 🏛️\n\n"
            "Не спеши. Настоящая любовь не терпит суеты. Возможно, твоя половинка еще не заполнила анкету. Загляни позже или пройди оставшиеся тесты, чтобы я могла узнать тебя глубже.", 
            reply_markup=get_main_menu()
        )
    else:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT photo_id FROM users WHERE name = %s", (match['name'],))
        photo = cur.fetchone()
        release_conn(conn)
        
        text = (f"Я нашла для тебя человека! 🌹\n\n"
                f"Имя: {match['name']}\n"
                f"Возраст: {match['age']}\n"
                f"Город: {match['city']}\n\n"
                f"Ваша совместимость: {match['score']:.0f}%")
        
        if photo and photo[0]:
            await callback.message.answer_photo(photo=photo[0], caption=text, reply_markup=get_main_menu())
        else:
            await callback.message.answer(text, reply_markup=get_main_menu())
    await callback.answer()

# --- МОЙ ПРОФИЛЬ ---
@dp.callback_query(F.data == "menu_profile")
async def menu_profile(callback: types.CallbackQuery, state: FSMContext):
    if not is_profile_created(callback.from_user.id):
        await callback.message.answer("У тебя пока нет профиля. Нажми «📝 Заполнить анкету», чтобы создать его!", reply_markup=get_main_menu())
        await callback.answer()
        return

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name, age, city, photo_id FROM users WHERE user_id = %s", (callback.from_user.id,))
    user = cur.fetchone()
    release_conn(conn)
    
    text = f"Твой профиль:\nИмя: {user[0]}\nВозраст: {user[1]}\nГород: {user[2]}"
    if user[3]:
        await callback.message.answer_photo(photo=user[3], caption=text, reply_markup=get_main_menu())
    else:
        await callback.message.answer(text, reply_markup=get_main_menu())
    await callback.answer()

# --- ВЕБ-СЕРВЕР ДЛЯ RENDER (чтобы не засыпал) ---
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
