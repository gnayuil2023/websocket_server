# 摄像头 WebSocket 服务器

一个基于 WebSocket 的摄像头控制系统，支持网页调用本地摄像头进行拍照、录像和图片缓存管理。

## 功能特性

- **实时视频预览** - 网页实时显示摄像头画面
- **拍照功能** - 捕获当前画面并下载
- **录像功能** - 录制视频并下载为 WebM 格式
- **图片缓存** - 使用浏览器 Cache API 保存截图
- **多摄像头支持** - 支持切换不同摄像头设备
- **GUI 控制面板** - PySide6 图形界面管理服务器
- **系统托盘** - 支持最小化到托盘，后台运行
- **开机自启** - 支持启动时最小化

## 项目结构

```
websocket_server/
├── gui.py              # PySide6 GUI 主程序
├── server.py           # WebSocket 服务器（命令行版）
├── index.html          # 网页客户端
├── requirements.txt    # Python 依赖
├── docs/
│   └── API.md          # WebSocket 接口文档
└── README.md           # 项目说明
```

## 快速开始

### 方式一：直接运行 EXE（推荐）

下载发布版本，双击 `摄像头服务器.exe` 即可运行，无需安装 Python。

### 方式二：从源码运行

```bash
# 克隆仓库
git clone https://github.com/your-username/websocket-camera-server.git
cd websocket-camera-server

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动 GUI
python gui.py

# 或启动命令行服务器
python server.py
```

## 使用说明

### 1. 启动服务器

- **GUI 模式**：运行程序后点击"启动服务器"按钮
- **命令行模式**：直接运行 `server.py`

### 2. 打开网页客户端

- GUI 模式：菜单 → 文件 → 打开网页客户端
- 或直接在浏览器打开 `index.html`

### 3. 授权摄像头

浏览器会请求摄像头权限，点击"允许"

### 4. 开始使用

- 点击"启动摄像头"开始预览
- 使用拍照、录像、截屏缓存等功能

## GUI 功能

### 服务器控制
- 自定义主机和端口
- 一键启动/停止服务器
- 实时显示连接状态

### 系统托盘
- 最小化到托盘运行
- 双击托盘图标恢复窗口
- 托盘菜单快速操作

### 设置选项
| 选项 | 说明 |
|------|------|
| 最小化到系统托盘 | 关闭窗口时隐藏到托盘继续运行 |
| 启动时最小化 | 程序启动时直接最小化到托盘 |

## WebSocket API

详细接口文档请查看 [docs/API.md](docs/API.md)

### 命令列表

| 命令 | 说明 |
|------|------|
| `ping` | 心跳检测 |
| `get_camera_list` | 获取摄像头列表 |
| `start_camera` | 启动摄像头 |
| `stop_camera` | 停止摄像头 |
| `capture_photo` | 拍照通知 |
| `start_recording` | 开始录像 |
| `stop_recording` | 停止录像 |

### 连接示例

```javascript
const ws = new WebSocket('ws://localhost:8765');

ws.onopen = () => {
    ws.send(JSON.stringify({ command: 'get_camera_list' }));
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('收到响应:', data);
};
```

## 打包 EXE

```bash
# 安装 PyInstaller
pip install pyinstaller

# 打包
pyinstaller --onefile --windowed --name "摄像头服务器" gui.py
```

生成的 EXE 文件位于 `dist/` 目录。

## 环境要求

- Python 3.8+
- 现代浏览器（Chrome 60+、Edge 79+、Firefox 55+、Safari 11+）
- 摄像头设备

## 依赖

| 包名 | 版本 | 用途 |
|------|------|------|
| websockets | >=12.0 | WebSocket 服务器 |
| PySide6 | >=6.5.0 | GUI 界面 |

## 常见问题

### 摄像头无法启动
- 检查设备管理器是否有摄像头
- 关闭其他使用摄像头的程序
- 检查浏览器权限设置

### WebSocket 连接失败
- 确认服务器已启动
- 检查端口是否被占用
- 允许程序通过防火墙

### 浏览器不支持
确保使用 Chrome 60+、Edge 79+、Firefox 55+ 或 Safari 11+

## 许可证

MIT License

## 更新日志

### v1.0.0 (2026-03-20)
- 初始版本发布
- WebSocket 服务器
- 网页摄像头控制
- PySide6 GUI 界面
- 图片缓存功能
- 系统托盘支持
- 打包为 EXE 文件
