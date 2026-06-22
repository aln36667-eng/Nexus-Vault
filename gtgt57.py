# =========================================================
# NEXUS CODE VAULT X ULTIMATE
# By Naif (UI Clone Version - Code Storage)
# =========================================================

import base64
import hashlib
import os
import platform
import sqlite3
import threading
import time
import uuid
from datetime import datetime

import customtkinter as ctk
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import pyperclip

# =========================================================
# CONFIG
# =========================================================

APP_NAME = "NEXUS CODE VAULT X"
VERSION = "v3.3.0"

DB_FILE = "code_vault.db"
SALT_FILE = "code.salt"
MASTER_FILE = "master.key"
LOG_FILE = "logs.txt"

WIDTH = 1100
HEIGHT = 700

BG_MAIN = "#050505"
BG_CARD = "#0d0d0d"

ACCENT_BLUE = "#00d2ff"
ACCENT_GREEN = "#00ff88"
ACCENT_RED = "#ff0033"

TEXT_MAIN = "#ffffff"
TEXT_DIM = "#888888"

AUTO_LOCK_TIME = 300  # بالثواني (5 دقائق)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# =========================================================
# DEVICE ID - معرف الجهاز الفريد
# =========================================================


def get_device_id():
    """إنشاء بصمة فريدة للجهاز بناءً على اسم الكمبيوتر والمعالج"""
    try:
        raw = f"{platform.node()}-{platform.processor()}-{uuid.getnode()}"
        return hashlib.sha256(raw.encode()).hexdigest()
    except Exception:
        return "default_secure_id_000"


DEVICE_ID = get_device_id()


def verify_device():
    add_log(f"System accessed from Device ID: {DEVICE_ID[:10]}...")
    return True


# =========================================================
# LOG SYSTEM - نظام السجلات المطور
# =========================================================


def add_log(action):
    """تسجيل العمليات مع نظام حماية لحجم الملف"""
    try:
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 1024 * 1024:
            with open(LOG_FILE, "w", encoding="utf-8") as f:
                f.write(f"[{datetime.now()}] --- Log file reset due to size ---\n")

        with open(LOG_FILE, "a", encoding="utf-8") as f:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{timestamp}] ➔ {action}\n")
    except Exception as e:
        print(f"Failed to write log: {e}")


# =========================================================
# SECURITY ENGINE - محرك التشفير المطور
# =========================================================


class SecurityEngine:

    def __init__(self, password):
        if not os.path.exists(SALT_FILE):
            with open(SALT_FILE, "wb") as f:
                f.write(os.urandom(32))

        try:
            with open(SALT_FILE, "rb") as f:
                salt = f.read()

            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=390000,
            )

            key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
            self.cipher = Fernet(key)
        except Exception as e:
            add_log(f"Security Engine Init Error: {e}")
            raise Exception("فشل في إعداد نظام التشفير")

    def encrypt(self, text):
        if not text:
            return ""
        try:
            return self.cipher.encrypt(text.encode()).decode()
        except Exception as e:
            add_log(f"Encryption Error: {e}")
            return "ERROR_ENCRYPTING"

    def decrypt(self, text):
        if not text:
            return ""
        try:
            return self.cipher.decrypt(text.encode()).decode()
        except Exception as e:
            add_log(f"Decryption Error: {e}")
            return "⚠️ خطأ: لا يمكن فك التشفير (ربما تغيرت كلمة المرور)"


# =========================================================
# DATABASE - نظام التخزين المنظم
# =========================================================


