import sqlite3
import hashlib
import secrets
import threading
import time
from datetime import datetime, timedelta
from functools import wraps
from flask import Blueprint, request, jsonify, g

bp = Blueprint("orders_api", __name__)
DB_PATH = "restaurant.db"
NUM_COOKS = 3  # Количество поваров на кухне (поставил 3 для наглядности)

def init_orders_db() -> None:
    db = sqlite3.connect(DB_PATH)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'user'
    );
    CREATE TABLE IF NOT EXISTS sessions (
        token TEXT PRIMARY KEY,
        user_id INTEGER
    );
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, description TEXT, price REAL NOT NULL,
        image TEXT, category TEXT, prep_time INTEGER NOT NULL DEFAULT 60
    );
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 1,
        status TEXT DEFAULT 'new',
        priority INTEGER DEFAULT 1,
        created_at TEXT NOT NULL,
        started_at TEXT, estimated_ready_at TEXT
    );
    CREATE TABLE IF NOT EXISTS completed_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        original_order_id INTEGER, user_id INTEGER, product_id INTEGER,
        quantity INTEGER, priority INTEGER,
        created_at TEXT, started_at TEXT, completed_at TEXT,
        estimated_ready_at TEXT, was_late INTEGER DEFAULT 0,
        delay_seconds INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        message TEXT NOT NULL,
        is_read INTEGER DEFAULT 0,
        created_at TEXT NOT NULL
    );
    """)
    
    try:
        db.execute("ALTER TABLE orders ADD COLUMN cook_id INTEGER")
    except sqlite3.OperationalError:
        pass
        
    if db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO products (name,description,price,image,category,prep_time) VALUES (?,?,?,?,?,?)",
            [
                ("Big Mac", "Двойная котлета, соус, салат", 350, "🍔", "Бургеры", 120),
                ("McChicken", "Куриная котлета, салат", 250, "🍔", "Бургеры", 90),
                ("Картофель фри", "Хрустящая картошка", 150, "🍟", "Снеки", 60),
                ("Наггетсы 6шт", "Куриные наггетсы", 200, "🍗", "Снеки", 75),
                ("Coca-Cola", "0.5л", 120, "🥤", "Напитки", 20),
                ("Мороженое", "Ванильное", 100, "🍦", "Десерты", 30),
            ],
        )
    db.commit()
    db.close()

# ──────────────── ФОНОВЫЕ ПОВАРА ────────────────
def background_cooks():
    while True:
        try:
            db = sqlite3.connect(DB_PATH, timeout=10)
            db.row_factory = sqlite3.Row
            now = datetime.utcnow()
            
            # 1. Проверяем, не приготовились ли текущие заказы
            cooking_orders = db.execute("SELECT o.*, p.name FROM orders o JOIN products p ON p.id=o.product_id WHERE o.status='preparing'").fetchall()
            for r in cooking_orders:
                if r["estimated_ready_at"]:
                    eta = datetime.fromisoformat(r["estimated_ready_at"])
                    if now >= eta:
                        # Заказ готов
                        delay = (now - eta).total_seconds()
                        late = 1 if delay > 0 else 0
                        
                        db.execute("""
                            INSERT INTO completed_orders (original_order_id,user_id,product_id,quantity,priority,created_at,started_at,completed_at,estimated_ready_at,was_late,delay_seconds)
                            VALUES (?,?,?,?,?,?,?,?,?,?,?)
                        """, (r["id"], r["user_id"], r["product_id"], r["quantity"], r["priority"], r["created_at"], r["started_at"], now.isoformat(), r["estimated_ready_at"], late, int(delay)))
                        
                        msg = f"Ваш заказ #{r['id']} ({r['name']} × {r['quantity']}) готов!"
                        db.execute("INSERT INTO notifications (user_id, message, created_at) VALUES (?,?,?)", (r["user_id"], msg, now.isoformat()))
                        
                        db.execute("DELETE FROM orders WHERE id=?", (r["id"],))
                        db.commit()
            
            # 2. Смотрим, какие повара сейчас заняты (получаем их номера)
            busy_cooks = [row["cook_id"] for row in db.execute("SELECT cook_id FROM orders WHERE status='preparing'").fetchall()]
            
            # 3. Формируем список свободных номеров поваров (от 1 до NUM_COOKS)
            free_cooks = [i for i in range(1, NUM_COOKS + 1) if i not in busy_cooks]
            
            # 4. Если есть свободные повара, берем новые заказы
            if free_cooks:
                # Сортируем: сначала приоритетные, затем самые быстрые (SJF), затем по времени создания
                new_orders = db.execute("""
                    SELECT o.*, p.prep_time 
                    FROM orders o JOIN products p ON p.id=o.product_id 
                    WHERE o.status='new' 
                    ORDER BY o.priority DESC, (p.prep_time * o.quantity) ASC, o.created_at ASC 
                    LIMIT ?
                """, (len(free_cooks),)).fetchall()
                
                if new_orders:
                    for r in new_orders:
                        cook_id = free_cooks.pop(0) # Берем первого свободного повара
                        eta = datetime.utcnow() + timedelta(seconds=r["prep_time"] * r["quantity"])
                        
                        # Записываем ID повара в заказ
                        db.execute("UPDATE orders SET status='preparing', started_at=?, estimated_ready_at=?, cook_id=? WHERE id=? AND status='new'",
                                   (now.isoformat(), eta.isoformat(), cook_id, r["id"]))
                    db.commit()
                
            db.close()
        except Exception as e:
            print(f"[Кухня] Ошибка фонового потока: {e}")
            
        time.sleep(1)

def start_background_cooks():
    t = threading.Thread(target=background_cooks, daemon=True)
    t.start()
# ────────────────────────────────────────────────

def hash_pw(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()

def auth_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        db = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT user_id FROM sessions WHERE token=?", (token,)).fetchone()
        if not row:
            db.close()
            return jsonify({"error": "Требуется авторизация"}), 401
        g.user_id = row["user_id"]
        g.user = db.execute("SELECT * FROM users WHERE id=?", (row["user_id"],)).fetchone()
        db.close()
        return f(*a, **kw)
    return wrapper

@bp.route("/api/register", methods=["POST"])
def register():
    d = request.json or {}
    u = (d.get("username") or "").strip()
    p = d.get("password") or ""
    if not u or not p:
        return jsonify({"error": "Введите логин и пароль"}), 400
    db = sqlite3.connect(DB_PATH)
    try:
        db.execute("INSERT INTO users(username,password_hash,role) VALUES (?,?,'user')", (u, hash_pw(p)))
        db.commit()
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({"error": "Пользователь уже существует"}), 400
    db.close()
    return jsonify({"ok": True})

@bp.route("/api/login", methods=["POST"])
def login():
    d = request.json or {}
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    
    # Ищем пользователя
    row = db.execute("SELECT * FROM users WHERE username=?", (d.get("username", ""),)).fetchone()
    
    # 1. Если пользователя нет
    if not row:
        db.close()
        return jsonify({"error": "Пользователь с таким логином не найден"}), 404
        
    # 2. Если пароль не совпадает
    if row["password_hash"] != hash_pw(d.get("password", "")):
        db.close()
        return jsonify({"error": "Неверный пароль"}), 401
        
    # 3. Успешный вход
    token = secrets.token_hex(24)
    db.execute("INSERT INTO sessions(token,user_id) VALUES (?,?)", (token, row["id"]))
    db.commit()
    db.close()
    return jsonify({"token": token, "username": row["username"], "role": row["role"]})

@bp.route("/api/products")
def products_list():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    rows = db.execute("SELECT * FROM products ORDER BY category,id").fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@bp.route("/api/orders", methods=["POST"])
@auth_required
def create_order():
    items = (request.json or {}).get("items", [])
    if not items:
        return jsonify({"error": "Корзина пуста"}), 400
    db = sqlite3.connect(DB_PATH)
    pending = db.execute("SELECT COUNT(*) FROM orders WHERE status='new'").fetchone()[0]
    now = datetime.utcnow().isoformat()
    
    priority = 2 if pending > 5 else 1
    
    for it in items:
        prod = db.execute("SELECT * FROM products WHERE id=?", (it["product_id"],)).fetchone()
        if not prod:
            db.close()
            return jsonify({"error": "Товар не найден"}), 404
        db.execute(
            "INSERT INTO orders(user_id,product_id,quantity,status,priority,created_at) VALUES (?,?,?,?,?,?)",
            (g.user_id, prod[0], it.get("quantity", 1), "new", priority, now),
        )
    db.commit()
    db.close()
    return jsonify({"ok": True})

@bp.route("/api/orders", methods=["GET"])
@auth_required
def my_orders():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    rows = db.execute("""
        SELECT o.*, p.name, p.image, p.prep_time
        FROM orders o JOIN products p ON p.id=o.product_id
        WHERE o.user_id=? ORDER BY o.id DESC
    """, (g.user_id,)).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@bp.route("/api/queue", methods=["GET"])
@auth_required
def queue():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    rows = db.execute("""
        SELECT o.*, p.name, p.image, p.prep_time, u.username
        FROM orders o
        JOIN products p ON p.id=o.product_id
        JOIN users u ON u.id=o.user_id
        WHERE o.status IN ('new','preparing')
        ORDER BY (o.status='preparing') DESC, o.priority DESC, o.created_at ASC
    """).fetchall()
    db.close()
    now = datetime.utcnow()
    out = []
    for r in rows:
        d = dict(r)
        if d["estimated_ready_at"]:
            rem = (datetime.fromisoformat(d["estimated_ready_at"]) - now).total_seconds()
            d["remaining_seconds"] = rem
            d["overdue"] = rem < 0
        out.append(d)
    return jsonify(out)

@bp.route("/api/completed", methods=["GET"])
@auth_required
def completed_list():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    rows = db.execute("""
        SELECT c.*, p.name, u.username
        FROM completed_orders c
        JOIN products p ON p.id=c.product_id
        JOIN users u ON u.id=c.user_id
        ORDER BY c.completed_at DESC LIMIT 200
    """).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@bp.route("/api/notifications", methods=["GET"])
@auth_required
def get_notifications():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    rows = db.execute("SELECT * FROM notifications WHERE user_id=? AND is_read=0 ORDER BY id DESC", (g.user_id,)).fetchall()
    db.execute("UPDATE notifications SET is_read=1 WHERE user_id=? AND is_read=0", (g.user_id,))
    db.commit()
    db.close()
    return jsonify([dict(r) for r in rows])