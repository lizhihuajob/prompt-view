import sqlite3
import os
import tempfile

# 测试在项目根目录创建
db_path1 = '/root/codeLabel/ZHSLCode/sl-1002/002/prompt-view/test1.db'
# 测试在 data 目录创建
db_path2 = '/root/codeLabel/ZHSLCode/sl-1002/002/prompt-view/data/test2.db'
# 测试在 /tmp 目录创建
db_path3 = os.path.join(tempfile.gettempdir(), 'test3.db')

def test_db(db_path, name):
    print(f"\n--- Testing {name}: {db_path} ---")
    
    # 确保目录存在
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    # 删除已存在的测试文件
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
            print(f"Removed existing file")
        except Exception as e:
            print(f"Error removing file: {e}")
            return False

    print(f"Directory exists: {os.path.exists(os.path.dirname(db_path))}")
    print(f"Directory is writable: {os.access(os.path.dirname(db_path), os.W_OK)}")

    try:
        print("Attempting to create database...")
        conn = sqlite3.connect(db_path)
        print("Connected to database")
        
        cursor = conn.cursor()
        print("Got cursor")
        
        cursor.execute('CREATE TABLE IF NOT EXISTS test (id TEXT PRIMARY KEY)')
        print("Created table")
        
        conn.commit()
        print("Committed")
        
        conn.close()
        print("Closed connection")
        
        print(f"SUCCESS: Database created successfully!")
        
        # 清理
        if os.path.exists(db_path):
            try:
                os.remove(db_path)
            except Exception:
                pass
        
        return True
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

# 测试三个位置
test1 = test_db(db_path1, "Project root directory")
test2 = test_db(db_path2, "Data directory")
test3 = test_db(db_path3, "Temp directory")

print(f"\n=== Summary ===")
print(f"Project root directory test: {'PASSED' if test1 else 'FAILED'}")
print(f"Data directory test: {'PASSED' if test2 else 'FAILED'}")
print(f"Temp directory test: {'PASSED' if test3 else 'FAILED'}")
