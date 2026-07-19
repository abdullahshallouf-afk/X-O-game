from flask import Flask, render_template_string, jsonify, request, session
import random
import time
import string

app = Flask(__name__)
app.secret_key = "super_secret_chaos_key_12345"

ROOMS = {}
SINGLE_GAMES = {}

def generate_room_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))

def get_best_move(board, size, player):
    opponent = "O" if player == "X" else "X"
    win_combinations = []
    if size == 3:
        win_combinations = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]]
    else:
        win_combinations = [
            [0,1,2,3],[4,5,6,7],[8,9,10,11],[12,13,14,15],
            [0,4,8,12],[1,5,9,13],[2,6,10,14],[3,7,11,15],
            [0,5,10,15],[3,6,9,12]
        ]
    for combo in win_combinations:
        marks = [board[i] for i in combo]
        if marks.count(player) == len(combo) - 1 and marks.count("") == 1:
            return combo[marks.index("")]
    for combo in win_combinations:
        marks = [board[i] for i in combo]
        if marks.count(opponent) == len(combo) - 1 and marks.count("") == 1:
            return combo[marks.index("")]
    empty_cells = [i for i, val in enumerate(board) if val == ""]
    return random.choice(empty_cells) if empty_cells else None

def make_computer_move(game):
    board = game["board"]
    size = game["grid_size"]
    diff = game["difficulty"]
    empty_cells = [i for i, val in enumerate(board) if val == ""]
    if not empty_cells:
        return
    
    if diff == "easy":
        move = random.choice(empty_cells)
    elif diff == "medium":
        if random.random() < 0.5:
            move = get_best_move(board, size, "O")
            if move is None: move = random.choice(empty_cells)
        else:
            move = random.choice(empty_cells)
    else: # صعب
        move = get_best_move(board, size, "O")
        if move is None: move = random.choice(empty_cells)
        
    board[move] = "O"

def check_winner(board, size):
    if size == 3:
        combos = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]]
    else:
        combos = [
            [0,1,2,3],[4,5,6,7],[8,9,10,11],[12,13,14,15],
            [0,4,8,12],[1,5,9,13],[2,6,10,14],[3,7,11,15],
            [0,5,10,15],[3,6,9,12]
        ]
    for combo in combos:
        first = board[combo[0]]
        if first != "" and all(board[i] == first for i in combo):
            return first
    if "" not in board:
        return "Draw"
    return None