class Database:

    def __init__(self):
        try:
            self.conn = sqlite3.connect(DB_FILE, check_same_thread=False)
            self.cursor = self.conn.cursor()
            self.create_table()
        except sqlite3.Error as e:
            add_log(f"Database Init Error: {e}")

    def create_table(self):
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS vault (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            language TEXT,
            code TEXT NOT NULL,
            category TEXT,
            created TEXT
        )
        """)
        self.conn.commit()

    def insert(self, title, language, code, category, created):
        try:
            self.cursor.execute(
                "INSERT INTO vault(title, language, code, category, created) VALUES(?,?,?,?,?)",
                (title, language, code, category, created),
            )
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            add_log(f"Insert Error: {e}")
            return False

    def get_all(self):
        try:
            self.cursor.execute("SELECT * FROM vault ORDER BY id DESC")
            return self.cursor.fetchall()
        except sqlite3.Error:
            return []

    def search(self, query):
        try:
            q = f"%{query}%"
            self.cursor.execute(
                "SELECT * FROM vault WHERE title LIKE ? OR language LIKE ? OR category LIKE ? ORDER BY id DESC",
                (q, q, q),
            )
            return self.cursor.fetchall()
        except sqlite3.Error:
            return []

    def delete(self, item_id):
        try:
            self.cursor.execute("DELETE FROM vault WHERE id=?", (item_id,))
            self.conn.commit()
            add_log(f"Item {item_id} deleted from DB")
        except sqlite3.Error as e:
            add_log(f"Delete Error: {e}")

    def delete_multiple(self, item_ids):
        try:
            if not item_ids:
                return
            placeholders = ",".join("?" for _ in item_ids)
            self.cursor.execute(
                f"DELETE FROM vault WHERE id IN ({placeholders})", item_ids
            )
            self.conn.commit()
            add_log(f"Multiple items deleted: {item_ids}")
        except sqlite3.Error as e:
            add_log(f"Batch Delete Error: {e}")

    def __del__(self):
        if hasattr(self, "conn"):
            self.conn.close()


# =========================================================
# MASTER PASSWORD - إدارة كلمة المرور الرئيسية
# =========================================================


def hash_password(p):
    raw = f"{p}{DEVICE_ID}"
    return hashlib.sha256(raw.encode()).hexdigest()


def save_master_password(p):
    try:
        with open(MASTER_FILE, "w", encoding="utf-8") as f:
            f.write(hash_password(p))
        add_log("New Master Password Created")
        return True
    except Exception as e:
        add_log(f"Error saving master key: {e}")
        return False


def verify_master_password(p):
    if not os.path.exists(MASTER_FILE):
        return False
    try:
        with open(MASTER_FILE, "r", encoding="utf-8") as f:
            stored_hash = f.read().strip()
        return hash_password(p) == stored_hash
    except Exception as e:
        add_log(f"Error verifying password: {e}")
        return False


# =========================================================
# MAIN APP - إدارة النافذة الأساسية
# =========================================================


class NexusCodeVault(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title(f"{APP_NAME} {VERSION}")
        self.geometry("1450x850")
        self.configure(fg_color=BG_MAIN)

        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.engine = None
        self.db = Database()

        self.failed_attempts = 0
        self.last_activity = time.time()

        self.bind_all("<Any-KeyPress>", self.reset_timer)
        self.bind_all("<Any-Button>", self.reset_timer)

        self.sidebar = None
        self.container = None
        self.global_status_label = None

        self.checkbox_vars = {}
        self.item_cards = {}
        self.select_all_var = None

        self.show_splash()
        self.start_auto_lock_checker()

    def on_closing(self):
        add_log("Application Closed by User")
        self.destroy()

    # =====================================================
    # SPLASH SCREEN - شاشة التحميل المطورة
    # =====================================================

    def show_splash(self):
        self.splash = ctk.CTkFrame(self, fg_color="#000000")
        self.splash.pack(fill="both", expand=True)

        self.splash_label = ctk.CTkLabel(
            self.splash,
            text="NEXUS CODE VAULT",
            font=("Orbitron", 45, "bold"),
            text_color=ACCENT_BLUE,
        )
        self.splash_label.pack(pady=(250, 20))

        self.loading_label = ctk.CTkLabel(
            self.splash,
            text="جاري تجهيز بيئة التشفير...",
            font=("Arial", 14),
            text_color=TEXT_DIM,
        )
        self.loading_label.pack(pady=10)

        self.progress = ctk.CTkProgressBar(
            self.splash,
            width=600,
            height=15,
            corner_radius=10,
            progress_color=ACCENT_BLUE,
            fg_color="#1a1a1a",
        )
        self.progress.pack(pady=20)
        self.progress.set(0)

        self.current_step = 0
        self.animate_splash()

    def animate_splash(self):
        if self.current_step <= 100:
            self.current_step += 2
            self.progress.set(self.current_step / 100)

            if self.current_step == 40:
                self.loading_label.configure(text="جاري التحقق من بصمة الجهاز...")
            if self.current_step == 80:
                self.loading_label.configure(text="يتم الآن تفعيل بروتوكولات الأمان...")

            self.after(20, self.animate_splash)
        else:
            self.splash.destroy()
            self.show_login()

    # =====================================================
    # LOGIN - واجهة الدخول المطورة
    # =====================================================

    def show_login(self):
        self.engine = None
        for child in self.winfo_children():
            child.destroy()

        self.login_frame = ctk.CTkFrame(
            self,
            width=450,
            height=550,
            fg_color="#0a0a0a",
            border_width=2,
            border_color=ACCENT_BLUE,
        )
        self.login_frame.place(relx=0.5, rely=0.5, anchor="center")
        self.login_frame.pack_propagate(False)

        is_first_time = not os.path.exists(MASTER_FILE)

        title_text = (
            "NEXUS VAULT\nتحديد كلمة المرور"
            if is_first_time
            else "NEXUS VAULT\nتسجيل الدخول"
        )
        btn_text = "🚀 إنشاء الخزنة" if is_first_time else "🔐 دخول آمن"

        ctk.CTkLabel(
            self.login_frame,
            text=title_text,
            font=("Arial", 26, "bold"),
            text_color=ACCENT_BLUE,
        ).pack(pady=(60, 40))

        self.entry = ctk.CTkEntry(
            self.login_frame,
            show="*",
            width=320,
            height=50,
            placeholder_text="أدخل كلمة المرور هنا...",
            justify="center",
            font=("Arial", 16),
        )
        self.entry.pack(pady=10)
        self.entry.focus()

        self.entry.bind("<Return>", lambda event: self.login())

        self.status = ctk.CTkLabel(
            self.login_frame, text="", text_color=ACCENT_RED, font=("Arial", 12)
        )
        self.status.pack(pady=5)

        self.login_btn = ctk.CTkButton(
            self.login_frame,
            text=btn_text,
            width=320,
            height=50,
            fg_color=ACCENT_BLUE,
            text_color="#000000",
            font=("Arial", 16, "bold"),
            command=self.login,
        )
        self.login_btn.pack(pady=20)

        ctk.CTkLabel(
            self.login_frame,
            text="نظام تشفير معتمد على بصمة الجهاز",
            font=("Arial", 10),
            text_color=TEXT_DIM,
        ).pack(side="bottom", pady=20)

    def login(self):
        pw = self.entry.get()

        if not pw:
            self.status.configure(text="⚠️ يرجى إدخل كلمة المرور")
            return

        if not os.path.exists(MASTER_FILE):
            save_master_password(pw)
            self.engine = SecurityEngine(pw)
            self.login_frame.destroy()
            self.build_ui()
            add_log("Master Password Initialized")
            return

        if verify_master_password(pw):
            self.engine = SecurityEngine(pw)
            self.login_frame.destroy()
            self.build_ui()
            add_log("Successful Login")
        else:
            self.failed_attempts += 1
            self.status.configure(
                text=f"❌ كلمة المرور خاطئة! (محاولة {self.failed_attempts}/3)"
            )
            self.entry.delete(0, "end")

            if self.failed_attempts >= 3:
                add_log("Too many failed attempts - System Closed")
                self.destroy()

    # =====================================================
    # UI BUILDER
    # =====================================================

    def build_ui(self):
        for child in self.winfo_children():
            child.destroy()

        self.sidebar = ctk.CTkFrame(
            self, width=280, fg_color="#080808", corner_radius=0
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="NEXUS VAULT",
            font=("Impact", 32),
            text_color=ACCENT_BLUE,
        ).pack(pady=(50, 10))

        ctk.CTkLabel(
            self.sidebar, text=VERSION, font=("Arial", 11), text_color=TEXT_DIM
        ).pack(pady=(0, 40))

        btn_style = {
            "height": 50,
            "width": 230,
            "fg_color": "transparent",
            "font": ("Arial", 14, "bold"),
            "anchor": "center",
        }

        ctk.CTkButton(
            self.sidebar,
            text="🏠    الرئيسية",
            command=self.dashboard,
            hover_color="#1a1a1a",
            **btn_style,
        ).pack(pady=5)
        ctk.CTkButton(
            self.sidebar,
            text="➕    إضافة كود",
            command=self.add_code,
            hover_color="#1a1a1a",
            **btn_style,
        ).pack(pady=5)

        ctk.CTkButton(
            self.sidebar,
            text="📥    استيراد أكواد",
            command=self.trigger_import,
            hover_color="#1a1a1a",
            **btn_style,
        ).pack(pady=5)

        ctk.CTkButton(
            self.sidebar,
            text="📦    المكتبة",
            command=self.vault,
            hover_color="#1a1a1a",
            **btn_style,
        ).pack(pady=5)

        spacer = ctk.CTkLabel(self.sidebar, text="")
        spacer.pack(expand=True)

        ctk.CTkButton(
            self.sidebar,
            text="🚪 تسجيل الخروج",
            command=self.show_login,
            width=150,
            fg_color="#1a0000",
            text_color=ACCENT_RED,
            hover_color="#330000",
        ).pack(pady=20)

        self.container = ctk.CTkFrame(self, fg_color=BG_MAIN, corner_radius=20)
        self.container.pack(side="right", expand=True, fill="both", padx=20, pady=20)

        self.global_status_label = ctk.CTkLabel(
            self.container, text="", font=("Arial", 14)
        )

        self.dashboard()

    # =====================================================
    # DASHBOARD
    # =====================================================

    def dashboard(self):
        self.clear()

        header = ctk.CTkLabel(
            self.container,
            text="إحصائيات النظام",
            font=("Arial", 24, "bold"),
            text_color=TEXT_MAIN,
        )
        header.pack(pady=(30, 20), padx=40, anchor="e")

        frame = ctk.CTkFrame(self.container, fg_color="transparent")
        frame.pack(fill="x", padx=20)

        total_codes = len(self.db.get_all())

        self.card(frame, "الأكواد المخزنة", str(total_codes), ACCENT_BLUE, "📊")
        self.card(frame, "حالة الحماية", "نشطة", ACCENT_GREEN, "🛡️")
        self.card(frame, "نظام التشفير", "AES-256", ACCENT_RED, "🔐")

    def card(self, parent, title, value, color, icon):
        box = ctk.CTkFrame(
            parent,
            width=300,
            height=160,
            fg_color=BG_CARD,
            border_width=1,
            border_color="#1f1f1f",
        )
        box.pack(side="left", padx=15, expand=True)
        box.pack_propagate(False)

        ctk.CTkLabel(box, text=icon, font=("Arial", 30)).place(relx=0.1, rely=0.2)
        ctk.CTkLabel(box, text=title, font=("Arial", 14), text_color=TEXT_DIM).place(
            relx=0.1, rely=0.5
        )
        ctk.CTkLabel(
            box, text=value, font=("Arial", 32, "bold"), text_color=color
        ).place(relx=0.1, rely=0.7)

    # =====================================================
    # ADD CODE
    # =====================================================

    def add_code(self):
        self.clear()

        header_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        header_frame.pack(fill="x", padx=40, pady=(30, 10))

        ctk.CTkLabel(
            header_frame,
            text="إضافة مشروع برمجي جديد",
            font=("Arial", 22, "bold"),
            text_color=ACCENT_BLUE,
        ).pack(side="right")

        input_frame = ctk.CTkFrame(
            self.container,
            fg_color=BG_CARD,
            corner_radius=15,
            border_width=1,
            border_color="#1f1f1f",
        )
        input_frame.pack(fill="x", padx=40, pady=10, ipady=10)

        self.title_e = ctk.CTkEntry(
            input_frame,
            placeholder_text="عنوان الكود (مثلاً: نظام تشفير)",
            width=400,
            height=45,
        )
        self.title_e.grid(row=0, column=2, padx=15, pady=15)

        self.lang_e = ctk.CTkEntry(
            input_frame,
            placeholder_text="اللغة (Python, JS...)",
            width=200,
            height=45,
        )
        self.lang_e.grid(row=0, column=1, padx=15, pady=15)

        self.cat = ctk.CTkEntry(
            input_frame, placeholder_text="التصنيف", width=200, height=45
        )
        self.cat.grid(row=0, column=0, padx=15, pady=15)

        input_frame.grid_columnconfigure((0, 1, 2), weight=1)

        editor_label = ctk.CTkLabel(
            self.container,
            text="محرر الأكواد:",
            font=("Arial", 14),
            text_color=TEXT_DIM,
        )
        editor_label.pack(padx=40, anchor="e", pady=(10, 0))

        self.code_box = ctk.CTkTextbox(
            self.container,
            height=320,
            fg_color="#050505",
            border_width=1,
            border_color=ACCENT_BLUE,
            font=("Consolas", 14),
            undo=True,
            autoseparators=True,
        )

        def handle_clipboard(event):
            try:
                if event.keysym.lower() == "v":
                    text = self.clipboard_get()
                    self.code_box.insert("insert", text)
                    self.code_box.see("insert")
                    return "break"
                elif event.keysym.lower() == "c":
                    try:
                        content = self.code_box.get("sel_first", "sel_last")
                        self.clipboard_clear()
                        self.clipboard_append(content)
                    except Exception:
                        pass
                    return "break"
            except Exception as e:
                add_log(f"Clipboard Error: {e}")

        self.code_box.bind("<Control-v>", handle_clipboard)
        self.code_box.bind("<Control-c>", handle_clipboard)
        self.code_box.bind(
            "<Control-a>", lambda e: self.code_box.tag_add("sel", "1.0", "end")
        )

        self.code_box.pack(fill="both", expand=True, padx=40, pady=10)

        self.global_status_label = ctk.CTkLabel(
            self.container, text="", font=("Arial", 14)
        )
        self.global_status_label.pack(pady=5)

        action_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        action_frame.pack(fill="x", padx=40, pady=(10, 20))

        save_btn = ctk.CTkButton(
            action_frame,
            text="💾 حفظ الكود في الخزنة",
            command=self.save,
            height=50,
            width=250,
            fg_color=ACCENT_GREEN,
            hover_color="#00cc6a",
            text_color="#000000",
            font=("Arial", 16, "bold"),
        )
        save_btn.pack(side="right")

        cancel_btn = ctk.CTkButton(
            action_frame,
            text="إلغاء",
            command=self.dashboard,
            height=50,
            width=100,
            fg_color="transparent",
            border_width=1,
            border_color=ACCENT_RED,
            text_color=ACCENT_RED,
        )
        cancel_btn.pack(side="left")

    def save(self):
        title = self.title_e.get()
        raw_code = self.code_box.get("1.0", "end-1c")

        if not title or not raw_code.strip():
            self.status_msg("خطأ: يرجى كتابة العنوان والكود!", ACCENT_RED)
            return

        try:
            self.status_msg("جاري التشفير والحفظ... انتظر", ACCENT_BLUE)
            self.update_idletasks()

            encrypted_code = self.engine.encrypt(raw_code)

            self.db.insert(
                title,
                self.lang_e.get(),
                encrypted_code,
                self.cat.get(),
                datetime.now().strftime("%Y-%m-%d %H:%M"),
            )

            add_log(f"Code Saved: {title}")
            self.dashboard()

        except Exception as e:
            self.status_msg(f"فشل الحفظ: {e}", ACCENT_RED)
            add_log(f"Save Failed: {e}")

    # =====================================================
    # VAULT - مع ميزة الحذف المتعدد والمعاينة الذكية
    # =====================================================

    def vault(self):
        self.clear()

        self.checkbox_vars = {}
        self.item_cards = {}

        top_bar = ctk.CTkFrame(self.container, fg_color="transparent")
        top_bar.pack(fill="x", padx=40, pady=(30, 10))

        ctk.CTkLabel(
            top_bar,
            text="مكتبة الأكواد المشفرة",
            font=("Arial", 22, "bold"),
            text_color=ACCENT_BLUE,
        ).pack(side="right")

        self.search_entry = ctk.CTkEntry(
            top_bar,
            placeholder_text="🔍 ابحث بالاسم، اللغة، أو التصنيف...",
            width=350,
            height=40,
            justify="right",
            font=("Arial", 13),
        )
        self.search_entry.pack(side="left", padx=10)
        self.search_entry.bind("<KeyRelease>", lambda e: self.update_vault_list())

        self.management_bar = ctk.CTkFrame(self.container, fg_color="transparent")
        self.management_bar.pack(fill="x", padx=40, pady=5)

        self.select_all_var = ctk.StringVar(value="off")
        self.select_all_cb = ctk.CTkCheckBox(
            self.management_bar,
            text="تحديد الكل",
            font=("Arial", 13, "bold"),
            variable=self.select_all_var,
            onvalue="on",
            offvalue="off",
            command=self.toggle_select_all,
            fg_color=ACCENT_BLUE,
            text_color=TEXT_MAIN,
        )
        self.select_all_cb.pack(side="right", padx=10)

        self.delete_selected_btn = ctk.CTkButton(
            self.management_bar,
            text="🗑️ حذف الملفات المحددة",
            font=("Arial", 13, "bold"),
            fg_color="#1a0000",
            text_color=ACCENT_RED,
            hover_color="#440000",
            border_width=1,
            border_color=ACCENT_RED,
            command=self.delete_selected_items,
            height=35,
        )
        self.delete_selected_btn.pack(side="left", padx=10)

        self.scroll_frame = ctk.CTkScrollableFrame(
            self.container, fg_color="transparent", label_text=""
        )
        self.scroll_frame.pack(fill="both", expand=True, padx=30, pady=10)

        self.global_status_label = ctk.CTkLabel(
            self.container, text="", font=("Arial", 14)
        )
        self.global_status_label.pack(pady=5)

        self.update_vault_list()

    def update_vault_list(self):
        for w in self.scroll_frame.winfo_children():
            w.destroy()

        self.checkbox_vars.clear()
        self.item_cards.clear()
        self.select_all_var.set("off")

        query = self.search_entry.get().strip()
        if query:
            all_items = self.db.search(query)
        else:
            all_items = self.db.get_all()

        if not all_items:
            ctk.CTkLabel(
                self.scroll_frame,
                text="لا توجد أكواد مطابقة للبحث.. 📭",
                font=("Arial", 16),
                text_color=TEXT_DIM,
            ).pack(pady=50)
            return

        for item in all_items:
            _id, title, lang, code, cat, created = item

            try:
                dec_code = self.engine.decrypt(code)
            except Exception:
                continue

            card = ctk.CTkFrame(
                self.scroll_frame,
                fg_color=BG_CARD,
                height=100,
                border_width=1,
                border_color="#1f1f1f",
            )
            card.pack(fill="x", pady=8, padx=10)
            card.pack_propagate(False)

            self.item_cards[_id] = card

            var = ctk.StringVar(value="off")
            self.checkbox_vars[_id] = var

            cb = ctk.CTkCheckBox(
                card,
                text="",
                variable=var,
                onvalue="on",
                offvalue="off",
                width=20,
                fg_color=ACCENT_BLUE,
                command=self.check_select_all_state,
            )
            cb.pack(side="right", padx=(15, 5))

            info_frame = ctk.CTkFrame(card, fg_color="transparent")
            info_frame.pack(side="right", padx=10, pady=10)

            ctk.CTkLabel(
                info_frame,
                text=title,
                font=("Arial", 16, "bold"),
                text_color=TEXT_MAIN,
            ).pack(anchor="e")
            ctk.CTkLabel(
                info_frame,
                text=f"{lang} • {cat} • {created}",
                font=("Arial", 11),
                text_color=TEXT_DIM,
            ).pack(anchor="e")

            actions = ctk.CTkFrame(card, fg_color="transparent")
            actions.pack(side="left", padx=20)

            # زر الحذف
            ctk.CTkButton(
                actions,
                text="🗑️",
                width=40,
                height=40,
                fg_color="#1a0000",
                text_color=ACCENT_RED,
                hover_color="#330000",
                command=lambda i=_id: self.delete_item(i),
            ).pack(side="left", padx=5)

            # زر المعاينة التلقائية المضاف حديثاً
            ctk.CTkButton(
                actions,
                text="👁️ معاينة",
                width=80,
                height=40,
                fg_color="#111111",
                text_color=ACCENT_BLUE,
                border_width=1,
                border_color=ACCENT_BLUE,
                font=("Arial", 12, "bold"),
                command=lambda t=title, l=lang, c=dec_code: self.open_preview_window(
                    t, l, c
                ),
            ).pack(side="left", padx=5)

            # زر النسخ السريع
            ctk.CTkButton(
                actions,
                text="📋 نسخ",
                width=70,
                height=40,
                fg_color=ACCENT_BLUE,
                text_color="#000000",
                font=("Arial", 12, "bold"),
                command=lambda c=dec_code: self.copy_to_clipboard(c),
            ).pack(side="left", padx=5)

    # =====================================================
    # PREVIEW WINDOW ENGINE - محرك نافذة المعاينة المطور
    # =====================================================

    def open_preview_window(self, title, language, decrypted_code):
        """تفتح نافذة منفصلة لعرض ومعاينة الكود المشفر بالكامل"""
        preview_win = ctk.CTkToplevel(self)
        preview_win.title(f"معاينة آمنة - {title}")
        preview_win.geometry("900x650")
        preview_win.configure(fg_color=BG_MAIN)

        # تركيز النافذة في المقدمة لجعل التصفح أسلس
        preview_win.attributes("-topmost", True)
        preview_win.grab_set()

        # شريط بيانات الملف العلوي
        header_bar = ctk.CTkFrame(
            preview_win, fg_color="#0a0a0a", height=60, corner_radius=0
        )
        header_bar.pack(fill="x", side="top")

        ctk.CTkLabel(
            header_bar,
            text=f"📄 {title} ({language})",
            font=("Arial", 16, "bold"),
            text_color=ACCENT_GREEN,
        ).pack(side="right", padx=20, pady=15)

        # زر نسخ مخصص داخل نافذة المعاينة
        def copy_and_close():
            pyperclip.copy(decrypted_code)
            preview_win.destroy()
            self.status_msg("📋 تم نسخ الكود وإغلاق المعاينة!", ACCENT_GREEN)

        ctk.CTkButton(
            header_bar,
            text="📋 نسخ الكود كاملاً",
            fg_color=ACCENT_GREEN,
            text_color="#000000",
            font=("Arial", 12, "bold"),
            width=140,
            height=35,
            command=copy_and_close,
        ).pack(side="left", padx=20, pady=12)

        # صندوق محرر المعاينة النصي
        viewer_box = ctk.CTkTextbox(
            preview_win,
            fg_color="#020202",
            border_width=1,
            border_color="#1f1f1f",
            font=("Consolas", 14),
            text_color="#e0e0e0",
        )
        viewer_box.pack(fill="both", expand=True, padx=20, pady=20)

        # حقن الكود وجعله للقراءة فقط لضمان سلامة البيانات أثناء المعاينة
        viewer_box.insert("1.0", decrypted_code)
        viewer_box.configure(state="disabled")

    def toggle_select_all(self):
        state = self.select_all_var.get()
        for var in self.checkbox_vars.values():
            var.set(state)

    def check_select_all_state(self):
        if not self.checkbox_vars:
            return
        all_checked = all(var.get() == "on" for var in self.checkbox_vars.values())
        if all_checked:
            self.select_all_var.set("on")
        else:
            self.select_all_var.set("off")

    def delete_item(self, item_id):
        self.db.delete(item_id)
        add_log(f"Deleted Item ID: {item_id}")
        self.update_vault_list()

    def delete_selected_items(self):
        selected_ids = [
            fid for fid, var in self.checkbox_vars.items() if var.get() == "on"
        ]

        if not selected_ids:
            self.status_msg("⚠️ لم تقم بتحديد أي أكواد لحذفها!", ACCENT_RED)
            return

        self.db.delete_multiple(selected_ids)
        self.status_msg(
            f"🗑️ تم حذف {len(selected_ids)} من الأكواد بنجاح!", ACCENT_GREEN
        )
        self.update_vault_list()

    def copy_to_clipboard(self, text):
        pyperclip.copy(text)
        self.status_msg("📋 تم نسخ الكود بنجاح إلى الحافظة!", ACCENT_GREEN)

    # =====================================================
    # UTILS & SECURITY TIMERS
    # =====================================================

    def clear(self):
        if self.container:
            for w in self.container.winfo_children():
                w.destroy()

    def status_msg(self, text, color):
        if self.global_status_label and self.global_status_label.winfo_exists():
            self.global_status_label.configure(text=text, text_color=color)
            self.after(
                4000,
                lambda: (
                    self.global_status_label.configure(text="")
                    if self.global_status_label.winfo_exists()
                    else None
                ),
            )

    def reset_timer(self, e=None):
        self.last_activity = time.time()

    def start_auto_lock_checker(self):
        if self.engine and (time.time() - self.last_activity > AUTO_LOCK_TIME):
            self.lock_vault()
        else:
            self.after(2000, self.start_auto_lock_checker)

    def lock_vault(self):
        self.engine = None
        add_log("System Auto-Locked due to inactivity")
        self.show_login()
        self.start_auto_lock_checker()

    # =====================================================
    # THREADED ASYNC IMPORT ENGINE
    # =====================================================

    def trigger_import(self):
        folder_selected = ctk.filedialog.askdirectory(
            title="اختر المجلد الذي يحتوي على ملفاتك البرمجية"
        )
        if folder_selected:
            import_thread = threading.Thread(
                target=self.auto_import_codes, args=(folder_selected,), daemon=True
            )
            import_thread.start()
        else:
            self.status_msg("⚠️ تم إلغاء اختيار المجلد", ACCENT_RED)

    def auto_import_codes(self, target_folder):
        add_log(f"🔍 جاري مسح المجلد للاستيراد: {target_folder}")
        self.after(0, lambda: self.setup_import_progress_ui())

        code_extensions = [".py", ".cpp", ".cs", ".js", ".html"]
        all_files_to_import = []

        for root, dirs, files in os.walk(target_folder):
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext in code_extensions:
                    all_files_to_import.append(os.path.join(root, file))

        total_files = len(all_files_to_import)
        if total_files == 0:
            add_log("🏁 اكتمل الاستيراد. لم يتم العثور على ملفات متوافقة.")
            self.after(0, lambda: self._finalize_import(0))
            return

        imported_count = 0

        for index, file_path in enumerate(all_files_to_import):
            file_name = os.path.basename(file_path)
            ext = os.path.splitext(file_name)[1].lower()

            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()

                    if not content.strip():
                        continue

                    lines = content.splitlines()
                    purpose = "سكربت برمجي تلقائي"
                    if lines and (
                        lines[0].strip().startswith("#")
                        or lines[0].strip().startswith("//")
                    ):
                        purpose = lines[0].replace("#", "").replace("//", "").strip()

                    encrypted_code = self.engine.encrypt(content)

                    self.db.insert(
                        title=file_name,
                        language=ext.replace(".", "").upper(),
                        code=encrypted_code,
                        category=purpose,
                        created=datetime.now().strftime("%Y-%m-%d %H:%M"),
                    )

                    imported_count += 1
                    progress_value = (index + 1) / total_files
                    self.after(
                        0,
                        lambda p=progress_value, f=file_name: self.update_import_progress(
                            p, f
                        ),
                    )

            except Exception as e:
                add_log(f"❌ فشل استيراد الملف {file_name}: {e}")
                continue

        add_log(f"🏁 اكتمل الاستيراد التلقائي. تم إضافة {imported_count} ملف.")
        self.after(0, lambda: self._finalize_import(imported_count))

    def setup_import_progress_ui(self):
        self.clear()
        self.import_progress_frame = ctk.CTkFrame(
            self.container, fg_color="transparent"
        )
        self.import_progress_frame.place(relx=0.5, rely=0.5, anchor="center")

        self.import_status_lbl = ctk.CTkLabel(
            self.import_progress_frame,
            text="جاري فحص وتشفير الملفات دفعة واحدة...",
            font=("Arial", 16, "bold"),
            text_color=ACCENT_BLUE,
        )
        self.import_status_lbl.pack(pady=10)

        self.import_bar = ctk.CTkProgressBar(
            self.import_progress_frame,
            width=500,
            height=20,
            corner_radius=8,
            progress_color=ACCENT_GREEN,
            fg_color="#1a1a1a",
        )
        self.import_bar.pack(pady=10)
        self.import_bar.set(0)

        self.import_file_lbl = ctk.CTkLabel(
            self.import_progress_frame, text="", font=("Arial", 12), text_color=TEXT_DIM
        )
        self.import_file_lbl.pack(pady=5)

    def update_import_progress(self, progress, current_file):
        if hasattr(self, "import_bar") and self.import_bar.winfo_exists():
            self.import_bar.set(progress)
            self.import_file_lbl.configure(text=f"يتم الآن معالجة: {current_file}")

    def _finalize_import(self, count):
        self.vault()
        if count > 0:
            self.status_msg(
                f"✅ تم استيراد {count} ملف بنجاح وبدون أي تعليق!", ACCENT_GREEN
            )
        else:
            self.status_msg("⚠️ لم يتم استيراد أي ملفات جديدة.", ACCENT_RED)


# =========================================================
# RUN - تشغيل التطبيق
# =========================================================

if __name__ == "__main__":
    try:
        app = NexusCodeVault()
        app.mainloop()
    except Exception as e:
        add_log(f"Critical System Error: {e}")
