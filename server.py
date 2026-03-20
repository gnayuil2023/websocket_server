import asyncio
import websockets
import json
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

connected_clients = set()

async def handle_client(websocket, path):
    client_id = id(websocket)
    connected_clients.add(websocket)
    client_addr = websocket.remote_address
    logger.info(f"客户端连接: {client_addr}, 当前连接数: {len(connected_clients)}")
    
    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                command = data.get('command')
                logger.info(f"收到命令: {command} 来自 {client_addr}")
                
                response = await process_command(command, data)
                
                if response:
                    await websocket.send(json.dumps(response, ensure_ascii=False))
                    
            except json.JSONDecodeError:
                logger.error(f"无效的JSON数据: {message}")
                await websocket.send(json.dumps({
                    'status': 'error',
                    'message': '无效的JSON格式'
                }, ensure_ascii=False))
                
    except websockets.exceptions.ConnectionClosed:
        logger.info(f"客户端断开连接: {client_addr}")
    finally:
        connected_clients.discard(websocket)
        logger.info(f"客户端移除: {client_addr}, 当前连接数: {len(connected_clients)}")

async def process_command(command, data):
    if command == 'ping':
        return {
            'status': 'success',
            'command': 'pong',
            'timestamp': datetime.now().isoformat()
        }
    
    elif command == 'get_camera_list':
        return {
            'status': 'success',
            'command': 'camera_list',
            'cameras': [
                {'id': 'default', 'name': '默认摄像头'},
                {'id': 'front', 'name': '前置摄像头'},
                {'id': 'back', 'name': '后置摄像头'}
            ]
        }
    
    elif command == 'start_camera':
        camera_id = data.get('camera_id', 'default')
        return {
            'status': 'success',
            'command': 'camera_started',
            'camera_id': camera_id,
            'message': f'摄像头 {camera_id} 已启动'
        }
    
    elif command == 'stop_camera':
        return {
            'status': 'success',
            'command': 'camera_stopped',
            'message': '摄像头已停止'
        }
    
    elif command == 'capture_photo':
        return {
            'status': 'success',
            'command': 'photo_captured',
            'message': '照片已捕获',
            'timestamp': datetime.now().isoformat()
        }
    
    elif command == 'start_recording':
        return {
            'status': 'success',
            'command': 'recording_started',
            'message': '录像已开始'
        }
    
    elif command == 'stop_recording':
        return {
            'status': 'success',
            'command': 'recording_stopped',
            'message': '录像已停止'
        }
    
    else:
        return {
            'status': 'error',
            'message': f'未知命令: {command}'
        }

async def broadcast_to_all(message):
    if connected_clients:
        await asyncio.gather(
            *[client.send(json.dumps(message, ensure_ascii=False)) 
              for client in connected_clients],
            return_exceptions=True
        )

async def main():
    host = 'localhost'
    port = 8765
    
    logger.info(f"WebSocket服务器启动中...")
    logger.info(f"监听地址: ws://{host}:{port}")
    logger.info("按 Ctrl+C 停止服务器")
    
    async with websockets.serve(handle_client, host, port):
        await asyncio.Future()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("服务器已停止")