def update_timers(game, is_single=False):
    if game["status"] in ["playing", "choosing_single"]:
        now = time.time()
        elapsed_total = now - game["game_start_time"]
        if elapsed_total >= 300:
            game["status"] = "game_over"
            return
        if game["status"] == "playing":
            elapsed_turn = now - game["last_star_time"]
            if elapsed_turn >= 60:
                game["status"] = "choosing_single" if is_single else "choosing"
                game["board"] = []
                game["winner"] = None
                game["last_star_time"] = now

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>لعبة X-O المارثونية</title>
    <style>
        body { font-family: sans-serif; background-color: #1a1a2e; color: #fff; text-align: center; padding: 20px; }
        .container { max-width: 500px; margin: 0 auto; background: #162447; padding: 25px; border-radius: 15px; }
        .hidden { display: none; }
        input, button { padding: 12px 20px; margin: 10px; font-size: 16px; border-radius: 8px; border: none; }
        input { background: #e4e4e4; color: #333; text-align: center; width: 70%; }
        button { background: #e43f5a; color: white; cursor: pointer; font-weight: bold; }
        .board { display: grid; margin: 20px auto; justify-content: center; gap: 8px; }
        .board-3 { grid-template-columns: repeat(3, 80px); }
        .board-4 { grid-template-columns: repeat(4, 70px); }
        .cell { background: #1f4068; border-radius: 8px; font-size: 32px; font-weight: bold; display: flex; align-items: center; justify-content: center; cursor: pointer; height: 80px; }
        .cell.highlight { background: #28a745 !important; }
        .status-box { background: #0f3460; padding: 10px; border-radius: 8px; margin: 15px 0; }
        .timer { color: #e43f5a; font-weight: bold; font-size: 20px; }
        .mode-btn { background: #1f4068; width: 80%; }
        .mode-btn:hover { background: #e43f5a; }
    </style>
</head>
<body>
    <div class="container">
        <h1>لعبة X-O الغدر والوقت ⏱️</h1>
        
        <!-- 1. شاشة الاسم -->
        <div id="screen-name">
            <h3>مرحباً بك! أدخل اسمك للبدء:</h3>
            <input type="text" id="name-input" placeholder="اكتب اسمك هنا"><br>
            <button onclick="saveName()">المتابعة ➡️</button>
        </div>

        <!-- 2. شاشة اختيار الطور -->
        <div id="screen-mode" class="hidden">
            <h3 id="welcome-msg"></h3>
            <p>اختر طور اللعب:</p>
            <button class="mode-btn" onclick="setMode('single')">👤 لعب مفرد (ضد الكمبيوتر)</button>
            <button class="mode-btn" onclick="setMode('multi')">👥 لعب مزدوج (أونلاين)</button>
        </div>

        <!-- 3. شاشة إعداد اللعب المفرد -->
        <div id="screen-single-setup" class="hidden">
            <h3>* إعداد اللعب المفرد (النجمة) *</h3>
            <p>اختر مستوى الصعوبة:</p>
            <select id="diff-select" style="padding:10px; font-size:16px; border-radius:5px; margin-bottom:15px;">
                <option value="easy">سهل 🟢</option>
                <option value="medium">متوسط 🟡</option>
                <option value="hard">صعب 🔴</option>
            </select>
            <p>اختر حجم المصفوفة:</p>
            <button onclick="startSingleGame(3)">مصفوفة ثلاثية (3x3)</button>
            <button onclick="startSingleGame(4)">مصفوفة رباعية (4x4)</button>
            <div class="status-box">الوقت الكلي المتبقي: <span id="total-timer-single-choose" class="timer">05:00</span></div>
        </div>

        <!-- 4. شاشة أونلاين: دخول وإنشاء الغرف -->
        <div id="screen-auth" class="hidden">
            <button onclick="createRoom()">إنشاء غرفة جديدة</button>
            <p>أو</p>
            <input type="text" id="room-input" placeholder="أدخل كود الغرفة"><br>
            <button onclick="joinRoom()">دخول الغرفة</button>
            <br><button style="background:#333;" onclick="showScreen('screen-mode')">⬅️ العودة</button>
        </div>

        <!-- 5. شاشة انتظار اللاعب الآخر -->
        <div id="screen-wait" class="hidden">
            <div class="status-box">كود الغرفة: <h2 id="display-code" style="color:#e43f5a;"></h2></div>
            <div id="creator-controls" class="hidden">
                <p>اكتب <b>*تم</b> وبدء اللعبة:</p>
                <input type="text" id="cmd-input" placeholder="اكتب *تم هنا">
                <button onclick="sendCmd()">إرسال</button>
            </div>
            <div id="joiner-wait-msg" class="hidden"><p>بانتظار المنشئ ليكتب *تم ويبدأ...</p></div>
        </div>

        <!-- 6. شاشة اختيار الحجم للمنشئ -->
        <div id="screen-choose" class="hidden">
            <h3>* مرحلة الاختيار أونلاين *</h3>
            <div id="creator-mode-buttons" class="hidden">
                <button onclick="selectMode(3)">مصفوفة ثلاثية (3x3)</button>
                <button onclick="selectMode(4)">مصفوفة رباعية (4x4)</button>
            </div>
            <div id="joiner-choose-msg" class="hidden"><p>المنشئ يختار الحجم الآن...</p></div>
            <div class="status-box">الوقت المتبقي: <span id="total-timer-choose" class="timer">05:00</span></div>
        </div>

        <!-- 7. شاشة اللعب الفعلي (مشتركة) -->
        <div id="screen-play" class="hidden">
            <div class="status-box"><span id="role-msg"></span> | <span id="turn-msg"></span></div>
            <div class="status-box">الوقت الكلي: <span id="total-timer" class="timer">--:--</span> | النجمة بعد: <span id="reset-timer" style="color:#28a745;">60</span>ث</div>
            <div id="main-board" class="board"></div>
            <button id="help-btn" onclick="getHelp()">💡 مساعدة (مرة واحدة)</button>
        </div>

        <!-- 8. شاشة انتهاء الخمس دقائق -->
        <div id="screen-over" class="hidden">
            <h2>⏱️ انتهت الـ 5 دقائق!</h2>
            <button onclick="restartGame()">إعادة تشغيل من الأول وجديد</button>
        </div>
    </div>

    <script>
        let myName = "";
        async function syncState() {
            try {
                const res = await fetch('/api/state');
                const data = await res.json();
                
                if (!data.has_name) { showScreen('screen-name'); return; }
                myName = data.name;
                document.getElementById('welcome-msg').innerText = `أهلاً بك يا ${myName}!`;
                
                if (data.game_type === 'none') {
                    if(document.getElementById('screen-mode').classList.contains('hidden') && document.getElementById('screen-name').classList.contains('hidden')) {
                         showScreen('screen-mode');
                    }
                    return;
                }
                
                const game = data.game;
                
                if (game.status === 'choosing_single') {
                    showScreen('screen-single-setup');
                    updateTotalTimerDisplay(game.time_left);
                    return;
                }
                
                if (game.status === 'waiting') {
                    showScreen('screen-wait');
                    document.getElementById('display-code').innerText = game.code;
                    if (data.is_creator) {
                        document.getElementById('creator-controls').classList.remove('hidden');
                        document.getElementById('joiner-wait-msg').classList.add('hidden');
                    } else {
                        document.getElementById('creator-controls').classList.add('hidden');
                        document.getElementById('joiner-wait-msg').classList.remove('hidden');
                    }
                } else if (game.status === 'choosing') {
                    showScreen('screen-choose');
                    updateTotalTimerDisplay(game.time_left);
                    if (data.is_creator) {
                        document.getElementById('creator-mode-buttons').classList.remove('hidden');
                        document.getElementById('joiner-choose-msg').classList.add('hidden');
                    } else {
                        document.getElementById('creator-mode-buttons').classList.add('hidden');
                        document.getElementById('joiner-choose-msg').classList.remove('hidden');
                    }
                } else if (game.status === 'playing') {
                    showScreen('screen-play');
                    updateTotalTimerDisplay(game.time_left);
                    document.getElementById('reset-timer').innerText = Math.max(0, Math.floor(game.star_time_left));
                    
                    if(data.game_type === 'single') {
                        document.getElementById('role-msg').innerText = `يلعب: ${myName} (X) ضد الكمبيوتر (O) [${game.difficulty}]`;
                    } else {
                        document.getElementById('role-msg').innerText = `رموزك: ${data.role}`;
                    }
                    
                    if (game.winner) {
                        if(game.winner === 'Draw') document.getElementById('turn-msg').innerText = "تعادل! 🤝";
                        else document.getElementById('turn-msg').innerText = `الفائز: ${game.winner}! 🎉`;
                    } else {
                        document.getElementById('turn-msg').innerText = `دور: ${game.turn}`;
                    }
                    
                    const boardDiv = document.getElementById('main-board');
                    boardDiv.innerHTML = '';
                    boardDiv.className = `board board-${game.grid_size}`;
                    
                    const sizePx = game.grid_size === 3 ? '80px' : '70px';
                    game.board.forEach((cellVal, idx) => {
                        const cell = document.createElement('div');
                        cell.className = 'cell';
                        cell.style.width = sizePx;
                        cell.style.height = sizePx;
                        cell.innerText = cellVal;
                        cell.onclick = () => makeMove(idx);
                        boardDiv.appendChild(cell);
                    });
                    document.getElementById('help-btn').disabled = data.used_help;
                } else if (game.status === 'game_over') { showScreen('screen-over'); }
            } catch (e) {}
        }

        function showScreen(id) {
            ['screen-name', 'screen-mode', 'screen-single-setup', 'screen-auth', 'screen-wait', 'screen-choose', 'screen-play', 'screen-over'].forEach(s => document.getElementById(s).classList.add('hidden'));
            document.getElementById(id).classList.remove('hidden');
        }

        function updateTotalTimerDisplay(secs) {
            const m = Math.floor(secs / 60).toString().padStart(2, '0');
            const s = Math.floor(secs % 60).toString().padStart(2, '0');
            if(document.getElementById('total-timer')) document.getElementById('total-timer').innerText = `${m}:${s}`;
            if(document.getElementById('total-timer-choose')) document.getElementById('total-timer-choose').innerText = `${m}:${s}`;
            if(document.getElementById('total-timer-single-choose')) document.getElementById('total-timer-single-choose').innerText = `${m}:${s}`;
        }

        async function saveName() {
            const name = document.getElementById('name-input').value.trim();
            if(!name) return;
            await fetch('/api/set_name', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ name: name }) });
            showScreen('screen-mode');
            syncState();
        }

        async function setMode(mode) {
            if(mode === 'single') {
                await fetch('/api/init_single', { method: 'POST' });
                showScreen('screen-single-setup');
            } else {
                showScreen('screen-auth');
            }
        }

        async function startSingleGame(size) {
            const diff = document.getElementById('diff-select').value;
            await fetch('/api/start_single', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ size: size, difficulty: diff }) });
            syncState();
        }

        async function createRoom() { await fetch('/api/create', { method: 'POST' }); syncState(); }
        async function joinRoom() {
            const c = document.getElementById('room-input').value.toUpperCase().trim();
            await fetch('/api/join', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ code: c }) });
            syncState();
        }
        async function sendCmd() {
            const cmd = document.getElementById('cmd-input').value.trim();
            await fetch('/api/command', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ command: cmd }) });
            syncState();
        }
        async function selectMode(size) {
            await fetch('/api/select_mode', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ size: size }) });
            syncState();
        }
        async function makeMove(idx) {
            await fetch('/api/move', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ index: idx }) });
            syncState();
        }
        async function getHelp() {
            const res = await fetch('/api/help');
            const data = await res.json();
            if (data.success) {
                const cells = document.querySelectorAll('.cell');
                cells[data.best_index].classList.add('highlight');
            }
        }
        async function restartGame() { await fetch('/api/restart', { method: 'POST' }); syncState(); }
        setInterval(syncState, 1000);
    </script>
