# WebSocket API 接口文档

本文档描述网页客户端与 WebSocket 服务器之间的通信协议。

## 连接信息

| 项目 | 值 |
|------|-----|
| 协议 | WebSocket |
| 地址 | `ws://localhost:8765` |
| 数据格式 | JSON |

## 连接示例

### JavaScript

```javascript
// 创建 WebSocket 连接
const ws = new WebSocket('ws://localhost:8765');

// 连接成功
ws.onopen = () => {
    console.log('已连接到服务器');
};

// 接收消息
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('收到消息:', data);
};

// 连接关闭
ws.onclose = () => {
    console.log('连接已关闭');
};

// 连接错误
ws.onerror = (error) => {
    console.error('连接错误:', error);
};
```

## 请求格式

所有请求均为 JSON 格式：

```json
{
    "command": "命令名称",
    ...其他参数
}
```

### 发送请求示例

```javascript
// 发送命令
function sendCommand(command, params = {}) {
    if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ command, ...params }));
    }
}

// 调用示例
sendCommand('ping');
sendCommand('start_camera', { camera_id: 'default' });
```

## 响应格式

所有响应均为 JSON 格式：

```json
{
    "status": "success|error",
    "command": "响应命令",
    "message": "消息内容",
    ...其他数据
}
```

---

## API 命令列表

### 1. ping - 心跳检测

测试与服务器的连接状态。

**请求**
```json
{
    "command": "ping"
}
```

**响应**
```json
{
    "status": "success",
    "command": "pong",
    "timestamp": "2026-03-20T10:30:00.000000"
}
```

---

### 2. get_camera_list - 获取摄像头列表

获取可用的摄像头设备列表。

**请求**
```json
{
    "command": "get_camera_list"
}
```

**响应**
```json
{
    "status": "success",
    "command": "camera_list",
    "cameras": [
        { "id": "default", "name": "默认摄像头" },
        { "id": "front", "name": "前置摄像头" },
        { "id": "back", "name": "后置摄像头" }
    ]
}
```

**注意**：实际的摄像头枚举由浏览器端 `navigator.mediaDevices.enumerateDevices()` 完成，此命令仅返回预设列表。

---

### 3. start_camera - 启动摄像头

通知服务器摄像头已启动。

**请求**
```json
{
    "command": "start_camera",
    "camera_id": "default"
}
```

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| camera_id | string | 否 | 摄像头ID，默认为 "default" |

**响应**
```json
{
    "status": "success",
    "command": "camera_started",
    "camera_id": "default",
    "message": "摄像头已启动"
}
```

---

### 4. stop_camera - 停止摄像头

通知服务器摄像头已停止。

**请求**
```json
{
    "command": "stop_camera"
}
```

**响应**
```json
{
    "status": "success",
    "command": "camera_stopped",
    "message": "摄像头已停止"
}
```

---

### 5. capture_photo - 拍照

通知服务器已捕获照片。

**请求**
```json
{
    "command": "capture_photo"
}
```

**响应**
```json
{
    "status": "success",
    "command": "photo_captured",
    "message": "照片已捕获",
    "timestamp": "2026-03-20T10:30:00.000000"
}
```

---

### 6. start_recording - 开始录像

通知服务器录像已开始。

**请求**
```json
{
    "command": "start_recording"
}
```

**响应**
```json
{
    "status": "success",
    "command": "recording_started",
    "message": "录像已开始"
}
```

---

### 7. stop_recording - 停止录像

通知服务器录像已停止。

**请求**
```json
{
    "command": "stop_recording"
}
```

**响应**
```json
{
    "status": "success",
    "command": "recording_stopped",
    "message": "录像已停止"
}
```

---

## 错误响应

当命令无法识别或发生错误时：

```json
{
    "status": "error",
    "message": "未知命令: xxx"
}
```

---

## 完整调用示例

### 网页端完整实现

