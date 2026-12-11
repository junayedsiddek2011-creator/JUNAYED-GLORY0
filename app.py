import os, re, json, time, shutil, sqlite3, subprocess, threading, hashlib, base64
from pathlib import Path
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / "bot_engine"
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data"))
INSTANCES = DATA / "instances"
DB = DATA / "users.db"
DATA.mkdir(parents=True, exist_ok=True)
INSTANCES.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-deploying")
FERNET = Fernet(base64.urlsafe_b64encode(hashlib.sha256(app.secret_key.encode()).digest()))
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
processes = {}
log_locks = {}
manager_lock = threading.Lock()
MAX_ACTIVE = int(os.environ.get("MAX_ACTIVE_BOTS", "10"))

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS bot_settings(
            user_id INTEGER PRIMARY KEY, region TEXT, uid TEXT, password TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id))""")
init_db()

def current_user():
    if "uid" not in session: return None
    with db() as con:
        return con.execute("SELECT id,username FROM users WHERE id=?", (session["uid"],)).fetchone()

def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not current_user(): return redirect(url_for("login"))
        return fn(*a, **kw)
    return wrapper

def instance_dir(uid):
    return INSTANCES / str(uid)

def running_for(uid):
    p = processes.get(uid)
    return bool(p and p.poll() is None)

def tail_log(uid, lines=120):
    path = instance_dir(uid) / "bot.log"
    if not path.exists(): return []
    try: return path.read_text(errors="replace").splitlines()[-lines:]
    except Exception: return []

def prepare_instance(uid, region, game_uid, game_password):
    dest = instance_dir(uid)
    if not (dest / "main.py").exists():
        shutil.copytree(ENGINE, dest, dirs_exist_ok=True)
    # A private per-user config: never share the uploaded accounts.json
    config = {
        "default_region": region,
        "rotate_hours": {"default": 6},
        "accounts": [{"region": region, "uid": game_uid, "password": game_password, "enabled": True}]
    }
    (dest / "accounts.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    # Do not copy secrets from the uploaded archive; only optional user-owned admin UID.
    (dest / ".env").write_text("", encoding="utf-8")
    (dest / "token.txt").touch(exist_ok=True)
    return dest

@app.route("/")
def index():
    return render_template("landing.html", user=current_user())

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username=request.form.get("username","").strip()
        password=request.form.get("password","")
        if not re.fullmatch(r"[A-Za-z0-9_]{3,24}", username):
            flash("Username must be 3–24 characters (letters, numbers, underscore).","error")
        elif len(password)<8:
            flash("Password must contain at least 8 characters.","error")
        else:
            try:
                with db() as con:
                    cur=con.execute("INSERT INTO users(username,password_hash) VALUES(?,?)",
                                    (username,generate_password_hash(password)))
                    session["uid"]=cur.lastrowid
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("That username is already taken.","error")
    return render_template("auth.html", mode="Create account")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        username=request.form.get("username","").strip()
        password=request.form.get("password","")
        with db() as con:
            user=con.execute("SELECT * FROM users WHERE username=?",(username,)).fetchone()
        if user and check_password_hash(user["password_hash"],password):
            session.clear(); session["uid"]=user["id"]
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.","error")
    return render_template("auth.html", mode="Sign in")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    user=current_user()
    with db() as con:
        settings=con.execute("SELECT region,uid FROM bot_settings WHERE user_id=?",(user["id"],)).fetchone()
    return render_template("dashboard.html", user=user, settings=settings,
                           running=running_for(user["id"]), logs=tail_log(user["id"],35))

@app.route("/configure", methods=["POST"])
@login_required
def configure():
    user=current_user()
    region=request.form.get("region","IND").upper().strip()
    game_uid=request.form.get("game_uid","").strip()
    game_password=request.form.get("game_password","").strip()
    allowed={"IND","BD","BR","US","SAC","NA","EU","ME","SG","ID","TH","VN","TW","PK","RU"}
    if region not in allowed or not game_uid.isdigit() or not game_password:
        flash("Enter a valid region, numeric game UID and password.","error")
        return redirect(url_for("dashboard"))
    if running_for(user["id"]):
        flash("Stop your bot before changing account settings.","error")
        return redirect(url_for("dashboard"))
    with db() as con:
        con.execute("""INSERT INTO bot_settings(user_id,region,uid,password) VALUES(?,?,?,?)
          ON CONFLICT(user_id) DO UPDATE SET region=excluded.region,uid=excluded.uid,password=excluded.password""",
          (user["id"],region,game_uid,FERNET.encrypt(game_password.encode()).decode()))
    flash("Private bot configuration saved.","success")
    return redirect(url_for("dashboard"))

@app.route("/bot/start", methods=["POST"])
@login_required
def start_bot():
    user=current_user(); uid=user["id"]
    with manager_lock:
        if running_for(uid):
            flash("Your bot is already running.","info"); return redirect(url_for("dashboard"))
        active=sum(1 for p in processes.values() if p.poll() is None)
        if active>=MAX_ACTIVE:
            flash("Server bot capacity is full. Try again later.","error"); return redirect(url_for("dashboard"))
        with db() as con:
            cfg=con.execute("SELECT * FROM bot_settings WHERE user_id=?",(uid,)).fetchone()
        if not cfg:
            flash("Save your game account settings first.","error"); return redirect(url_for("dashboard"))
        dest=prepare_instance(uid,cfg["region"],cfg["uid"],FERNET.decrypt(cfg["password"].encode()).decode())
        log_path=dest/"bot.log"
        log_file=open(log_path,"a",encoding="utf-8",buffering=1)
        try:
            p=subprocess.Popen([os.environ.get("PYTHON","python"),"main.py"],
                cwd=dest, stdout=log_file, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, start_new_session=True)
            processes[uid]=p
            log_file.close()
            flash("Bot process launched. Check live logs for connection status.","success")
        except Exception as e:
            log_file.close()
            flash("Could not start bot: "+str(e),"error")
    return redirect(url_for("dashboard"))

@app.route("/bot/stop", methods=["POST"])
@login_required
def stop_bot():
    uid=current_user()["id"]; p=processes.get(uid)
    if p and p.poll() is None:
        p.terminate()
        try: p.wait(timeout=8)
        except subprocess.TimeoutExpired: p.kill()
        flash("Your bot process has been stopped.","success")
    else: flash("No active bot process was found.","info")
    return redirect(url_for("dashboard"))

@app.route("/api/logs")
@login_required
def api_logs():
    uid=current_user()["id"]
    return jsonify({"running":running_for(uid),"lines":tail_log(uid,160)})

@app.route("/health")
def health():
    return jsonify({"status":"ok","service":"JUNAYED TCP WEB"})

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT","8080")))
