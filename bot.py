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
DATABASE_URL = "postgresql://neondb_owner:npg_jwDPFV4dWGR3@ep-lingering-smoke-bek0qffa-pooler.c-9.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
ADMIN_ID = 8875219736
CHANNEL_LINK = "https://t.me/afrofita_bot_news"
MATCH_THRESHOLD = 78.0
PAGE_SIZE = 10
# ==========================================

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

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
        "Я часто отталкиваю партнера, когда он становится ближе."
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
        "Я почти всегда готов(а) к близости, даже спонтанно.",
        "Мне комфортно, если интимная близость происходит 2-3 раза в неделю.",
        "Для меня близость — это важная потребность, и если ее нет неделю, я чувствую дискомфорт.",
        "Я открыт(а) к экспериментам в постели (игрушки, ролевые игры).",
        "Мне ближе классический формат близости без сложных экспериментов.",
        "Мне может быть интересен опыт с третьим человеком, если партнер будет полностью не против.",
        "Я считаю нормальным, если партнер смотрит контент для взрослых наедине с собой.",
        "Я готов(а) спокойно обсуждать свои фантазии и желания с партнером.",
        "Для меня измена — это абсолютное табу, без исключений.",
        "Я считаю, что секс — это не главное в отношениях, важнее душевная близость."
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

BLOCK_WEIGHTS = {1: 0.16, 2: 0.26, 3: 0.10, 4: 0.18, 5: 0.24, 6: 0.06}
BLOCK_TITLES = {1: "Темперамент", 2: "Привязанность", 3: "Языки любви", 4: "Близость", 5: "Ценности", 6: "Досуг"}
SCALE = {"yes": 5, "rather_yes": 4, "neutral": 3, "rather_no": 2, "no": 1}

db_pool = None

def get_conn():
    return db_pool.getconn()

def release_conn(conn):
    if conn and db_pool:
        try:
            db_pool.putconn(conn)
        except Exception as e:
            logging.error(f"Ошибка возврата соединения: {e}")

