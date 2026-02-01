import sys
import os

# 获取当前脚本的绝对路径
current_dir = os.path.dirname(os.path.abspath(__file__))

# 添加项目根目录到 sys.path
if current_dir not in sys.path:
    sys.path.append(current_dir)

# 添加 backend 所在目录到 sys.path
backend_path = os.path.join(current_dir, 'python_map', 'pythonApp')
if backend_path not in sys.path:
    sys.path.append(backend_path)

# 导入应用创建函数
from backend.app import create_app

# 创建应用实例 (Gunicorn 将使用这个 'app' 变量)
app = create_app()

if __name__ == "__main__":
    app.run()
