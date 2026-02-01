#!/bin/bash

# 获取当前脚本所在目录
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "=================================================="
echo "      Starting Dam Monitoring System..."
echo "=================================================="

# 设置 PYTHONPATH
export PYTHONPATH="$DIR/python_map/pythonApp:$PYTHONPATH"

# 检查是否安装了依赖 (简化版，实际部署可能需要 venv)
if ! python3 -c "import flask" &> /dev/null; then
    echo "Installing dependencies..."
    pip3 install -r requirements.txt
fi

# 查找可用端口
PORT=5081
echo "Using Port: $PORT"

# 启动服务
echo "Starting backend server..."
echo "You can close this window to stop the server."
echo ""

# 使用 Python 启动应用
# 注意：这里假设 python3 是可用的
PORT=$PORT python3 -m backend.app

# 防止窗口立即关闭
read -p "Press [Enter] key to exit..."
