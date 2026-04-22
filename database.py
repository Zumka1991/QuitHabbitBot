import aiosqlite
from datetime import datetime, timedelta
from config import DATABASE_PATH

async def init_db():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                first_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                display_name TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS user_habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                habit_id INTEGER NOT NULL,
                quit_date TIMESTAMP,
                streak_days INTEGER DEFAULT 0,
                status TEXT DEFAULT 'active',
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (habit_id) REFERENCES habits(id),
                UNIQUE(user_id, habit_id)
            );

            CREATE TABLE IF NOT EXISTS friends (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                friend_id INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (friend_id) REFERENCES users(id),
                UNIQUE(user_id, friend_id)
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL,
                receiver_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_read INTEGER DEFAULT 0,
                FOREIGN KEY (sender_id) REFERENCES users(id),
                FOREIGN KEY (receiver_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                icon TEXT NOT NULL,
                days_required INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS user_achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                achievement_id INTEGER NOT NULL,
                habit_id INTEGER,
                earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (achievement_id) REFERENCES achievements(id),
                FOREIGN KEY (habit_id) REFERENCES habits(id),
                UNIQUE(user_id, achievement_id, habit_id)
            );
        ''')
        achs = [
            ("day_1", "Первый шаг", "1 день без привычки", "🌱", 1),
            ("day_3", "Три дня", "3 дня без привычки", "🌿", 3),
            ("day_7", "Неделя силы", "7 дней без привычки", "🌲", 7),
            ("day_14", "Две недели", "14 дней без привычки", "🌳", 14),
            ("day_30", "Месяц побед", "30 дней без привычки", "🏆", 30),
            ("day_90", "Квартал", "90 дней без привычки", "💎", 90),
            ("day_180", "Полгода", "180 дней без привычки", "👑", 180),
            ("day_365", "Год", "365 дней без привычки", "🦅", 365),
        ]
        await db.executemany(
            "INSERT OR IGNORE INTO achievements (code, name, description, icon, days_required) VALUES (?, ?, ?, ?, ?)",
            achs
        )
        habits = [
            ("caffeine", "Кофеин ☕"),
            ("smoking", "Курение 🚬"),
            ("alcohol", "Алкоголь 🍺"),
            ("drugs", "Наркотики 💊"),
            ("gaming", "Игромания 🎮"),
            ("gambling", "Лудомания 🎰"),
        ]
        await db.executemany(
            "INSERT OR IGNORE INTO habits (name, display_name) VALUES (?, ?)",
            habits
        )
        await db.commit()

async def get_user(db, telegram_id: int):
    async with db.execute(
        "SELECT id, username, first_name FROM users WHERE telegram_id = ?", (telegram_id,)
    ) as cursor:
        return await cursor.fetchone()

async def register_user(db, telegram_id: int, username: str, first_name: str):
    await db.execute(
        "INSERT OR IGNORE INTO users (telegram_id, username, first_name) VALUES (?, ?, ?)",
        (telegram_id, username, first_name)
    )
    await db.commit()

async def get_habits(db):
    async with db.execute("SELECT id, name, display_name FROM habits") as cursor:
        return await cursor.fetchall()

async def get_user_habit(db, user_id: int, habit_id: int):
    async with db.execute(
        "SELECT id, quit_date, streak_days, status FROM user_habits WHERE user_id = ? AND habit_id = ?",
        (user_id, habit_id)
    ) as cursor:
        return await cursor.fetchone()

async def start_quit(db, user_id: int, habit_id: int):
    now = datetime.now().isoformat()
    await db.execute(
        """INSERT INTO user_habits (user_id, habit_id, quit_date, streak_days, status)
           VALUES (?, ?, ?, 0, 'active')
           ON CONFLICT(user_id, habit_id) DO UPDATE SET
           quit_date = excluded.quit_date,
           streak_days = 0,
           status = 'active'""",
        (user_id, habit_id, now)
    )
    await db.commit()

async def reset_habit(db, user_id: int, habit_id: int):
    await db.execute(
        "UPDATE user_habits SET status = 'failed' WHERE user_id = ? AND habit_id = ?",
        (user_id, habit_id)
    )
    await db.commit()

async def calculate_streak(quit_date_str):
    if not quit_date_str:
        return 0, 0, 0, 0
    quit_date = datetime.fromisoformat(quit_date_str)
    delta = datetime.now() - quit_date
    days = delta.days
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return days, hours, minutes, seconds

async def get_user_habits_all(db, user_id: int):
    async with db.execute(
        """SELECT uh.id, h.display_name, uh.quit_date, uh.status, h.id, h.name
           FROM user_habits uh
           JOIN habits h ON uh.habit_id = h.id
           WHERE uh.user_id = ?
           ORDER BY 
               CASE uh.status WHEN 'active' THEN 0 ELSE 1 END,
               uh.quit_date DESC""",
        (user_id,)
    ) as cursor:
        return await cursor.fetchall()

async def get_rating(db, habit_id=None, limit: int = 5, offset: int = 0):
    if habit_id:
        async with db.execute(
            """SELECT u.username, u.first_name, uh.quit_date
               FROM user_habits uh
               JOIN users u ON uh.user_id = u.id
               WHERE uh.habit_id = ? AND uh.status = 'active'
               ORDER BY uh.quit_date ASC
               LIMIT ? OFFSET ?""",
            (habit_id, limit, offset)
        ) as cursor:
            rows = await cursor.fetchall()
        async with db.execute(
            "SELECT COUNT(*) FROM user_habits WHERE habit_id = ? AND status = 'active'",
            (habit_id,)
        ) as cursor:
            total = (await cursor.fetchone())[0]
        return rows, total
    else:
        async with db.execute(
            """SELECT u.username, u.first_name, COUNT(*) as cnt, MIN(uh.quit_date) as earliest
               FROM user_habits uh
               JOIN users u ON uh.user_id = u.id
               WHERE uh.status = 'active'
               GROUP BY uh.user_id
               ORDER BY cnt DESC, earliest ASC
               LIMIT ? OFFSET ?""",
            (limit, offset)
        ) as cursor:
            rows = await cursor.fetchall()
        async with db.execute(
            """SELECT COUNT(DISTINCT user_id) FROM user_habits WHERE status = 'active'"""
        ) as cursor:
            total = (await cursor.fetchone())[0]
        return rows, total

async def find_user_by_username(db, username: str):
    async with db.execute(
        "SELECT id, telegram_id, username, first_name FROM users WHERE username = ? COLLATE NOCASE",
        (username.lstrip("@"),)
    ) as cursor:
        return await cursor.fetchone()

async def send_friend_request(db, user_id: int, friend_id: int):
    if user_id == friend_id:
        return False
    try:
        await db.execute(
            "INSERT INTO friends (user_id, friend_id, status) VALUES (?, ?, 'pending')",
            (user_id, friend_id)
        )
        await db.commit()
        return True
    except Exception:
        return False

async def get_friend_requests(db, user_id: int):
    async with db.execute(
        """SELECT f.id, u.username, u.first_name, f.user_id
           FROM friends f
           JOIN users u ON f.user_id = u.id
           WHERE f.friend_id = ? AND f.status = 'pending'""",
        (user_id,)
    ) as cursor:
        return await cursor.fetchall()

async def get_friends(db, user_id: int):
    async with db.execute(
        """SELECT u.id, u.username, u.first_name
           FROM friends f
           JOIN users u ON 
               (CASE WHEN f.user_id = ? THEN f.friend_id ELSE f.user_id END) = u.id
           WHERE (f.user_id = ? OR f.friend_id = ?) AND f.status = 'accepted'""",
        (user_id, user_id, user_id)
    ) as cursor:
        return await cursor.fetchall()

async def accept_friend_request(db, request_id: int):
    await db.execute(
        "UPDATE friends SET status = 'accepted' WHERE id = ?",
        (request_id,)
    )
    await db.commit()

async def reject_friend_request(db, request_id: int):
    await db.execute(
        "DELETE FROM friends WHERE id = ?",
        (request_id,)
    )
    await db.commit()

async def save_message(db, sender_id: int, receiver_id: int, text: str):
    await db.execute(
        "INSERT INTO messages (sender_id, receiver_id, text) VALUES (?, ?, ?)",
        (sender_id, receiver_id, text)
    )
    await db.commit()

async def get_user_active_habits(db, user_id: int):
    async with db.execute(
        """SELECT uh.habit_id, h.display_name, uh.quit_date
           FROM user_habits uh
           JOIN habits h ON uh.habit_id = h.id
           WHERE uh.user_id = ? AND uh.status = 'active'""",
        (user_id,)
    ) as cursor:
        return await cursor.fetchall()

async def get_user_achievements(db, user_id: int):
    async with db.execute(
        """SELECT a.code, a.name, a.description, a.icon, a.days_required, ua.habit_id, h.display_name, ua.earned_at
           FROM user_achievements ua
           JOIN achievements a ON ua.achievement_id = a.id
           LEFT JOIN habits h ON ua.habit_id = h.id
           WHERE ua.user_id = ?
           ORDER BY a.days_required ASC""",
        (user_id,)
    ) as cursor:
        return await cursor.fetchall()

async def check_and_grant_achievements(db, user_id: int, habit_id: int, days: int):
    async with db.execute(
        "SELECT id, code, days_required FROM achievements WHERE days_required <= ?",
        (days,)
    ) as cursor:
        eligible = await cursor.fetchall()
    new_achievements = []
    for ach in eligible:
        ach_id, code, req_days = ach
        try:
            await db.execute(
                "INSERT INTO user_achievements (user_id, achievement_id, habit_id) VALUES (?, ?, ?)",
                (user_id, ach_id, habit_id)
            )
            await db.commit()
            new_achievements.append(ach)
        except Exception:
            pass
    return new_achievements

async def get_messages(db, user_id: int, friend_id: int, limit: int = 20):
    async with db.execute(
        """SELECT m.sender_id, m.text, m.created_at, u.first_name
           FROM messages m
           JOIN users u ON m.sender_id = u.id
           WHERE (m.sender_id = ? AND m.receiver_id = ?) OR (m.sender_id = ? AND m.receiver_id = ?)
           ORDER BY m.created_at DESC
           LIMIT ?""",
        (user_id, friend_id, friend_id, user_id, limit)
    ) as cursor:
        rows = await cursor.fetchall()
        await db.execute(
            "UPDATE messages SET is_read = 1 WHERE receiver_id = ? AND sender_id = ? AND is_read = 0",
            (user_id, friend_id)
        )
        await db.commit()
        return rows[::-1]
