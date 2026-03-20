import sys
import asyncio
import threading
import json
import logging
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QComboBox, QGroupBox,
    QStatusBar, QSystemTrayIcon, QMenu, QMessageBox, QFileDialog,
    QSplitter, QFrame, QCheckBox
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSize, QSettings, QEvent
from PySide6.QtGui import QIcon, QImage, QPixmap, QAction, QFont, QPainter, QColor

import websockets

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class WebSocketServerThread(QThread):
    server_started = Signal(str, int)
    server_stopped = Signal()
    client_connected = Signal(str)
    client_disconnected = Signal(str)
    message_received = Signal(str, str)
    error_occurred = Signal(str)
    
    def __init__(self, host='localhost', port=8765):
        super().__init__()
        self.host = host
        self.port = port
        self.running = False
        self.server = None
        self.loop = None
        self.connected_clients = set()
    
    def run(self):
        self.running = True
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        try:
            self.loop.run_until_complete(self.start_server())
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            self.loop.close()
    
    async def start_server(self):
        try:
            self.server = await websockets.serve(
                self.handle_client, 
                self.host, 
                self.port
            )
            self.server_started.emit(self.host, self.port)
            
            while self.running:
                await asyncio.sleep(0.1)
                
        except Exception as e:
            self.error_occurred.emit(str(e))
    
    async def handle_client(self, websocket, path):
        client_id = id(websocket)
        self.connected_clients.add(websocket)
        client_addr = str(websocket.remote_address)
        self.client_connected.emit(client_addr)
        
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    command = data.get('command')
                    self.message_received.emit(client_addr, command)
                    
                    response = await self.process_command(command, data)
                    
                    if response:
                        await websocket.send(json.dumps(response, ensure_ascii=False))
                        
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({
                        'status': 'error',
                        'message': '无效的JSON格式'
                    }, ensure_ascii=False))
                    
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            self.connected_clients.discard(websocket)
            self.client_disconnected.emit(client_addr)
    
    async def process_command(self, command, data):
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
            return {
                'status': 'success',
                'command': 'camera_started',
                'camera_id': data.get('camera_id', 'default'),
                'message': f"摄像头已启动"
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
    
    def stop(self):
        self.running = False
        if self.server:
            self.server.close()
        self.server_stopped.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.server_thread = None
        self.server_running = False
        self.client_count = 0
        self.close_to_tray = True
        self.settings = QSettings('CameraWebSocket', 'Server')
        
        self.init_ui()
        self.create_tray_icon()
        self.load_settings()
        self.create_app_icon()
    
    def init_ui(self):
        self.setWindowTitle('摄像头 WebSocket 服务器')
        self.setMinimumSize(800, 600)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        
        left_panel = self.create_left_panel()
        right_panel = self.create_right_panel()
        
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([400, 400])
        
        main_layout.addWidget(splitter)
        
        self.create_status_bar()
        self.create_menu_bar()
    
    def create_left_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        server_group = QGroupBox('服务器控制')
        server_layout = QVBoxLayout(server_group)
        
        host_layout = QHBoxLayout()
        host_layout.addWidget(QLabel('主机:'))
        self.host_combo = QComboBox()
        self.host_combo.addItems(['localhost', '0.0.0.0', '127.0.0.1'])
        self.host_combo.setEditable(True)
        host_layout.addWidget(self.host_combo)
        server_layout.addLayout(host_layout)
        
        port_layout = QHBoxLayout()
        port_layout.addWidget(QLabel('端口:'))
        self.port_combo = QComboBox()
        self.port_combo.addItems(['8765', '8080', '9000'])
        self.port_combo.setEditable(True)
        port_layout.addWidget(self.port_combo)
        server_layout.addLayout(port_layout)
        
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton('启动服务器')
        self.start_btn.clicked.connect(self.toggle_server)
        self.start_btn.setStyleSheet('''
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        ''')
        btn_layout.addWidget(self.start_btn)
        server_layout.addLayout(btn_layout)
        
        layout.addWidget(server_group)
        
        status_group = QGroupBox('服务器状态')
        status_layout = QVBoxLayout(status_group)
        
        self.status_label = QLabel('状态: 未启动')
        self.status_label.setStyleSheet('font-size: 14px; padding: 5px;')
        status_layout.addWidget(self.status_label)
        
        self.url_label = QLabel('地址: -')
        self.url_label.setStyleSheet('font-size: 14px; padding: 5px;')
        self.url_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        status_layout.addWidget(self.url_label)
        
        self.client_label = QLabel('连接数: 0')
        self.client_label.setStyleSheet('font-size: 14px; padding: 5px;')
        status_layout.addWidget(self.client_label)
        
        layout.addWidget(status_group)
        
        settings_group = QGroupBox('设置')
        settings_layout = QVBoxLayout(settings_group)
        
        self.minimize_to_tray_checkbox = QCheckBox('最小化到系统托盘')
        self.minimize_to_tray_checkbox.setChecked(self.close_to_tray)
        self.minimize_to_tray_checkbox.stateChanged.connect(self.on_minimize_to_tray_changed)
        settings_layout.addWidget(self.minimize_to_tray_checkbox)
        
        self.start_minimized_checkbox = QCheckBox('启动时最小化')
        self.start_minimized_checkbox.setChecked(self.settings.value('start_minimized', False, type=bool))
        self.start_minimized_checkbox.stateChanged.connect(self.on_start_minimized_changed)
        settings_layout.addWidget(self.start_minimized_checkbox)
        
        layout.addWidget(settings_group)
        
        info_group = QGroupBox('使用说明')
        info_layout = QVBoxLayout(info_group)
        
        info_text = QLabel('''
1. 点击"启动服务器"启动WebSocket服务
2. 在浏览器中打开 index.html 文件
3. 网页会自动连接到服务器
4. 使用网页控制摄像头进行拍照/录像

注意:
- 浏览器需要允许摄像头权限
- 建议使用Chrome或Edge浏览器
        ''')
        info_text.setWordWrap(True)
        info_text.setStyleSheet('color: #666; font-size: 12px;')
        info_layout.addWidget(info_text)
        
        layout.addWidget(info_group)
        layout.addStretch()
        
        return panel
    
    def create_right_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        log_group = QGroupBox('服务器日志')
        log_layout = QVBoxLayout(log_group)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet('''
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: Consolas, Monaco, monospace;
                font-size: 12px;
                border: 1px solid #3c3c3c;
                border-radius: 5px;
            }
        ''')
        log_layout.addWidget(self.log_text)
        
        clear_btn = QPushButton('清空日志')
        clear_btn.clicked.connect(self.log_text.clear)
        log_layout.addWidget(clear_btn)
        
        layout.addWidget(log_group)
        
        return panel
    
    def create_status_bar(self):
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage('就绪')
    
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu('文件')
        
        open_browser_action = QAction('打开网页客户端', self)
        open_browser_action.triggered.connect(self.open_browser)
        file_menu.addAction(open_browser_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction('退出', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        help_menu = menubar.addMenu('帮助')
        
        about_action = QAction('关于', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_tray_icon(self):
        self.tray_icon = QSystemTrayIcon(self)
        
        tray_menu = QMenu()
        
        self.tray_start_action = QAction('启动服务器', self)
        self.tray_start_action.triggered.connect(self.toggle_server)
        tray_menu.addAction(self.tray_start_action)
        
        tray_menu.addSeparator()
        
        show_action = QAction('显示主窗口', self)
        show_action.triggered.connect(self.show_and_activate)
        tray_menu.addAction(show_action)
        
        open_browser_action = QAction('打开网页客户端', self)
        open_browser_action.triggered.connect(self.open_browser)
        tray_menu.addAction(open_browser_action)
        
        tray_menu.addSeparator()
        
        quit_action = QAction('退出', self)
        quit_action.triggered.connect(self.quit_app)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.tray_icon_activated)
    
    def create_app_icon(self):
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        painter.setBrush(QColor('#4CAF50'))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(4, 4, 56, 56)
        
        painter.setBrush(QColor('#2E7D32'))
        painter.drawEllipse(16, 16, 32, 32)
        
        painter.setBrush(QColor('#1B5E20'))
        painter.drawEllipse(24, 24, 16, 16)
        
        painter.setBrush(QColor('#81C784'))
        painter.drawEllipse(28, 28, 8, 8)
        
        painter.end()
        
        self.app_icon = QIcon(pixmap)
        self.setWindowIcon(self.app_icon)
        self.tray_icon.setIcon(self.app_icon)
        self.tray_icon.show()
    
    def load_settings(self):
        self.close_to_tray = self.settings.value('close_to_tray', True, type=bool)
        geometry = self.settings.value('geometry')
        if geometry:
            self.restoreGeometry(geometry)
    
    def save_settings(self):
        self.settings.setValue('close_to_tray', self.close_to_tray)
        self.settings.setValue('geometry', self.saveGeometry())
    
    def on_minimize_to_tray_changed(self, state):
        self.close_to_tray = state == Qt.Checked
        self.save_settings()
    
    def on_start_minimized_changed(self, state):
        self.settings.setValue('start_minimized', state == Qt.Checked)
    
    def tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_and_activate()
    
    def show_and_activate(self):
        self.show()
        self.activateWindow()
        self.raise_()
    
    def toggle_server(self):
        if self.server_running:
            self.stop_server()
        else:
            self.start_server()
    
    def start_server(self):
        host = self.host_combo.currentText()
        try:
            port = int(self.port_combo.currentText())
        except ValueError:
            self.log_message('错误: 端口必须是数字', 'error')
            return
        
        self.server_thread = WebSocketServerThread(host, port)
        self.server_thread.server_started.connect(self.on_server_started)
        self.server_thread.server_stopped.connect(self.on_server_stopped)
        self.server_thread.client_connected.connect(self.on_client_connected)
        self.server_thread.client_disconnected.connect(self.on_client_disconnected)
        self.server_thread.message_received.connect(self.on_message_received)
        self.server_thread.error_occurred.connect(self.on_error)
        
        self.server_thread.start()
        
        self.start_btn.setText('启动中...')
        self.start_btn.setEnabled(False)
    
    def stop_server(self):
        if self.server_thread:
            self.server_thread.stop()
            self.server_thread.wait()
            self.server_thread = None
    
    def on_server_started(self, host, port):
        self.server_running = True
        self.start_btn.setText('停止服务器')
        self.start_btn.setStyleSheet('''
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        ''')
        self.start_btn.setEnabled(True)
        
        self.status_label.setText('状态: 运行中')
        self.status_label.setStyleSheet('font-size: 14px; padding: 5px; color: #4CAF50;')
        self.url_label.setText(f'地址: ws://{host}:{port}')
        
        self.log_message(f'服务器已启动: ws://{host}:{port}', 'success')
        self.statusBar.showMessage(f'服务器运行中 - ws://{host}:{port}')
        
        self.tray_start_action.setText('停止服务器')
        self.tray_icon.setToolTip(f'摄像头服务器 - 运行中\nws://{host}:{port}')
        
        self.tray_icon.showMessage(
            '服务器已启动',
            f'WebSocket服务器运行在 ws://{host}:{port}',
            QSystemTrayIcon.Information,
            2000
        )
    
    def on_server_stopped(self):
        self.server_running = False
        self.client_count = 0
        
        self.start_btn.setText('启动服务器')
        self.start_btn.setStyleSheet('''
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        ''')
        
        self.status_label.setText('状态: 已停止')
        self.status_label.setStyleSheet('font-size: 14px; padding: 5px; color: #f44336;')
        self.url_label.setText('地址: -')
        self.client_label.setText('连接数: 0')
        
        self.log_message('服务器已停止', 'info')
        self.statusBar.showMessage('服务器已停止')
        
        self.tray_start_action.setText('启动服务器')
        self.tray_icon.setToolTip('摄像头服务器 - 已停止')
    
    def on_client_connected(self, addr):
        self.client_count += 1
        self.client_label.setText(f'连接数: {self.client_count}')
        self.log_message(f'客户端连接: {addr}', 'info')
    
    def on_client_disconnected(self, addr):
        self.client_count = max(0, self.client_count - 1)
        self.client_label.setText(f'连接数: {self.client_count}')
        self.log_message(f'客户端断开: {addr}', 'info')
    
    def on_message_received(self, addr, command):
        self.log_message(f'收到命令 [{addr}]: {command}', 'info')
    
    def on_error(self, error):
        self.log_message(f'错误: {error}', 'error')
        self.start_btn.setText('启动服务器')
        self.start_btn.setEnabled(True)
    
    def log_message(self, message, level='info'):
        timestamp = datetime.now().strftime('%H:%M:%S')
        
        colors = {
            'info': '#4488ff',
            'success': '#4CAF50',
            'error': '#f44336',
            'warning': '#ff9800'
        }
        color = colors.get(level, '#d4d4d4')
        
        html = f'<span style="color: #888;">[{timestamp}]</span> <span style="color: {color};">{message}</span>'
        self.log_text.append(html)
    
    def open_browser(self):
        import webbrowser
        html_path = Path(__file__).parent / 'index.html'
        if html_path.exists():
            webbrowser.open(f'file://{html_path.absolute()}')
        else:
            QMessageBox.warning(self, '警告', '找不到 index.html 文件')
    
    def show_about(self):
        QMessageBox.about(
            self,
            '关于',
            '''<h3>摄像头 WebSocket 服务器</h3>
            <p>版本: 1.0.0</p>
            <p>一个简单的WebSocket服务器，用于网页调用本地摄像头。</p>
            <p>功能:</p>
            <ul>
                <li>WebSocket服务器管理</li>
                <li>摄像头实时预览</li>
                <li>拍照和录像功能</li>
                <li>图片缓存管理</li>
            </ul>
            '''
        )
    
    def closeEvent(self, event):
        if self.close_to_tray:
            event.ignore()
            self.hide()
            self.tray_icon.showMessage(
                '程序已最小化',
                '程序仍在后台运行，双击托盘图标恢复窗口',
                QSystemTrayIcon.Information,
                2000
            )
        else:
            if self.server_running:
                reply = QMessageBox.question(
                    self,
                    '确认退出',
                    '服务器正在运行，确定要退出吗？',
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                
                if reply == QMessageBox.Yes:
                    self.save_settings()
                    self.stop_server()
                    event.accept()
                else:
                    event.ignore()
            else:
                self.save_settings()
                event.accept()
    
    def changeEvent(self, event):
        if event.type() == QEvent.WindowStateChange:
            if self.isMinimized() and self.close_to_tray:
                event.ignore()
                self.hide()
                self.tray_icon.showMessage(
                    '程序已最小化',
                    '程序仍在后台运行，双击托盘图标恢复窗口',
                    QSystemTrayIcon.Information,
                    2000
                )
        super().changeEvent(event)
    
    def quit_app(self):
        self.save_settings()
        if self.server_running:
            self.stop_server()
        self.tray_icon.hide()
        QApplication.quit()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('摄像头 WebSocket 服务器')
    app.setQuitOnLastWindowClosed(False)
    
    app.setStyle('Fusion')
    
    settings = QSettings('CameraWebSocket', 'Server')
    start_minimized = settings.value('start_minimized', False, type=bool)
    
    window = MainWindow()
    
    if start_minimized:
        window.hide()
        window.tray_icon.showMessage(
            '摄像头服务器已启动',
            '程序正在后台运行，双击托盘图标显示窗口',
            QSystemTrayIcon.Information,
            2000
        )
    else:
        window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
