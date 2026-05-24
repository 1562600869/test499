#!/usr/bin/env python3
import http.server
import socketserver
import sqlite3
import json
import os
import urllib.parse
import re

PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'english_practice.db')

PRESET_SCENES = [
    {
        'name': '点餐',
        'name_en': 'Ordering Food',
        'icon': '🍔',
        'dialogues': [
            {'en': 'Welcome to our restaurant. Do you have a reservation?', 'zh': '欢迎光临。请问您有预订吗？'},
            {'en': 'A table for two, please.', 'zh': '请给我们一张两人桌。'},
            {'en': 'May I have the menu, please?', 'zh': '请给我菜单好吗？'},
            {'en': 'What would you like to order?', 'zh': '您想点些什么？'},
            {'en': 'I\'d like a hamburger and a Coke, please.', 'zh': '我想要一个汉堡和一杯可乐。'},
            {'en': 'How would you like your steak cooked?', 'zh': '您的牛排要几分熟？'},
            {'en': 'Medium rare, please.', 'zh': '三分熟，谢谢。'},
            {'en': 'Would you like anything else?', 'zh': '您还需要别的吗？'},
            {'en': 'No, that\'s all for now.', 'zh': '不用了，暂时就这些。'},
            {'en': 'Could I have the bill, please?', 'zh': '请把账单给我好吗？'},
            {'en': 'Keep the change.', 'zh': '不用找零了。'}
        ],
        'expressions': [
            {'en': 'I\'d like to order...', 'zh': '我想点...'},
            {'en': 'What do you recommend?', 'zh': '你推荐什么？'},
            {'en': 'This is delicious!', 'zh': '这个很好吃！'},
            {'en': 'Check, please.', 'zh': '买单，谢谢。'}
        ]
    },
    {
        'name': '问路',
        'name_en': 'Asking for Directions',
        'icon': '🗺️',
        'dialogues': [
            {'en': 'Excuse me, could you help me?', 'zh': '打扰一下，您能帮我个忙吗？'},
            {'en': 'I\'m looking for the subway station.', 'zh': '我在找地铁站。'},
            {'en': 'Go straight ahead for two blocks.', 'zh': '往前走两个街区。'},
            {'en': 'Turn left at the next intersection.', 'zh': '在下一个路口左转。'},
            {'en': 'It\'s on your right side.', 'zh': '就在你的右边。'},
            {'en': 'How long will it take to walk there?', 'zh': '走到那里要多长时间？'},
            {'en': 'About ten minutes on foot.', 'zh': '步行大约十分钟。'},
            {'en': 'Is there a bus that goes there?', 'zh': '有公交车去那里吗？'},
            {'en': 'You can take bus number 15.', 'zh': '你可以坐15路公交车。'},
            {'en': 'Thank you very much for your help.', 'zh': '非常感谢你的帮助。'},
            {'en': 'You\'re welcome. Have a nice day!', 'zh': '不客气，祝你愉快！'}
        ],
        'expressions': [
            {'en': 'Where is the nearest...?', 'zh': '最近的...在哪里？'},
            {'en': 'I\'m lost.', 'zh': '我迷路了。'},
            {'en': 'Can you show me on the map?', 'zh': '你能在地图上指给我看吗？'},
            {'en': 'Is it far from here?', 'zh': '离这儿远吗？'}
        ]
    },
    {
        'name': '求职面试',
        'name_en': 'Job Interview',
        'icon': '💼',
        'dialogues': [
            {'en': 'Good morning. Please have a seat.', 'zh': '早上好，请坐。'},
            {'en': 'Thank you for inviting me today.', 'zh': '感谢您今天邀请我来。'},
            {'en': 'Tell me about yourself.', 'zh': '请介绍一下你自己。'},
            {'en': 'I graduated from Peking University with a degree in Computer Science.', 'zh': '我毕业于北京大学计算机科学专业。'},
            {'en': 'What are your strengths?', 'zh': '你的优点是什么？'},
            {'en': 'I\'m a quick learner and I work well in teams.', 'zh': '我学习能力强，善于团队合作。'},
            {'en': 'Where do you see yourself in five years?', 'zh': '你五年内的职业规划是什么？'},
            {'en': 'Why do you want to work for our company?', 'zh': '你为什么想加入我们公司？'},
            {'en': 'What\'s your expected salary?', 'zh': '你的期望薪资是多少？'},
            {'en': 'Do you have any questions for us?', 'zh': '你有什么想问我们的吗？'},
            {'en': 'We\'ll let you know our decision by next week.', 'zh': '我们会在下周前通知你结果。'}
        ],
        'expressions': [
            {'en': 'I have extensive experience in...', 'zh': '我在...方面有丰富的经验。'},
            {'en': 'I\'m very interested in this position.', 'zh': '我对这个职位非常感兴趣。'},
            {'en': 'I believe I\'m a good fit for this role.', 'zh': '我相信我很适合这个职位。'},
            {'en': 'Looking forward to hearing from you.', 'zh': '期待您的回复。'}
        ]
    },
    {
        'name': '日常闲聊',
        'name_en': 'Small Talk',
        'icon': '☕',
        'dialogues': [
            {'en': 'Hi, how are you doing today?', 'zh': '嗨，你好吗？'},
            {'en': 'Pretty good, thanks. And you?', 'zh': '不错，谢谢。你呢？'},
            {'en': 'What a beautiful day today!', 'zh': '今天天气真好！'},
            {'en': 'Did you watch the game last night?', 'zh': '你昨晚看比赛了吗？'},
            {'en': 'Have you seen any good movies lately?', 'zh': '你最近看什么好电影了吗？'},
            {'en': 'What do you do for fun on weekends?', 'zh': '你周末都玩些什么？'},
            {'en': 'I like to go hiking with my friends.', 'zh': '我喜欢和朋友去远足。'},
            {'en': 'That sounds really interesting!', 'zh': '听起来很有意思！'},
            {'en': 'Long time no see! How have you been?', 'zh': '好久不见！最近怎么样？'},
            {'en': 'It was great catching up with you.', 'zh': '和你聊天真开心。'},
            {'en': 'See you later! Take care.', 'zh': '回头见！保重。'}
        ],
        'expressions': [
            {'en': 'How\'s it going?', 'zh': '最近怎么样？'},
            {'en': 'What\'s new?', 'zh': '有什么新鲜事？'},
            {'en': 'That\'s awesome!', 'zh': '太棒了！'},
            {'en': 'I couldn\'t agree more.', 'zh': '我完全同意。'}
        ]
    },
    {
        'name': '购物',
        'name_en': 'Shopping',
        'icon': '🛒',
        'dialogues': [
            {'en': 'May I help you find something?', 'zh': '我能帮您找什么吗？'},
            {'en': 'I\'m just browsing, thanks.', 'zh': '我只是随便看看，谢谢。'},
            {'en': 'Can I try this on?', 'zh': '我可以试穿一下吗？'},
            {'en': 'Where are the fitting rooms?', 'zh': '试衣间在哪里？'},
            {'en': 'How much is this?', 'zh': '这个多少钱？'},
            {'en': 'It\'s on sale today, 30% off.', 'zh': '今天打折，打七折。'},
            {'en': 'Do you have this in a smaller size?', 'zh': '这个有小一号的吗？'},
            {'en': 'What color do you have?', 'zh': '有什么颜色的？'},
            {'en': 'Can I pay by credit card?', 'zh': '我可以刷信用卡吗？'},
            {'en': 'Do you have a return policy?', 'zh': '你们有退货政策吗？'},
            {'en': 'I\'ll take it. Please wrap it up for me.', 'zh': '我买了，请帮我包起来。'}
        ],
        'expressions': [
            {'en': 'Do you have any discounts?', 'zh': '有折扣吗？'},
            {'en': 'It\'s a little too expensive.', 'zh': '有点太贵了。'},
            {'en': 'I\'ll think about it.', 'zh': '我再考虑一下。'},
            {'en': 'Is this genuine?', 'zh': '这个是正品吗？'}
        ]
    },
    {
        'name': '酒店入住',
        'name_en': 'Hotel Check-in',
        'icon': '🏨',
        'dialogues': [
            {'en': 'Good evening. How may I help you?', 'zh': '晚上好，有什么可以帮您？'},
            {'en': 'I have a reservation under the name of Smith.', 'zh': '我以Smith的名字预订了房间。'},
            {'en': 'Let me check your reservation.', 'zh': '让我查一下您的预订。'},
            {'en': 'Could you fill out this form, please?', 'zh': '请填写这张表好吗？'},
            {'en': 'May I see your ID and credit card?', 'zh': '我可以看一下您的身份证和信用卡吗？'},
            {'en': 'Your room is on the 5th floor, number 512.', 'zh': '您的房间在5楼，512号。'},
            {'en': 'What time is breakfast served?', 'zh': '早餐几点供应？'},
            {'en': 'Breakfast is from 7 to 10 AM on the second floor.', 'zh': '早餐7点到10点在二楼供应。'},
            {'en': 'Could I have a wake-up call at 6 AM?', 'zh': '可以早上6点叫我起床吗？'},
            {'en': 'What time is check-out?', 'zh': '退房时间是几点？'},
            {'en': 'Check-out is at 12 noon. Enjoy your stay!', 'zh': '退房时间是中午12点。祝您入住愉快！'}
        ],
        'expressions': [
            {'en': 'I\'d like to check in, please.', 'zh': '我要办理入住。'},
            {'en': 'Do you have a non-smoking room?', 'zh': '有无烟房吗？'},
            {'en': 'The Wi-Fi isn\'t working in my room.', 'zh': '我房间的Wi-Fi用不了。'},
            {'en': 'Could I have an extra towel?', 'zh': '能再给我一条毛巾吗？'}
        ]
    }
]


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scenes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            name_en TEXT NOT NULL,
            icon TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dialogues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scene_id INTEGER,
            en_text TEXT NOT NULL,
            zh_text TEXT NOT NULL,
            FOREIGN KEY (scene_id) REFERENCES scenes(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expressions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scene_id INTEGER,
            en_text TEXT NOT NULL,
            zh_text TEXT NOT NULL,
            FOREIGN KEY (scene_id) REFERENCES scenes(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            en_text TEXT NOT NULL,
            zh_text TEXT NOT NULL,
            scene_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS practice_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scene_id INTEGER,
            scene_name TEXT,
            original_text TEXT NOT NULL,
            user_text TEXT,
            match_score REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('SELECT COUNT(*) FROM scenes')
    count = cursor.fetchone()[0]
    if count == 0:
        for scene in PRESET_SCENES:
            cursor.execute('INSERT INTO scenes (name, name_en, icon) VALUES (?, ?, ?)',
                         (scene['name'], scene['name_en'], scene['icon']))
            scene_id = cursor.lastrowid
            for d in scene['dialogues']:
                cursor.execute('INSERT INTO dialogues (scene_id, en_text, zh_text) VALUES (?, ?, ?)',
                             (scene_id, d['en'], d['zh']))
            for e in scene['expressions']:
                cursor.execute('INSERT INTO expressions (scene_id, en_text, zh_text) VALUES (?, ?, ?)',
                             (scene_id, e['en'], e['zh']))

    conn.commit()
    conn.close()


def normalize_text(text):
    text = text.lower()
    text = re.sub(r'[^\w\s\u4e00-\u9fff]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def normalize_text_for_match(text):
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def tokenize(text):
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)
    words = text.split(' ')
    words = [w for w in words if w]
    return words

def calculate_match(original, user):
    orig_words = tokenize(original)
    user_words = tokenize(user)
    
    if not orig_words:
        return 100.0 if not user_words else 0.0, [], [], []
    
    orig_set = set(orig_words)
    user_set = set(user_words)
    
    matches = sum(1 for w in orig_words if w in user_set)
    match_score = (matches / len(orig_words)) * 100
    
    common = []
    missing = []
    extra = []
    
    for w in orig_words:
        if w in user_set:
            common.append(w)
        else:
            missing.append(w)
    
    for w in user_words:
        if w not in orig_set:
            extra.append(w)
    
    return round(match_score, 2), common, missing, extra


def get_word_diffs(original, user):
    orig_words = tokenize(original)
    user_words = tokenize(user)
    
    orig_set = set(orig_words)
    user_set = set(user_words)
    
    orig_diffs = []
    for w in orig_words:
        orig_diffs.append({
            'word': w,
            'type': 'correct' if w in user_set else 'incorrect'
        })
    
    user_diffs = []
    for w in user_words:
        user_diffs.append({
            'word': w,
            'type': 'correct' if w in orig_set else 'incorrect'
        })
    
    return {
        'original_diffs': orig_diffs,
        'user_diffs': user_diffs
    }


class RequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        
        if parsed.path == '/' or parsed.path == '/index.html':
            self.serve_file(os.path.join(BASE_DIR, 'templates', 'index.html'), 'text/html; charset=utf-8')
        elif parsed.path.startswith('/static/'):
            file_path = os.path.join(BASE_DIR, parsed.path.lstrip('/'))
            if os.path.exists(file_path):
                if file_path.endswith('.css'):
                    self.serve_file(file_path, 'text/css; charset=utf-8')
                elif file_path.endswith('.js'):
                    self.serve_file(file_path, 'application/javascript; charset=utf-8')
                else:
                    self.serve_file(file_path, 'application/octet-stream')
            else:
                self.send_error(404)
        elif parsed.path == '/api/scenes':
            self.handle_get_scenes()
        elif parsed.path == '/api/scene':
            self.handle_get_scene_detail(parsed.query)
        elif parsed.path == '/api/favorites':
            self.handle_get_favorites()
        elif parsed.path == '/api/records':
            self.handle_get_records()
        elif parsed.path == '/api/search':
            self.handle_search(parsed.query)
        else:
            self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        
        if parsed.path == '/api/match':
            self.handle_match()
        elif parsed.path == '/api/favorites':
            self.handle_add_favorite()
        elif parsed.path == '/api/records':
            self.handle_add_record()
        elif parsed.path == '/api/scenes/custom':
            self.handle_add_custom_scene()
        else:
            self.send_error(404)

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        
        if parsed.path.startswith('/api/favorites/'):
            fav_id = parsed.path.split('/')[-1]
            self.handle_delete_favorite(fav_id)
        elif parsed.path == '/api/records':
            self.handle_clear_records()
        else:
            self.send_error(404)

    def serve_file(self, path, content_type):
        try:
            with open(path, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', len(content))
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_error(404)

    def send_json_response(self, data, status=200):
        content = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', len(content))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(content)

    def handle_get_scenes(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM scenes ORDER BY id')
        scenes = [dict(row) for row in cursor.fetchall()]
        conn.close()
        self.send_json_response({'scenes': scenes})

    def handle_get_scene_detail(self, query):
        params = urllib.parse.parse_qs(query)
        scene_id = params.get('id', [None])[0]
        
        if not scene_id:
            self.send_json_response({'error': 'scene id required'}, 400)
            return
        
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM scenes WHERE id = ?', (scene_id,))
        scene = cursor.fetchone()
        if not scene:
            conn.close()
            self.send_json_response({'error': 'scene not found'}, 404)
            return
        
        cursor.execute('SELECT id, en_text, zh_text FROM dialogues WHERE scene_id = ?', (scene_id,))
        dialogues = [dict(row) for row in cursor.fetchall()]
        
        cursor.execute('SELECT id, en_text, zh_text FROM expressions WHERE scene_id = ?', (scene_id,))
        expressions = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        
        self.send_json_response({
            'scene': dict(scene),
            'dialogues': dialogues,
            'expressions': expressions
        })

    def handle_get_favorites(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM favorites ORDER BY created_at DESC')
        favorites = [dict(row) for row in cursor.fetchall()]
        conn.close()
        self.send_json_response({'favorites': favorites})

    def handle_add_favorite(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        data = json.loads(body.decode('utf-8'))
        
        en_text = data.get('en_text', '')
        zh_text = data.get('zh_text', '')
        scene_name = data.get('scene_name', '')
        
        if not en_text or not zh_text:
            self.send_json_response({'error': 'en_text and zh_text required'}, 400)
            return
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM favorites WHERE en_text = ?', (en_text,))
        existing = cursor.fetchone()
        if existing:
            conn.close()
            self.send_json_response({'message': 'already exists', 'id': existing[0]})
            return
        
        cursor.execute('INSERT INTO favorites (en_text, zh_text, scene_name) VALUES (?, ?, ?)',
                       (en_text, zh_text, scene_name))
        fav_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        self.send_json_response({'message': 'added', 'id': fav_id}, 201)

    def handle_delete_favorite(self, fav_id):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM favorites WHERE id = ?', (fav_id,))
        conn.commit()
        conn.close()
        self.send_json_response({'message': 'deleted'})

    def handle_get_records(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM practice_records ORDER BY created_at DESC LIMIT 100')
        records = [dict(row) for row in cursor.fetchall()]
        conn.close()
        self.send_json_response({'records': records})

    def handle_add_record(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        data = json.loads(body.decode('utf-8'))
        
        scene_id = data.get('scene_id')
        scene_name = data.get('scene_name', '')
        original_text = data.get('original_text', '')
        user_text = data.get('user_text', '')
        match_score = data.get('match_score', 0)
        
        if not original_text:
            self.send_json_response({'error': 'original_text required'}, 400)
            return
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO practice_records (scene_id, scene_name, original_text, user_text, match_score)
            VALUES (?, ?, ?, ?, ?)
        ''', (scene_id, scene_name, original_text, user_text, match_score))
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        self.send_json_response({'message': 'recorded', 'id': record_id}, 201)

    def handle_clear_records(self):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM practice_records')
        conn.commit()
        conn.close()
        self.send_json_response({'message': 'cleared'})

    def handle_match(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        data = json.loads(body.decode('utf-8'))
        
        original = data.get('original', '')
        user = data.get('user', '')
        
        match_score, common, missing, extra = calculate_match(original, user)
        diffs = get_word_diffs(original, user)
        
        self.send_json_response({
            'match_score': match_score,
            'common_words': common,
            'missing_words': missing,
            'extra_words': extra,
            'word_diffs': diffs
        })

    def handle_search(self, query):
        params = urllib.parse.parse_qs(query)
        keyword = params.get('q', [''])[0]
        
        if not keyword:
            self.send_json_response({'results': []})
            return
        
        keyword_norm = normalize_text(keyword)
        keywords = keyword_norm.split() if keyword_norm else [keyword]
        
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        results = []
        
        def calc_match(row, text_type):
            en_norm = normalize_text(row['en_text'])
            zh_norm = normalize_text(row['zh_text'])
            scene_norm = normalize_text(row['scene_name'])
            scene_en_norm = normalize_text(row['scene_name_en'])
            score = 0
            for kw in keywords:
                if kw in en_norm:
                    score += 3
                if kw in zh_norm:
                    score += 2
                if kw in scene_norm:
                    score += 4
                if kw in scene_en_norm:
                    score += 4
            return score
        
        cursor.execute('''
            SELECT d.id, d.en_text, d.zh_text, s.name as scene_name, s.name_en as scene_name_en
            FROM dialogues d JOIN scenes s ON d.scene_id = s.id
        ''')
        all_dialogues = cursor.fetchall()
        
        for row in all_dialogues:
            score = calc_match(row, 'dialogue')
            if score > 0:
                results.append({
                    'type': 'dialogue',
                    'en_text': row['en_text'],
                    'zh_text': row['zh_text'],
                    'scene_name': row['scene_name'],
                    'scene_name_en': row['scene_name_en'],
                    'score': score
                })
        
        cursor.execute('''
            SELECT e.id, e.en_text, e.zh_text, s.name as scene_name, s.name_en as scene_name_en
            FROM expressions e JOIN scenes s ON e.scene_id = s.id
        ''')
        all_expressions = cursor.fetchall()
        
        for row in all_expressions:
            score = calc_match(row, 'expression')
            if score > 0:
                results.append({
                    'type': 'expression',
                    'en_text': row['en_text'],
                    'zh_text': row['zh_text'],
                    'scene_name': row['scene_name'],
                    'scene_name_en': row['scene_name_en'],
                    'score': score
                })
        
        results.sort(key=lambda x: x['score'], reverse=True)
        conn.close()
        
        self.send_json_response({'results': results[:30]})

    def handle_add_custom_scene(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        data = json.loads(body.decode('utf-8'))
        
        name = data.get('name', '')
        name_en = data.get('name_en', name)
        icon = data.get('icon', '📝')
        dialogues = data.get('dialogues', [])
        expressions = data.get('expressions', [])
        
        if not name:
            self.send_json_response({'error': 'name required'}, 400)
            return
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('INSERT INTO scenes (name, name_en, icon) VALUES (?, ?, ?)',
                       (name, name_en, icon))
        scene_id = cursor.lastrowid
        
        for d in dialogues:
            if d.get('en_text') and d.get('zh_text'):
                cursor.execute('INSERT INTO dialogues (scene_id, en_text, zh_text) VALUES (?, ?, ?)',
                             (scene_id, d['en_text'], d['zh_text']))
        
        for e in expressions:
            if e.get('en_text') and e.get('zh_text'):
                cursor.execute('INSERT INTO expressions (scene_id, en_text, zh_text) VALUES (?, ?, ?)',
                             (scene_id, e['en_text'], e['zh_text']))
        
        conn.commit()
        conn.close()
        
        self.send_json_response({'message': 'scene added', 'id': scene_id}, 201)

    def log_message(self, format, *args):
        pass


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True
    allow_reuse_port = True

def main():
    init_db()
    port = PORT
    while True:
        try:
            with ReusableTCPServer(("", port), RequestHandler) as httpd:
                print(f"英语口语练习工具已启动")
                print(f"请在浏览器打开: http://localhost:{port}")
                print(f"按 Ctrl+C 停止服务器")
                try:
                    httpd.serve_forever()
                except KeyboardInterrupt:
                    print("\n服务器已停止")
                    httpd.shutdown()
                break
        except OSError:
            print(f"端口 {port} 已被占用，尝试端口 {port + 1}...")
            port += 1


if __name__ == '__main__':
    main()
