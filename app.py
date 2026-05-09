from flask import Flask, request, jsonify, send_from_directory
import sqlite3
import os
import json
import threading

app = Flask(__name__, static_folder='static', template_folder='templates')

DB_DIR = os.environ.get('PROMPT_DB_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data'))
DATABASE_PATH = os.path.join(DB_DIR, 'prompts.db')

db_lock = threading.Lock()

print(f"Using database path: {DATABASE_PATH}")

def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH, timeout=10.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    
    with db_lock:
        try:
            conn = sqlite3.connect(DATABASE_PATH, timeout=10.0)
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS prompts (
                    id TEXT PRIMARY KEY,
                    prompt TEXT NOT NULL,
                    difficulty TEXT,
                    category TEXT,
                    tech_stack TEXT,
                    module_tags TEXT
                )
            ''')
            conn.commit()
            conn.close()
            print("Database initialized successfully")
        except Exception as e:
            print(f"Database initialization error: {e}")
            raise

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/api/prompts', methods=['GET'])
def get_prompts():
    try:
        search_query = request.args.get('q', '').strip()
        
        with db_lock:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            if search_query:
                search_pattern = f'%{search_query}%'
                cursor.execute('''
                    SELECT id, prompt, difficulty, category, tech_stack, module_tags 
                    FROM prompts 
                    WHERE id LIKE ? 
                       OR prompt LIKE ? 
                       OR difficulty LIKE ? 
                       OR category LIKE ? 
                       OR tech_stack LIKE ? 
                       OR module_tags LIKE ?
                ''', (search_pattern, search_pattern, search_pattern, search_pattern, search_pattern, search_pattern))
            else:
                cursor.execute('SELECT id, prompt, difficulty, category, tech_stack, module_tags FROM prompts')
            
            rows = cursor.fetchall()
            conn.close()

            prompts = []
            for row in rows:
                prompts.append({
                    'id': row['id'],
                    'prompt': row['prompt'],
                    'difficulty': row['difficulty'],
                    'category': row['category'],
                    'tech_stack': row['tech_stack'],
                    'module_tags': row['module_tags']
                })
            
            return jsonify({'success': True, 'data': prompts, 'search_query': search_query})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/import', methods=['POST'])
def import_prompts():
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '未上传文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': '未选择文件'}), 400

    try:
        content = file.read().decode('utf-8')
        data = json.loads(content)

        if 'prompt' not in data:
            return jsonify({'success': False, 'message': 'JSON格式错误，缺少"prompt"字段'}), 400

        with db_lock:
            conn = get_db_connection()
            cursor = conn.cursor()

            inserted = 0
            updated = 0

            for item in data['prompt']:
                required_fields = ['id', 'prompt']
                for field in required_fields:
                    if field not in item:
                        conn.close()
                        return jsonify({'success': False, 'message': f'缺少必填字段: {field}'}), 400

                prompt_id = item['id']
                prompt_text = item['prompt']
                difficulty = item.get('diffculty', '')  # 注意拼写
                category = item.get('category', '')
                tech_stack = item.get('tech_stack', '')
                module_tags = item.get('module_tags', '')

                cursor.execute('SELECT id FROM prompts WHERE id = ?', (prompt_id,))
                existing = cursor.fetchone()

                if existing:
                    cursor.execute('''
                        UPDATE prompts 
                        SET prompt = ?, difficulty = ?, category = ?, tech_stack = ?, module_tags = ?
                        WHERE id = ?
                    ''', (prompt_text, difficulty, category, tech_stack, module_tags, prompt_id))
                    updated += 1
                else:
                    cursor.execute('''
                        INSERT INTO prompts (id, prompt, difficulty, category, tech_stack, module_tags)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (prompt_id, prompt_text, difficulty, category, tech_stack, module_tags))
                    inserted += 1

            conn.commit()
            conn.close()

        return jsonify({
            'success': True,
            'message': f'导入成功，新增 {inserted} 条，更新 {updated} 条'
        })

    except json.JSONDecodeError:
        return jsonify({'success': False, 'message': 'JSON文件格式错误'}), 400
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=False)