```html
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>摄像头控制示例</title>
</head>
<body>
    <video id="video" autoplay></video>
    <button onclick="startCamera()">启动摄像头</button>
    <button onclick="capturePhoto()">拍照</button>
    <button onclick="stopCamera()">停止摄像头</button>

    <script>
        let ws;
        let stream;

        // 连接 WebSocket
        function connect() {
            ws = new WebSocket('ws://localhost:8765');
            
            ws.onopen = () => {
                console.log('已连接');
                // 获取摄像头列表
                sendCommand('get_camera_list');
            };
            
            ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                handleResponse(data);
            };
        }

        // 发送命令
        function sendCommand(command, params = {}) {
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({ command, ...params }));
            }
        }

        // 处理响应
        function handleResponse(data) {
            console.log('收到响应:', data);
            
            switch (data.command) {
                case 'camera_list':
                    console.log('摄像头列表:', data.cameras);
                    break;
                case 'camera_started':
                    console.log('摄像头已启动');
                    break;
                case 'photo_captured':
                    console.log('照片已捕获:', data.timestamp);
                    break;
            }
        }

        // 启动摄像头
        async function startCamera() {
            try {
                stream = await navigator.mediaDevices.getUserMedia({
                    video: { width: 1280, height: 720 }
                });
                document.getElementById('video').srcObject = stream;
                sendCommand('start_camera', { camera_id: 'default' });
            } catch (error) {
                console.error('摄像头启动失败:', error);
            }
        }

        // 停止摄像头
        function stopCamera() {
            if (stream) {
                stream.getTracks().forEach(track => track.stop());
                sendCommand('stop_camera');
            }
        }

        // 拍照
        function capturePhoto() {
            const video = document.getElementById('video');
            const canvas = document.createElement('canvas');
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            
            const ctx = canvas.getContext('2d');
            ctx.drawImage(video, 0, 0);
            
            // 下载图片
            const link = document.createElement('a');
            link.download = 'photo.png';
            link.href = canvas.toDataURL('image/png');
            link.click();
            
            sendCommand('capture_photo');
        }

        // 初始化连接
        connect();
    </script>
</body>
</html>
```

---

## 浏览器 API 说明

### 摄像头访问

```javascript
// 请求摄像头权限并获取流
const stream = await navigator.mediaDevices.getUserMedia({
    video: {
        width: { ideal: 1280 },
        height: { ideal: 720 },
        facingMode: 'user'  // 'user' 前置 | 'environment' 后置
    },
    audio: false
});

// 将流绑定到 video 元素
videoElement.srcObject = stream;
```

### 枚举设备

```javascript
// 获取所有媒体设备
const devices = await navigator.mediaDevices.enumerateDevices();

// 筛选摄像头
const cameras = devices.filter(device => device.kind === 'videoinput');

// 设备信息
cameras.forEach(camera => {
    console.log('ID:', camera.deviceId);
    console.log('名称:', camera.label);
});
```

### 拍照

```javascript
// 使用 Canvas 捕获视频帧
const canvas = document.createElement('canvas');
canvas.width = video.videoWidth;
canvas.height = video.videoHeight;

const ctx = canvas.getContext('2d');
ctx.drawImage(video, 0, 0);

// 转换为图片
const dataUrl = canvas.toDataURL('image/png');
const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
```

### 录像

```javascript
// 创建录制器
const mediaRecorder = new MediaRecorder(stream, {
    mimeType: 'video/webm;codecs=vp9'
});

const chunks = [];

mediaRecorder.ondataavailable = (event) => {
    if (event.data.size > 0) {
        chunks.push(event.data);
    }
};

mediaRecorder.onstop = () => {
    const blob = new Blob(chunks, { type: 'video/webm' });
    const url = URL.createObjectURL(blob);
    // 下载或播放
};

// 开始录制
mediaRecorder.start();

// 停止录制
mediaRecorder.stop();
```

### 图片缓存 (Cache API)

```javascript
// 保存图片到缓存
async function saveToCache(blob, filename) {
    const cache = await caches.open('camera-screenshots-v1');
    const request = new Request(`cached-image://${filename}`);
    const response = new Response(blob, {
        headers: { 'Content-Type': 'image/png' }
    });
    await cache.put(request, response);
}

// 从缓存读取
async function loadFromCache(filename) {
    const cache = await caches.open('camera-screenshots-v1');
    const request = new Request(`cached-image://${filename}`);
    const response = await cache.match(request);
    if (response) {
        return await response.blob();
    }
    return null;
}

// 列出所有缓存
async function listCache() {
    const cache = await caches.open('camera-screenshots-v1');
    const requests = await cache.keys();
    return requests.map(r => r.url);
}

// 删除缓存
async function deleteFromCache(filename) {
    const cache = await caches.open('camera-screenshots-v1');
    const request = new Request(`cached-image://${filename}`);
    await cache.delete(request);
}

// 清空缓存
async function clearCache() {
    await caches.delete('camera-screenshots-v1');
}
```

---

## 扩展服务器命令

在 `server.py` 中添加自定义命令：

```python
async def process_command(command, data):
    # ... 现有命令 ...
    
    # 添加新命令
    elif command == 'custom_command':
        param = data.get('param', 'default')
        return {
            'status': 'success',
            'command': 'custom_response',
            'message': '自定义命令执行成功',
            'data': { 'param': param }
        }
    
    else:
        return {
            'status': 'error',
            'message': f'未知命令: {command}'
        }
```

---

## 安全注意事项

1. **HTTPS 要求**：非 localhost 访问需要 HTTPS
2. **权限控制**：浏览器会请求摄像头授权
3. **跨域限制**：WebSocket 默认允许跨域
4. **数据安全**：图片和视频仅在本地处理，不上传服务器