</body>
</html>
"""

@app.before_request
def ensure_player_id():
    if "player_id" not in session:
        session["player_id"] = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))

@app.route('/')
def index(): return render_template_string(HTML_TEMPLATE)

@app.route('/api/set_name', methods=['POST'])
def api_set_name():
    session["name"] = request.json.get("name", "لاعب")
    return jsonify({"success": True})

@app.route('/api/init_single', methods=['POST'])
def api_init_single():
    p_id = session["player_id"]
    SINGLE_GAMES[p_id] = {
        "status": "choosing_single", "grid_size": 3, "board": [], "turn": "X", "winner": None,
        "difficulty": "easy", "used_help": False, "game_start_time": time.time(), "last_star_time": time.time()
    }
    session["room_code"] = None # إلغاء الغرفة المشتركة لو وجدت
    session["game_type"] = "single"
    return jsonify({"success": True})

@app.route('/api/start_single', methods=['POST'])
def api_start_single():
    p_id = session["player_id"]
    size = request.json.get("size", 3)
    diff = request.json.get("difficulty", "easy")
    if p_id in SINGLE_GAMES:
        g = SINGLE_GAMES[p_id]
        g["grid_size"] = size
        g["difficulty"] = diff
        g["board"] = [""] * (size * size)
        g["status"] = "playing"
        g["turn"] = "X"
        g["winner"] = None
        g["last_star_time"] = time.time()
        return jsonify({"success": True})
    return jsonify({"success": False})

@app.route('/api/state')
def api_state():
    p_id = session.get("player_id")
    has_name = "name" in session
    g_type = session.get("game_type", "none")
    
    if g_type == "single" and p_id in SINGLE_GAMES:
        g = SINGLE_GAMES[p_id]
        update_timers(g, is_single=True)
        now = time.time()
        time_left = max(0, 300 - (now - g["game_start_time"]))
        star_time_left = max(0, 60 - (now - g["last_star_time"]))
        return jsonify({
            "has_name": has_name, "name": session.get("name"), "game_type": "single", "used_help": g["used_help"],
            "game": {
                "status": g["status"], "grid_size": g["grid_size"], "board": g["board"], "turn": g["turn"],
                "winner": g["winner"], "difficulty": g["difficulty"], "time_left": time_left, "star_time_left": star_time_left
            }
        })
        
    r_code = session.get("room_code")
    if r_code in ROOMS:
        room = ROOMS[r_code]
        update_timers(room, is_single=False)
        is_creator = (room["creator_id"] == p_id)
        role = "X" if is_creator else "O"
        used_help = room["creator_used_help"] if is_creator else room["joiner_used_help"]
        now = time.time()
        time_left = max(0, 300 - (now - room["game_start_time"])) if room["game_start_time"] else 300
        star_time_left = max(0, 60 - (now - room["last_star_time"])) if room["last_star_time"] else 60
        return jsonify({
            "has_name": has_name, "name": session.get("name"), "game_type": "multi", "is_creator": is_creator, "role": role, "used_help": used_help,
            "game": {
                "code": room["code"], "status": room["status"], "grid_size": room["grid_size"], "board": room["board"],
                "turn": room["turn"], "winner": room["winner"], "time_left": time_left, "star_time_left": star_time_left
            }
        })
    return jsonify({"has_name": has_name, "name": session.get("name"), "game_type": "none"})

@app.route('/api/create', methods=['POST'])
def api_create():
      
