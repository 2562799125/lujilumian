# 宝塔面板 Python 项目部署指南

本指南将帮助你在安装了宝塔面板（Bt-Panel）的服务器上部署“溃坝模拟系统”。

## 1. 准备工作

在本地电脑上，确认以下文件已准备就绪（我已经帮你处理好了）：
*   `wsgi.py`: 项目启动入口文件。
*   `requirements.txt`: 依赖包列表（已添加 gunicorn 和 gevent）。
*   `python_map/`: 项目核心代码目录。

## 2. 上传文件

1.  登录宝塔面板。
2.  进入 **文件 (Files)** 菜单。
3.  选择一个目录用于存放项目，建议 `/www/wwwroot/dam_system`。
4.  将本地的项目文件夹（包含 `wsgi.py`, `requirements.txt`, `python_map` 等）打包成 ZIP 压缩包。
5.  上传 ZIP 包到服务器目录并解压。

## 3. 安装 Python 项目管理器

1.  进入 **软件商店 (App Store)**。
2.  搜索 "Python"。
3.  安装 **Python项目管理器** (Python Manager)。建议使用 2.0 或更新版本。

## 4. 创建 Python 项目

1.  打开 **Python项目管理器**。
2.  点击 **添加项目 (Add Project)**。
3.  填写配置信息：
    *   **项目名称**: 随意填写，例如 `dam_system`。
    *   **路径**: 选择你解压后的项目根目录（包含 `wsgi.py` 的那个目录）。
    *   **Python版本**: 选择 `Python 3.x`（建议 3.8 或以上）。如果没有安装，可以在“版本管理”中先安装。
    *   **框架**: 选择 `Flask`。
    *   **启动方式**: 选择 `Gunicorn`。
    *   **启动文件**: 选择 `wsgi.py`。
    *   **应用变量**: 填写 `app`。
    *   **端口**: 填写你想要的端口，例如 `5081`（记得在宝塔“安全”菜单和云服务器防火墙放行该端口）。
    *   **勾选 "安装模块依赖"**: 确保勾选，它会自动读取 `requirements.txt` 安装依赖。

4.  点击 **确定**。等待依赖安装完成。

## 5. 常见问题处理

### 5.1 依赖安装慢或失败
如果依赖安装很慢，可以在项目管理器的“模块”选项卡中，手动添加国内源进行安装，或者在终端中进入虚拟环境手动安装：
```bash
# 进入虚拟环境 (假设项目名为 dam_system)
source /www/wwwroot/dam_system/dam_system_venv/bin/activate

# 使用清华源安装
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 5.2 MATLAB 缺失问题
服务器通常是 Linux 系统且没有安装 MATLAB。
*   系统会自动检测环境，如果找不到 MATLAB，会自动切换到 **“模拟模式” (Simulation Mode)**。
*   这意味着系统可以正常运行，但部分依赖 MATLAB 的复杂计算将使用 Python 的近似算法或预设逻辑代替。无需额外操作。

### 5.3 静态文件访问
Flask 自带的服务器已经配置了静态文件服务。在宝塔中部署后，Nginx 会反向代理到 Flask。
*   **确保**你在项目配置中正确映射了端口。
*   如果发现样式丢失或 JS 报错，检查浏览器控制台的网络请求路径。
*   我已经修改了前端代码 (`index.js`)，使其能够适应服务器部署，API 请求路径已改为相对路径 `/api`。

## 6. 访问项目

在浏览器输入 `http://你的服务器IP:5081` 即可访问。

---
**祝部署顺利！**