def init_db():
    global db_pool
    db_pool = psycopg2.pool.SimpleConnectionPool(1, 20, DATABASE_URL)
    question_cols = []
    for b in range(1, 7):
        for q in range(1, len(QUESTIONS[f"block{b}"]) + 1):
            question_cols.append(f"b{b}q{q} TEXT")
    question_cols_sql = ",\n            ".join(question_cols)
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS users (
                    user_id BIGINT PRIMARY KEY,
                    name TEXT, age TEXT, city TEXT,
                    gender TEXT, orientation TEXT, photo_id TEXT,
                    {question_cols_sql}
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS matches (
                    id SERIAL PRIMARY KEY,
                    user1_id BIGINT NOT NULL,
                    user2_id BIGINT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    UNIQUE (user1_id, user2_id)
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS skipped_pairs (
                    user_id BIGINT NOT NULL,
                    skipped_user_id BIGINT NOT NULL,
                    PRIMARY KEY (user_id, skipped_user_id)
                )
            """)
            normalize_match_rows(cur)
        conn.commit()
    except Exception as e:
        if conn: conn.rollback()
        logging.error(f"Ошибка инициализации таблиц: {e}")
        raise
    finally:
        release_conn(conn)

def canonical_pair(a, b):
    return (a, b) if a < b else (b, a)

def agreed_users(rows):
    agreed = set()
    for u1, u2, status in rows:
        if status == "both_yes":
            agreed.update((u1, u2))
        elif status == "user1_yes":
            agreed.add(u1)
        elif status == "user2_yes":
            agreed.add(u2)
    return agreed

def status_from_agreed(lo, hi, agreed):
    if lo in agreed and hi in agreed:
        return "both_yes"
    if lo in agreed:
        return "user1_yes"
    if hi in agreed:
        return "user2_yes"
    return "pending"

def normalize_match_rows(cur):
    cur.execute("SELECT user1_id, user2_id, status FROM matches")
    grouped = {}
    for u1, u2, status in cur.fetchall():
        lo, hi = canonical_pair(u1, u2)
        grouped.setdefault((lo, hi), []).append((u1, u2, status))
    cur.execute("DELETE FROM matches")
    for (lo, hi), rows in grouped.items():
        status = status_from_agreed(lo, hi, agreed_users(rows))
        cur.execute(
            "INSERT INTO matches (user1_id, user2_id, status) VALUES (%s, %s, %s)",
            (lo, hi, status),
        )

def lock_match(cur, a, b):
    lo, hi = canonical_pair(a, b)
    cur.execute(
        "SELECT user1_id, user2_id, status FROM matches WHERE user1_id = %s AND user2_id = %s FOR UPDATE",
        (hi, lo),
    )
    reverse = cur.fetchone()
    cur.execute(
        "SELECT user1_id, user2_id, status FROM matches WHERE user1_id = %s AND user2_id = %s FOR UPDATE",
        (lo, hi),
    )
    direct = cur.fetchone()
    rows = [row for row in (reverse, direct) if row]
    agreed = agreed_users(rows)
    if reverse:
        cur.execute("DELETE FROM matches WHERE user1_id = %s AND user2_id = %s", (hi, lo))
    status = status_from_agreed(lo, hi, agreed)
    if not direct:
        cur.execute(
            "INSERT INTO matches (user1_id, user2_id, status) VALUES (%s, %s, %s) ON CONFLICT (user1_id, user2_id) DO NOTHING",
            (lo, hi, status),
        )
        cur.execute(
            "SELECT user1_id, user2_id, status FROM matches WHERE user1_id = %s AND user2_id = %s FOR UPDATE",
            (lo, hi),
        )
        direct = cur.fetchone()
        if direct:
            agreed = agreed_users([row for row in (reverse, direct) if row])
            status = status_from_agreed(lo, hi, agreed)
    if direct:
        cur.execute(
            "UPDATE matches SET status = %s WHERE user1_id = %s AND user2_id = %s",
            (status, lo, hi),
        )
    return lo, hi, agreed

def question_columns():
    cols = []
    for b in range(1, 7):
        for q in range(1, len(QUESTIONS[f"block{b}"]) + 1):
            cols.append(f"b{b}q{q}")
    return cols

def split_blocks(answers):
    blocks = {}
    idx = 0
    for b in range(1, 7):
        size = len(QUESTIONS[f"block{b}"])
        blocks[b] = answers[idx:idx + size]
        idx += size
    return blocks

def load_person(user_id):
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cols = ", ".join(question_columns())
            cur.execute(
                f"SELECT name, age, city, photo_id, {cols} FROM users WHERE user_id = %s",
                (user_id,),
            )
            row = cur.fetchone()
        if not row:
            return None
        answers = row[4:]
        if not is_row_all_tests_passed(answers):
            return None
        return {
            "user_id": user_id,
            "name": row[0],
            "age": row[1],
            "city": row[2],
            "photo_id": row[3],
            "blocks": split_blocks(answers),
        }
    finally:
        release_conn(conn)

def is_profile_created(user_id):
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT name FROM users WHERE user_id = %s", (user_id,))
            return cur.fetchone() is not None
    finally:
        release_conn(conn)

def is_block_passed(user_id, block):
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(f"SELECT b{block}q1 FROM users WHERE user_id = %s", (user_id,))
            row = cur.fetchone()
        return row is not None and row[0] is not None
    finally:
        release_conn(conn)

def get_passed_blocks_count(user_id):
    return sum(1 for b in range(1, 7) if is_block_passed(user_id, b))

def is_all_tests_passed(user_id):
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("""
                SELECT b1q10, b2q10, b3q8, b4q10, b5q8, b6q8
                FROM users WHERE user_id = %s
            """, (user_id,))
            row = cur.fetchone()
        if not row: return False
        return all(val is not None for val in row)
    finally:
        release_conn(conn)

def is_row_all_tests_passed(row_values):
    if not row_values or len(row_values) < 54: return False
    return all(row_values[i] is not None for i in [9, 19, 27, 37, 45, 53])

def is_orientation_compatible(gender_a, orient_a, gender_b, orient_b):
    if not gender_a or not orient_a or not gender_b or not orient_b:
        return True
    def attracted_to(g, o):
        if o == "orient_bi": return {"gender_male", "gender_female"}
        if o == "orient_hetero": return {"gender_female"} if g == "gender_male" else {"gender_male"}
        if o == "orient_homo": return {g}
        return {"gender_male", "gender_female"}
    return (gender_b in attracted_to(gender_a, orient_a)) and (gender_a in attracted_to(gender_b, orient_b))

def _clamp(v): return 0.0 if v < 0 else (100.0 if v > 100 else float(v))
def _nums(a): return [SCALE.get(x) for x in a]
def _mean(v):
    p = [x for x in v if x is not None]
    return sum(p) / len(p) if p else None
def _clash(x, y, hi=4, lo=2):
    if x is None or y is None: return False
    return (x >= hi and y <= lo) or (y >= hi and x <= lo)

def score_block_temperament(a, b):
    n1, n2 = _mean(a[4:8]), _mean(b[4:8])
    e1, e2 = _mean(a[0:4]), _mean(b[0:4])
    i1, i2 = _mean(a[8:10]), _mean(b[8:10])
    neuroticism = 50.0 if (n1 is None or n2 is None) else 100 - max(0, max(n1, n2) - 1.4) * 22 - abs(n1 - n2) * 6
    extraversion = 50.0 if (e1 is None or e2 is None) else 100 - abs(e1 - e2) * 24
    impulsivity = 50.0 if (i1 is None or i2 is None) else 100 - max(0, max(i1, i2) - 2.4) * 18 - abs(i1 - i2) * 10
    return _clamp(neuroticism * 0.48 + extraversion * 0.32 + impulsivity * 0.20), {
        "both_neurotic": n1 is not None and n2 is not None and min(n1, n2) >= 4
    }

def score_block_attachment(a, b):
    anx1, anx2 = _mean(a[0:5]), _mean(b[0:5])
    av1, av2 = _mean(a[5:10]), _mean(b[5:10])
    if None in (anx1, anx2, av1, av2): return 50.0, {"trap": False}
    def security(anx, av):
        strain = (max(0, anx - 1.6) + max(0, av - 1.6)) / 2
        return max(0.0, 1 - strain / 2.6)
    weaker = min(security(anx1, av1), security(anx2, av2))
    score = 32 + weaker * 68
    trap = (anx1 >= 3.3 and av2 >= 3.3) or (anx2 >= 3.3 and av1 >= 3.3)
    if trap: score *= 0.38
    elif min(anx1, anx2) >= 3.5: score *= 0.52
    elif min(av1, av2) >= 3.5: score *= 0.60
    return _clamp(score), {"trap": trap}

def score_block_love(a, b):
    fits = []
    misses = 0
    for i in range(8):
        v1, v2 = a[i], b[i]
        if v1 is None or v2 is None:
            fits.append(0.0); continue
        hi, lo = max(v1, v2), min(v1, v2)
        if hi >= 4 and lo <= 2: fits.append(-1.0); misses += 1
        elif hi >= 4 and lo >= 4: fits.append(0.45)
        elif hi <= 2 and lo <= 2: fits.append(0.05)
        elif abs(v1 - v2) <= 1: fits.append(0.1)
        else: fits.append(-0.25)
    return _clamp(60 + (sum(fits) / len(fits)) * 40 - misses * 12)

def score_block_intimacy(a, b):
    desire1 = _mean((a[0], a[2]))
    desire2 = _mean((b[0], b[2]))
    if desire1 is None or desire2 is None: desire = 50.0
    else:
        desire = 100 - abs(desire1 - desire2) * 26
        if a[9] is not None and a[9] >= 4 and desire2 >= 4 and desire1 <= 3: desire -= 12
        if b[9] is not None and b[9] >= 4 and desire1 >= 4 and desire2 <= 3: desire -= 12
    def pole(op, cl):
        return None if (op is None or cl is None) else op - cl
    p1, p2 = pole(a[3], a[4]), pole(b[3], b[4])
    openness = 60.0 if (p1 is None or p2 is None) else 100 - abs(p1 - p2) * 14
    if _clash(a[5], b[5]): third = 10.0; third_clash = True
    elif a[5] is not None and b[5] is not None and abs(a[5] - b[5]) <= 1: third = 82.0; third_clash = False
    else: third = 48.0; third_clash = False
    if _clash(a[6], b[6]): porn = 30.0
    elif a[6] is not None and b[6] is not None and abs(a[6] - b[6]) <= 1: porn = 80.0
    else: porn = 55.0
    if _clash(a[7], b[7]): talk = 28.0
    elif a[7] is not None and b[7] is not None and min(a[7], b[7]) >= 4: talk = 84.0
    elif a[7] is not None and b[7] is not None and max(a[7], b[7]) <= 2: talk = 76.0
    else: talk = 58.0
    cheating_clash = _clash(a[8], b[8])
    if cheating_clash: cheating = 8.0
    elif a[8] is not None and b[8] is not None and min(a[8], b[8]) >= 4: cheating = 90.0
    elif a[8] is not None and b[8] is not None and max(a[8], b[8]) <= 2: cheating = 70.0
    else: cheating = 50.0
    frequency = 60.0 if (a[1] is None or b[1] is None) else 100 - abs(a[1] - b[1]) * 22
    score = desire * 0.30 + frequency * 0.14 + openness * 0.12 + third * 0.14 + porn * 0.06 + talk * 0.08 + cheating * 0.16
    flags = {"cheating": cheating_clash, "third": third_clash, "desire": False}
    if desire1 is not None and desire2 is not None and abs(desire1 - desire2) >= 2.5:
        flags["desire"] = True; score = min(score, 34)
    if cheating_clash: score = min(score, 30)
    if third_clash: score = min(score, 42)
    return _clamp(score), flags

def _same_choice(v1, v2):
    if v1 is None or v2 is None: return 50.0
    if _clash(v1, v2): return 18.0
    if (v1 >= 4 and v2 >= 4) or (v1 <= 2 and v2 <= 2): return 90.0
    if abs(v1 - v2) <= 1: return 74.0
    return 46.0

def score_block_values(a, b):
    if None in (a[0], a[1], b[0], b[1]): budget = 50.0
    else:
        ax1, ax2 = a[0] - a[1], b[0] - b[1]
        budget = max(0.0, 100 - abs(ax1 - ax2) * 14)
        if ax1 * ax2 < 0 and abs(ax1) >= 2 and abs(ax2) >= 2: budget = min(budget, 28)
    if None in (a[2], b[2]): control = 50.0
    elif a[2] <= 2 and b[2] <= 2: control = 88.0
    elif a[2] >= 4 and b[2] >= 4: control = 52.0
    elif _clash(a[2], b[2]): control = 24.0
    else: control = 64.0
    if None in (a[3], b[3]): chores = 50.0
    elif a[3] >= 4 and b[3] >= 4: chores = 90.0
    elif a[3] <= 2 and b[3] <= 2: chores = 38.0
    elif _clash(a[3], b[3]): chores = 28.0
    else: chores = 60.0
    kids_veto = _clash(a[4], b[4])
    if a[4] is None or b[4] is None: kids = 50.0
    elif kids_veto: kids = 6.0
    elif (a[4] >= 4 and b[4] >= 4) or (a[4] <= 2 and b[4] <= 2): kids = 94.0
    elif abs(a[4] - b[4]) <= 1: kids = 72.0
    else: kids = 40.0
    roles = _same_choice(a[5], b[5])
    career = _same_choice(a[6], b[6])
    if a[7] is None or b[7] is None: support = 55.0
    elif a[7] <= 2 and b[7] <= 2: support = 58.0
    else: support = max(30.0, 100 - abs(a[7] - b[7]) * 14)
    score = budget * 0.18 + control * 0.08 + chores * 0.12 + kids * 0.30 + roles * 0.14 + career * 0.12 + support * 0.06
    return _clamp(score), {"kids": kids_veto}

def score_block_hobbies(a, b):
    def outgoing(vals):
        if None in (vals[0], vals[1], vals[5]): return None
        return (vals[0] + vals[1]) / 2 - vals[5]
    s1, s2 = outgoing(a), outgoing(b)
    lifestyle = 55.0 if (s1 is None or s2 is None) else 100 - abs(s1 - s2) * 18
    shared = sum(1 for i in (2, 3, 4, 6) if a[i] is not None and b[i] is not None and a[i] >= 4 and b[i] >= 4)
    meta_high = (a[7] is not None and b[7] is not None and a[7] >= 4 and b[7] >= 4)
    if meta_high and shared == 0: lifestyle -= 16
    elif shared: lifestyle += shared * 3
    clash = s1 is not None and s2 is not None and abs(s1 - s2) >= 4.5
    return _clamp(lifestyle), {"lifestyle": clash}

def compute_match(me_blocks, other_blocks):
    numbered = {b: (_nums(me_blocks[b]), _nums(other_blocks[b])) for b in range(1, 7)}
    temperament, temp_flags = score_block_temperament(*numbered[1])
    attachment, attachment_flags = score_block_attachment(*numbered[2])
    intimacy, intimacy_flags = score_block_intimacy(*numbered[4])
    values, value_flags = score_block_values(*numbered[5])
    hobbies, hobby_flags = score_block_hobbies(*numbered[6])
    blocks = {1: temperament, 2: attachment, 3: score_block_love(*numbered[3]), 4: intimacy, 5: values, 6: hobbies}
    total = sum(blocks[b] * BLOCK_WEIGHTS[b] for b in range(1, 7))
    if attachment_flags["trap"]: total *= 0.72
    if temp_flags["both_neurotic"]: total *= 0.82
    if hobby_flags["lifestyle"]: total *= 0.78
    if value_flags["kids"]: total = min(total, 40)
    if intimacy_flags["cheating"]: total = min(total, 45)
    if intimacy_flags["desire"]: total *= 0.80
    if intimacy_flags["third"]: total *= 0.80
    return {"score": _clamp(total), "blocks": blocks}

def format_block_lines(blocks):
    lines = [f"{BLOCK_TITLES[b]}: {blocks[b]:.0f}%" for b in range(1, 7)]
    weak = [BLOCK_TITLES[b] for b in range(1, 7) if blocks[b] < 55]
    if weak: lines.append("Слабее всего: " + ", ".join(weak))
    return "\n".join(lines)

def find_all_matches(user_id):
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cols = []
            for b in range(1, 7):
                for q in range(1, len(QUESTIONS[f"block{b}"]) + 1):
                    cols.append(f"b{b}q{q}")
            cols_str = ", ".join(cols)
            cur.execute(f"SELECT gender, orientation, {cols_str} FROM users WHERE user_id = %s", (user_id,))
            me = cur.fetchone()
            if not me: return []
            my_gender, my_orient = me[0], me[1]
            my_answers = me[2:]
            if not is_row_all_tests_passed(my_answers): return []
            cur.execute(f"SELECT user_id, name, age, city, gender, orientation, photo_id, {cols_str} FROM users WHERE user_id != %s", (user_id,))
            others = cur.fetchall()
            cur.execute("SELECT user1_id, user2_id FROM matches WHERE user1_id = %s OR user2_id = %s", (user_id, user_id))
            matched_rows = cur.fetchall()
            excluded_ids = set()
            for u1, u2 in matched_rows:
                excluded_ids.add(u2 if u1 == user_id else u1)
            cur.execute("SELECT skipped_user_id FROM skipped_pairs WHERE user_id = %s", (user_id,))
            for (sk_id,) in cur.fetchall(): excluded_ids.add(sk_id)
        me_blocks = {}
        idx = 0
        for b in range(1, 7):
            me_blocks[b] = my_answers[idx:idx + len(QUESTIONS[f"block{b}"])]
            idx += len(QUESTIONS[f"block{b}"])
        candidates = []
        for other in others:
            other_id, other_name, other_age, other_city, other_gender, other_orient, other_photo = other[:7]
            if other_id in excluded_ids: continue
            other_answers = other[7:]
            if not is_row_all_tests_passed(other_answers): continue
            if not is_orientation_compatible(my_gender, my_orient, other_gender, other_orient): continue
            other_blocks = {}
            idx = 0
            for b in range(1, 7):
                other_blocks[b] = other_answers[idx:idx + len(QUESTIONS[f"block{b}"])]
                idx += len(QUESTIONS[f"block{b}"])
            detail = compute_match(me_blocks, other_blocks)
            score = detail["score"]
            if score >= MATCH_THRESHOLD:
                candidates.append({"user_id": other_id, "name": other_name, "age": other_age, "city": other_city, "photo_id": other_photo, "score": score, "blocks": detail["blocks"]})
        candidates.sort(key=lambda x: x["score"], reverse=True)
        return candidates
    finally:
        release_conn(conn)

def find_best_match(user_id):
    matches_list = find_all_matches(user_id)
    return matches_list[0] if matches_list else None

def check_compatibility_with_admin(target_id):
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cols = []
            for b in range(1, 7):
                for q in range(1, len(QUESTIONS[f"block{b}"]) + 1):
                    cols.append(f"b{b}q{q}")
            cols_str = ", ".join(cols)
            cur.execute(f"SELECT {cols_str} FROM users WHERE user_id = %s", (ADMIN_ID,))
            admin_row = cur.fetchone()
            cur.execute(f"SELECT {cols_str} FROM users WHERE user_id = %s", (target_id,))
            target_row = cur.fetchone()
        if not admin_row or not target_row: return None
        admin_blocks = {}
        target_blocks = {}
        idx = 0
        for b in range(1, 7):
            admin_blocks[b] = admin_row[idx:idx + len(QUESTIONS[f"block{b}"])]
            target_blocks[b] = target_row[idx:idx + len(QUESTIONS[f"block{b}"])]
            idx += len(QUESTIONS[f"block{b}"])
        return compute_match(admin_blocks, target_blocks)
    finally:
        release_conn(conn)

async def send_candidate_card(target_message: types.Message, candidate: dict, position: int, total: int):
    header = (
        f"Я нашла для тебя подходящих людей: **{total}** 🌹\n"
        f"Кандидат **#{position} из {total}**:\n\n"
        f"Имя: {candidate['name']}\n"
        f"Возраст: {candidate['age']}\n"
        f"Город: {candidate['city']}\n\n"
        f"Совместимость: **{candidate['score']:.0f}%**\n"
        f"{format_block_lines(candidate['blocks'])}"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="❤️ Хочу пообщаться", callback_data=f"accept_match_{candidate['user_id']}")
    builder.button(text="⏭ Следующий", callback_data=f"skip_match_{candidate['user_id']}")
    builder.button(text="⬅️ В меню", callback_data="back_to_menu")
    builder.adjust(1)
    if candidate.get("photo_id"):
        await target_message.answer_photo(photo=candidate["photo_id"], caption=header, parse_mode="Markdown", reply_markup=builder.as_markup())
    else:
        await target_message.answer(header, parse_mode="Markdown", reply_markup=builder.as_markup())

async def check_and_notify_match(user_id):
    conn = None
    try:
        candidates = find_all_matches(user_id)
        if not candidates: return False
        top_match = candidates[0]
        total = len(candidates)
        text = (
            f"Я нашла для тебя подходящих людей: **{total}**! 🌹\n"
            f"Начинаю с самого приоритетного (#1 из {total}):\n\n"
            f"Имя: {top_match['name']}\n"
            f"Возраст: {top_match['age']}\n"
            f"Город: {top_match['city']}\n\n"
            f"Совместимость: **{top_match['score']:.0f}%**\n"
            f"{format_block_lines(top_match['blocks'])}\n\n"
            f"Хочешь отправить запрос на общение?"
        )
        builder = InlineKeyboardBuilder()
        builder.button(text="❤️ Хочу пообщаться", callback_data=f"accept_match_{top_match['user_id']}")
        builder.button(text="⏭ Следующий", callback_data=f"skip_match_{top_match['user_id']}")
        builder.button(text="❌ В меню", callback_data="back_to_menu")
        builder.adjust(1)
        if top_match.get("photo_id"):
            await bot.send_photo(user_id, photo=top_match["photo_id"], caption=text, parse_mode="Markdown", reply_markup=builder.as_markup())
        else:
            await bot.send_message(user_id, text, parse_mode="Markdown", reply_markup=builder.as_markup())
        return True
    except Exception as e:
        if conn: conn.rollback()
        logging.error(f"ОШИБКА В check_and_notify_match: {e}")
        return False
    finally:
        release_conn(conn)

async def send_person_card(chat_id, person, text, buttons):
    builder = InlineKeyboardBuilder()
    for title, data in buttons:
        if data.startswith("url:"):
            builder.button(text=title, url=data[4:])
        else:
            builder.button(text=title, callback_data=data)
    builder.adjust(1)
    if person.get("photo_id"):
        await bot.send_photo(chat_id, photo=person["photo_id"], caption=text, parse_mode="Markdown", reply_markup=builder.as_markup())
    else:
        await bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=builder.as_markup())

async def notify_others_about(new_user_id):
    person = load_person(new_user_id)
    if not person:
        return
    try:
        matches = find_all_matches(new_user_id)
    except Exception as e:
        logging.error(f"Не смогла собрать пары для уведомления: {e}")
        return
    for match in matches:
        text = (
            f"Появился новый человек, который тебе подходит. 🌹\n\n"
            f"Имя: {person['name']}\n"
            f"Возраст: {person['age']}\n"
            f"Город: {person['city']}\n\n"
            f"Совместимость: **{match['score']:.0f}%**\n"
            f"{format_block_lines(match['blocks'])}\n\n"
            f"Хочешь отправить запрос на общение?"
        )
        buttons = [
            ("❤️ Хочу пообщаться", f"accept_match_{new_user_id}"),
            ("⏭ Не сейчас", f"skip_match_{new_user_id}"),
            ("⬅️ В меню", "back_to_menu"),
        ]
        try:
            await send_person_card(match["user_id"], person, text, buttons)
        except Exception as e:
            logging.error(f"Не отправилось уведомление {match['user_id']}: {e}")

class Form(StatesGroup):
    name = State(); age = State(); city = State()
    gender = State(); orientation = State(); photo = State()
    for b in range(1, 7):
        for q in range(1, len(QUESTIONS[f"block{b}"]) + 1):
            locals()[f"b{b}q{q}"] = State()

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
    async def send_users_list(target_message: types.Message, page: int = 1):
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT user_id, name, age, city, photo_id FROM users ORDER BY user_id")
            users = cur.fetchall()
    finally:
        release_conn(conn)
    total = len(users)
    if total == 0:
        await target_message.answer("В базе пока нет анкет.")
        return
    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    page = max(1, min(page, total_pages))
    start = (page - 1) * PAGE_SIZE
    page_users = users[start:start + PAGE_SIZE]
    text = f"📋 **Список анкет** (страница {page}/{total_pages}, всего: {total})\n\nВыбери человека:"
    builder = InlineKeyboardBuilder()
    for u in page_users:
        uid, name, age, city, _ = u
        builder.button(text=f"{name} ({age}, {city})", callback_data=f"admin_user_{uid}")
    builder.adjust(1)
    nav = []
    if page > 1: nav.append(("⬅️ Назад", f"admin_page_{page-1}"))
    if page < total_pages: nav.append(("➡️ Далее", f"admin_page_{page+1}"))
    for text_btn, cb in nav:
        builder.button(text=text_btn, callback_data=cb)
    builder.button(text="⬅️ В меню", callback_data="back_to_menu")
    builder.adjust(1)
    await target_message.answer(text, parse_mode="Markdown", reply_markup=builder.as_markup())

@dp.message(Command("peoplecheck"))
async def cmd_peoplecheck(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав для этой команды. 🌹")
        return
    await send_users_list(message, page=1)

@dp.callback_query(F.data.startswith("admin_page_"))
async def admin_page(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет прав.", show_alert=True)
        return
    page = int(callback.data.replace("admin_page_", ""))
    await send_users_list(callback.message, page=page)
    await callback.answer()

@dp.callback_query(F.data.startswith("admin_user_"))
async def admin_open_user(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет прав.", show_alert=True)
        return
    uid = int(callback.data.replace("admin_user_", ""))
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT user_id, name, age, city, photo_id FROM users WHERE user_id = %s", (uid,))
            user = cur.fetchone()
    finally:
        release_conn(conn)
    if not user:
        await callback.answer("Анкета не найдена.", show_alert=True)
        return
    tests_passed = is_all_tests_passed(uid) and get_passed_blocks_count(uid) == 6
    passed_count = get_passed_blocks_count(uid)
    status_line = "✅ Тесты пройдены" if tests_passed else f"⚠️ Тесты не пройдены (блоков: {passed_count} из 6)"
    text = f"Анкета:\nИмя: {user[1]}\nВозраст: {user[2]}\nГород: {user[3]}\n{status_line}"
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 Посмотреть ответы", callback_data=f"admin_view_{uid}")
    builder.button(text="💘 Совместимость со мной", callback_data=f"admin_comp_{uid}")
    builder.button(text="🔮 Пророчество", callback_data=f"admin_prophecy_{uid}")
    if not tests_passed:
        builder.button(text="📢 Напомнить", callback_data=f"admin_remind_{uid}")
    builder.button(text="❤️ Написать", url=f"tg://user?id={uid}")
    builder.button(text="🗑 Удалить", callback_data=f"admin_del_{uid}")
    builder.button(text="⬅️ К списку", callback_data="admin_page_1")
    builder.adjust(1, 1, 1, 1, 1, 1)
    if user[4]:
        await callback.message.answer_photo(photo=user[4], caption=text, reply_markup=builder.as_markup())
    else:
        await callback.message.answer(text, reply_markup=builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data.startswith("admin_remind_"))
async def admin_remind(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет прав.", show_alert=True)
        return
    target_id = int(callback.data.replace("admin_remind_", ""))
    remind_text = (
        "🔮 **Напоминание от Афродиты**\n\n"
        "Смертный, я вижу твою анкету, но ты так и не прошёл все тесты. "
        "Я не смогу найти тебе пару, пока не узнаю тебя до конца. "
        "Пожалуйста, заверши тестирование — это важно для твоей судьбы."
    )
    try:
        await bot.send_message(target_id, remind_text, parse_mode="Markdown")
        await callback.message.answer("✅ Напоминание отправлено.")
    except Exception as e:
        await callback.message.answer(f"❌ Не удалось отправить: {e}")
    await callback.answer()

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
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cols = []
            for b in range(1, 7):
                for q in range(1, len(QUESTIONS[f"block{b}"]) + 1):
                    cols.append(f"b{b}q{q}")
            cols_str = ", ".join(cols)
            cur.execute(f"SELECT {cols_str} FROM users WHERE user_id = %s", (target_id,))
            row = cur.fetchone()
    finally:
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
            if (q + 1) % 4 == 0: text += "\n"
        text += "\n\n"
        idx += len(QUESTIONS[f"block{b}"])
    if len(text) > 4000:
        for i in range(0, len(text), 4000):
            await callback.message.answer(text[i:i + 4000], parse_mode="Markdown")
    else:
        await callback.message.answer(text, parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data.startswith("admin_comp_"))
async def admin_comp_with_me(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет прав.", show_alert=True)
        return
    target_id = int(callback.data.replace("admin_comp_", ""))
    result = check_compatibility_with_admin(target_id)
    if result is None:
        await callback.answer("Недостаточно данных для расчета.", show_alert=True)
        return
    text = f"💘 Общая совместимость: **{result['score']:.0f}%**\n\n{format_block_lines(result['blocks'])}"
    await callback.message.answer(text, parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data.startswith("admin_del_"))
async def admin_delete_user(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет прав.", show_alert=True)
        return
    target_id = int(callback.data.replace("admin_del_", ""))
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE user_id = %s", (target_id,))
            cur.execute("DELETE FROM matches WHERE user1_id = %s OR user2_id = %s", (target_id, target_id))
            cur.execute("DELETE FROM skipped_pairs WHERE user_id = %s OR skipped_user_id = %s", (target_id, target_id))
        conn.commit()
    except Exception as e:
        if conn: conn.rollback()
        logging.error(f"Ошибка удаления анкеты админом: {e}")
        await callback.answer("Ошибка при удалении.", show_alert=True)
        return
    finally:
        release_conn(conn)
    await callback.message.answer(f"Анкета {target_id} успешно удалена. 🗑")
    await callback.answer("Удалено!")
    await send_users_list(callback.message, page=1)

@dp.message(Command("afroditainfo"))
async def cmd_info(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM users")
            total_users = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM users WHERE b1q10 IS NOT NULL AND b2q10 IS NOT NULL AND b3q8 IS NOT NULL AND b4q10 IS NOT NULL AND b5q8 IS NOT NULL AND b6q8 IS NOT NULL")
            tested_users = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM matches WHERE status = 'both_yes'")
            total_matches = cur.fetchone()[0]
    finally:
        release_conn(conn)
    text = f"📊 **Статистика Афродиты:**\n\n👥 Всего анкет: {total_users}\n✅ Прошли все тесты: {tested_users}\n💞 Взаимных симпатий: {total_matches}"
    await message.answer(text, parse_mode="Markdown")

@dp.message(Command("match"))
async def cmd_match(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("""
                SELECT m.status,
                       u1.name, u1.age, u1.city, m.user1_id,
                       u2.name, u2.age, u2.city, m.user2_id
                FROM matches m
                LEFT JOIN users u1 ON u1.user_id = m.user1_id
                LEFT JOIN users u2 ON u2.user_id = m.user2_id
                ORDER BY CASE m.status WHEN 'both_yes' THEN 0 ELSE 1 END, m.id DESC
            """)
            rows = cur.fetchall()
    finally:
        release_conn(conn)
    if not rows:
        await message.answer("Матчей пока нет.")
        return
    labels = {
        "both_yes": "взаимно",
        "pending": "запрос ещё никто не подтвердил",
        "user1_yes": "ждёт ответ второго",
        "user2_yes": "ждёт ответ первого",
    }
    lines = []
    for status, n1, a1, c1, id1, n2, a2, c2, id2 in rows:
        left = f"{n1 or id1}, {a1 or '—'}, {c1 or '—'}"
        right = f"{n2 or id2}, {a2 or '—'}, {c2 or '—'}"
        who = labels.get(status, status)
        if status == "user1_yes":
            who = f"согласился {n1 or id1}, ждёт {n2 or id2}"
        elif status == "user2_yes":
            who = f"согласился {n2 or id2}, ждёт {n1 or id1}"
        lines.append(f"{left}\n↔ {right}\n{who}\n")
    text = "Матчи:\n\n" + "\n".join(lines)
    for i in range(0, len(text), 4000):
        await message.answer(text[i:i + 4000])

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
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (user_id, name, age, city, gender, orientation, photo_id) VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT (user_id) DO UPDATE SET name = EXCLUDED.name, age = EXCLUDED.age, city = EXCLUDED.city, gender = EXCLUDED.gender, orientation = EXCLUDED.orientation, photo_id = EXCLUDED.photo_id",
                (message.from_user.id, data['name'], data['age'], data['city'], data['gender'], data['orientation'], photo_id)
            )
        conn.commit()
    except Exception as e:
        if conn: conn.rollback()
        logging.error(f"Ошибка сохранения анкеты: {e}")
        await message.answer("Не удалось сохранить анкету, попробуй ещё раз.")
        return
    finally:
        release_conn(conn)
    await message.answer("Анкета с фото сохранена! Теперь можешь пройти тесты.", reply_markup=get_main_menu(message.from_user.id))
    await bot.send_message(ADMIN_ID, f"👤 **Новая анкета!**\nИмя: {data['name']}\nВозраст: {data['age']}\nГород: {data['city']}")
    await state.clear()

@dp.callback_query(F.data == "menu_tests")
async def menu_tests(callback: types.CallbackQuery, state: FSMContext):
    if not is_profile_created(callback.from_user.id):
        await callback.message.answer("Сначала покажи мне себя, смертный. 🌹 Заполни анкету!", reply_markup=get_main_menu(callback.from_user.id))
        await callback.answer()
        return
    if is_all_tests_passed(callback.from_user.id):
        await callback.message.answer("Я уже знаю о твоем темпераменте, сексе, любимых хобби и ценностях. 🌹\nТесты нельзя проходить дважды.", reply_markup=get_main_menu(callback.from_user.id))
        await callback.answer()
        return
    builder = InlineKeyboardBuilder()
    block_names = {1: "1. Темперамент", 2: "2. Привязанность", 3: "3. Языки любви", 4: "4. Секс", 5: "5. Ценности", 6: "6. Хобби"}
    has_available = False
    for b in range(1, 7):
        if not is_block_passed(callback.from_user.id, b):
            builder.button(text=block_names[b], callback_data=f"start_b{b}")
            has_available = True
    if not has_available:
        await callback.answer("Все тесты уже пройдены!", show_alert=True)
        return
    builder.adjust(2)
    await callback.message.edit_text("Прежде чем я начну искать близкую тебе душу, ты должен рассказать мне о себе. С чего продолжим?", reply_markup=builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data == "continue_tests")
async def continue_tests(callback: types.CallbackQuery, state: FSMContext):
    if is_all_tests_passed(callback.from_user.id):
        await callback.answer("Все тесты уже пройдены!", show_alert=True)
        return
    builder = InlineKeyboardBuilder()
    block_names = {1: "1. Темперамент", 2: "2. Привязанность", 3: "3. Языки любви", 4: "4. Секс", 5: "5. Ценности", 6: "6. Хобби"}
    has_available = False
    for b in range(1, 7):
        if not is_block_passed(callback.from_user.id, b):
            builder.button(text=block_names[b], callback_data=f"start_b{b}")
            has_available = True
    if not has_available:
        await callback.answer("Все тесты уже пройдены!", show_alert=True)
        return
    builder.adjust(2)
    await callback.message.answer("Выбери следующий блок тестов:", reply_markup=builder.as_markup())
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
    q_text = QUESTIONS[f"block{block}"][q_num - 1]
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
        conn = None
        try:
            conn = get_conn()
            with conn.cursor() as cur:
                cols = ", ".join([f"b{block}q{i} = %s" for i in range(1, total_q + 1)])
                values = [final_data.get(f"b{block}q{i}") for i in range(1, total_q + 1)]
                values.append(callback.from_user.id)
                cur.execute(f"UPDATE users SET {cols} WHERE user_id = %s", values)
            conn.commit()
        except Exception as e:
            if conn: conn.rollback()
            logging.error(f"Ошибка сохранения ответов блока: {e}")
            await callback.message.answer("Не удалось сохранить ответы блока, попробуй ещё раз.")
            return
        finally:
            release_conn(conn)
        if is_all_tests_passed(callback.from_user.id):
            msg = "Блок пройден! 🎉 Это был последний блок. Теперь я знаю о тебе всё! Ищу пару..."
            await callback.message.answer(msg)
            found = await check_and_notify_match(callback.from_user.id)
            await notify_others_about(callback.from_user.id)
            if not found:
                await callback.message.answer(
                    f"Я просмотрела смертных, но пока не вижу достойного тебя. 🏛️\n"
                    f"Не спеши. Возможно, твоя половинка еще не заполнила анкету. Я напишу тебе, как только кто-то появится (с совместимостью от {MATCH_THRESHOLD:.0f}%)."
                )
            await bot.send_message(ADMIN_ID, f"✅ **{callback.from_user.first_name}** прошел все тесты.")
        else:
            builder = InlineKeyboardBuilder()
            builder.button(text="🧠 Продолжить тест", callback_data="continue_tests")
            builder.button(text="⬅️ В меню", callback_data="back_to_menu")
            builder.adjust(1)
            await callback.message.answer(
                f"Блок {block} пройден! 🌟 Осталось ещё блоков: {6 - get_passed_blocks_count(callback.from_user.id)}. Продолжим?",
                reply_markup=builder.as_markup()
            )
        await state.clear()

@dp.callback_query(F.data == "menu_find")
async def menu_find(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    if not is_profile_created(callback.from_user.id):
        await callback.message.answer("Сначала покажи мне себя, смертный. 🌹 Заполни анкету.", reply_markup=get_main_menu(callback.from_user.id))
        return
    if not is_all_tests_passed(callback.from_user.id):
        await callback.message.answer("Ты не прошел все тесты! 🌹 Пройди оставшиеся блоки!", reply_markup=get_main_menu(callback.from_user.id))
        return
    msg = await callback.message.answer("Ищу подходящих тебе людей... 🔍")
    try:
        candidates = find_all_matches(callback.from_user.id)
        if not candidates:
            await msg.edit_text(
                f"Я просмотрела смертных, но пока не вижу подходящих вариантов. 🏛️\n\n"
                f"Не спеши. Возможно, твоя половинка еще не заполнила анкету. Я напишу тебе, как только кто-то появится (с совместимостью от {MATCH_THRESHOLD:.0f}%)."
            )
        else:
            total = len(candidates)
            top = candidates[0]
            await msg.delete()
            await send_candidate_card(callback.message, top, position=1, total=total)
    except Exception as e:
        logging.error(f"ОШИБКА ПОИСКА: {e}")
        await msg.edit_text(
            f"Я просмотрела смертных, но пока не вижу подходящих вариантов. 🏛️\n\n"
            f"Не спеши. Возможно, твоя половинка еще не заполнила анкету. Я напишу тебе, как только кто-то появится (с совместимостью от {MATCH_THRESHOLD:.0f}%)."
        )

@dp.callback_query(F.data.startswith("skip_match_"))
async def skip_match(callback: types.CallbackQuery, state: FSMContext):
    skipped_id = int(callback.data.replace("skip_match_", ""))
    user_id = callback.from_user.id
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("INSERT INTO skipped_pairs (user_id, skipped_user_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (user_id, skipped_id))
        conn.commit()
    except Exception as e:
        if conn: conn.rollback()
        logging.error(f"Ошибка при пролистывании кандидата: {e}")
    finally:
        release_conn(conn)
    candidates = find_all_matches(user_id)
    if not candidates:
        await callback.message.answer(
            "На этом пока всё — я показала тебе всех подходящих кандидатов. 🌹\n"
            "Как появятся новые люди с подходящей совместимостью, я дам знать.",
            reply_markup=get_main_menu(user_id)
        )
    else:
        await send_candidate_card(callback.message, candidates[0], position=1, total=len(candidates))
    await callback.answer()

@dp.callback_query(F.data.startswith("accept_match_"))
async def accept_match(callback: types.CallbackQuery, state: FSMContext):
    target_id = int(callback.data.replace("accept_match_", ""))
    user_id = callback.from_user.id
    if target_id == user_id:
        await callback.answer("Так нельзя.", show_alert=True)
        return
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            lo, hi, agreed = lock_match(cur, user_id, target_id)
            if user_id in agreed and target_id in agreed:
                conn.commit()
                await callback.message.answer("Вы уже нашли друг друга! Проверьте чат.")
                await callback.answer()
                return
            if user_id in agreed:
                conn.commit()
                await callback.message.answer("Ты уже согласился. Ждём ответ.", reply_markup=get_main_menu(user_id))
                await callback.answer()
                return
            agreed.add(user_id)
            new_status = status_from_agreed(lo, hi, agreed)
            cur.execute(
                "UPDATE matches SET status = %s WHERE user1_id = %s AND user2_id = %s",
                (new_status, lo, hi),
            )
            if new_status == "both_yes":
                cur.execute("SELECT name, age, city, photo_id FROM users WHERE user_id = %s", (target_id,))
                target_user = cur.fetchone()
                cur.execute("SELECT name, age, city, photo_id FROM users WHERE user_id = %s", (user_id,))
                current_user = cur.fetchone()
            conn.commit()

        if new_status != "both_yes":
            try:
                asker = load_person(user_id)
                other = load_person(target_id)
                if asker and other:
                    detail = compute_match(other["blocks"], asker["blocks"])
                    text = (
                        f"Тебе написали. 🌹 Этот человек хочет познакомиться.\n\n"
                        f"Имя: {asker['name']}\n"
                        f"Возраст: {asker['age']}\n"
                        f"Город: {asker['city']}\n\n"
                        f"Совместимость: **{detail['score']:.0f}%**\n"
                        f"{format_block_lines(detail['blocks'])}"
                    )
                    buttons = [
                        ("❤️ Да, интересно", f"accept_match_{user_id}"),
                        ("❌ Нет", f"decline_match_{user_id}"),
                    ]
                    await send_person_card(target_id, asker, text, buttons)
                else:
                    builder = InlineKeyboardBuilder()
                    builder.button(text="❤️ Да, интересно", callback_data=f"accept_match_{user_id}")
                    builder.button(text="❌ Нет", callback_data=f"decline_match_{user_id}")
                    builder.adjust(1)
                    await bot.send_message(
                        target_id,
                        "У меня для тебя новость! 🌹 Я нашла человека, который очень подходит тебе. Хочешь посмотреть?",
                        reply_markup=builder.as_markup(),
                    )
                await callback.message.answer("Отлично! Я отправила запрос. Ждем ответа.", reply_markup=get_main_menu(user_id))
            except Exception as e:
                logging.error(f"Запрос сохранён, но сообщение не ушло: {e}")
                await callback.message.answer("Запрос сохранён, но сообщение человеку сейчас не дошло.", reply_markup=get_main_menu(user_id))
            await callback.answer()
            return

        if target_user:
            text = (
                f"УРА! Вы оба согласились! 🎉\n\n"
                f"Знакомься:\n"
                f"Имя: {target_user[0]}\n"
                f"Возраст: {target_user[1]}\n"
                f"Город: {target_user[2]}\n\n"
                f"Чтобы связаться, нажми на кнопку ниже."
            )
            builder = InlineKeyboardBuilder()
            builder.button(text="❤️ Написать", url=f"tg://user?id={target_id}")
            builder.adjust(1)
            if target_user[3]:
                await callback.message.answer_photo(photo=target_user[3], caption=text, reply_markup=builder.as_markup())
            else:
                await callback.message.answer(text, reply_markup=builder.as_markup())
        if current_user:
            text1 = (
                f"УРА! Вы оба согласились! 🎉\n\n"
                f"Знакомься:\n"
                f"Имя: {current_user[0]}\n"
                f"Возраст: {current_user[1]}\n"
                f"Город: {current_user[2]}\n\n"
                f"Чтобы связаться, нажми на кнопку ниже."
            )
            builder1 = InlineKeyboardBuilder()
            builder1.button(text="❤️ Написать", url=f"tg://user?id={user_id}")
            builder1.adjust(1)
            if current_user[3]:
                await bot.send_photo(chat_id=target_id, photo=current_user[3], caption=text1, reply_markup=builder1.as_markup())
            else:
                await bot.send_message(chat_id=target_id, text=text1, reply_markup=builder1.as_markup())
        name_target = target_user[0] if target_user else str(target_id)
        name_current = current_user[0] if current_user else str(user_id)
        await bot.send_message(ADMIN_ID, f"💞 **Взаимная симпатия!**\n{name_target} и {name_current} сошлись!")
    except Exception as e:
        if conn:
            conn.rollback()
        logging.error(f"Ошибка при обработке согласия: {e}")
        await callback.answer("Произошла ошибка, попробуйте позже.", show_alert=True)
        return
    finally:
        release_conn(conn)
    await callback.answer()

@dp.callback_query(F.data.startswith("decline_match_"))
async def decline_match(callback: types.CallbackQuery, state: FSMContext):
    other_id = int(callback.data.replace("decline_match_", ""))
    user_id = callback.from_user.id
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            lo, hi = canonical_pair(user_id, other_id)
            cur.execute("DELETE FROM matches WHERE user1_id = %s AND user2_id = %s", (lo, hi))
            cur.execute("DELETE FROM matches WHERE user1_id = %s AND user2_id = %s", (hi, lo))
            cur.execute(
                "INSERT INTO skipped_pairs (user_id, skipped_user_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                (user_id, other_id),
            )
            cur.execute(
                "INSERT INTO skipped_pairs (user_id, skipped_user_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                (other_id, user_id),
            )
        conn.commit()
    except Exception as e:
        if conn:
            conn.rollback()
        logging.error(f"Ошибка отказа: {e}")
        await callback.answer("Не удалось сохранить отказ.", show_alert=True)
        return
    finally:
        release_conn(conn)
    try:
        await bot.send_message(other_id, "Этот человек пока не готов знакомиться. 🌹")
    except Exception as e:
        logging.error(f"Не смогла сообщить об отказе {other_id}: {e}")
    await callback.message.answer("Хорошо. Этот человек больше не будет тебе предлагаться.", reply_markup=get_main_menu(user_id))
    await callback.answer()

@dp.callback_query(F.data == "menu_profile")
async def menu_profile(callback: types.CallbackQuery, state: FSMContext):
    if not is_profile_created(callback.from_user.id):
        await callback.message.answer("У тебя пока нет профиля. Нажми «📝 Заполнить анкету»!", reply_markup=get_main_menu(callback.from_user.id))
        await callback.answer()
        return
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT name, age, city, photo_id FROM users WHERE user_id = %s", (callback.from_user.id,))
            user = cur.fetchone()
    finally:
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
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE user_id = %s", (callback.from_user.id,))
            cur.execute("DELETE FROM matches WHERE user1_id = %s OR user2_id = %s", (callback.from_user.id, callback.from_user.id))
            cur.execute("DELETE FROM skipped_pairs WHERE user_id = %s OR skipped_user_id = %s", (callback.from_user.id, callback.from_user.id))
        conn.commit()
    except Exception as e:
        if conn: conn.rollback()
        logging.error(f"Ошибка удаления профиля: {e}")
        await callback.answer("Ошибка при удалении.", show_alert=True)
        return
    finally:
        release_conn(conn)
    await callback.message.answer("Твоя анкета и все ответы удалены. 🌹")
    await callback.answer()

@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Возвращаемся в главное меню.", reply_markup=get_main_menu(callback.from_user.id))
    await callback.answer()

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
