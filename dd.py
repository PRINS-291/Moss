import socket
import threading
import time
import sys
from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel
)
from PySide6.QtCore import QTimer

BROADCAST_IP = '255.255.255.255'
PORT = 9999
MSG_PORT = 9998
BROADCAST_INTERVAL = 2
TIMEOUT_SECONDS = 5
DEVICE_NAME = socket.gethostname()

LOCAL_IP = None


def get_local_ip():
    global LOCAL_IP
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('8.8.8.8', 80))
            LOCAL_IP = s.getsockname()[0]
        except:
            LOCAL_IP = '127.0.0.1'
    return LOCAL_IP


get_local_ip()


def broadcast():
    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    while True:
        message = f"{LOCAL_IP}|{DEVICE_NAME}"
        sender.sendto(message.encode(), (BROADCAST_IP, PORT))
        time.sleep(BROADCAST_INTERVAL)


def receive(broadcast_callback):
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    receiver.bind(('', PORT))
    while True:
        data, addr = receiver.recvfrom(1024)
        ip, name = data.decode().split('|')
        if ip != LOCAL_IP:
            broadcast_callback(ip, name)


def receive_msg(callback):
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    receiver.bind(('', MSG_PORT))
    while True:
        data, addr = receiver.recvfrom(4096)
        msg = data.decode()
        callback(addr[0], msg)


class ChatWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("局域网聊天工具")
        self.resize(700, 400)

        # 数据结构
        self.all_users = {}  # ip -> {name, last_seen, online}
        self.chat_history = {}  # ip -> chat text
        self.current_chat_ip = None

        self.init_ui()

        threading.Thread(target=broadcast, daemon=True).start()
        threading.Thread(target=receive, args=(self.on_user_heartbeat,), daemon=True).start()
        threading.Thread(target=receive_msg, args=(self.on_message_received,), daemon=True).start()

        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_users)
        self.timer.start(2000)

    def init_ui(self):
        layout = QHBoxLayout()

        # 聊天面板
        left_layout = QVBoxLayout()
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.input_line = QLineEdit()
        self.send_btn = QPushButton("发送")
        self.send_btn.clicked.connect(self.send_message)
        bottom_layout = QHBoxLayout()
        bottom_layout.addWidget(self.input_line)
        bottom_layout.addWidget(self.send_btn)
        left_layout.addWidget(QLabel("聊天记录："))
        left_layout.addWidget(self.chat_display)
        left_layout.addLayout(bottom_layout)

        # 用户列表
        self.user_list = QListWidget()
        self.user_list.itemClicked.connect(self.on_user_selected)
        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("用户列表："))
        right_layout.addWidget(self.user_list)

        layout.addLayout(left_layout, 3)
        layout.addLayout(right_layout, 1)

        self.setLayout(layout)

    def on_user_heartbeat(self, ip, name):
        now = time.time()
        user = self.all_users.get(ip)
        if user:
            user['last_seen'] = now
            user['online'] = True
        else:
            self.all_users[ip] = {'name': name, 'last_seen': now, 'online': True}
        self.refresh_users()

    def refresh_users(self):
        now = time.time()
        self.user_list.clear()
        for ip, info in self.all_users.items():
            if now - info['last_seen'] > TIMEOUT_SECONDS:
                info['online'] = False
            status = "✅" if info['online'] else "👤"
            self.user_list.addItem(f"{status} {info['name']} ({ip})")

    def on_user_selected(self, item):
        text = item.text()
        ip = text.split('(')[-1].strip(')')
        self.current_chat_ip = ip
        self.chat_display.clear()
        self.chat_display.append(f"与 {self.all_users[ip]['name']} 聊天：")
        if ip in self.chat_history:
            self.chat_display.append(self.chat_history[ip])

    def send_message(self):
        if not self.current_chat_ip:
            return
        msg = self.input_line.text().strip()
        if not msg:
            return
        sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sender.sendto(msg.encode(), (self.current_chat_ip, MSG_PORT))
        self.append_chat(self.current_chat_ip, f"我说: {msg}")
        self.input_line.clear()

    def append_chat(self, ip, msg):
        if ip not in self.chat_history:
            self.chat_history[ip] = ""
        self.chat_history[ip] += msg + "\n"
        if ip == self.current_chat_ip:
            self.chat_display.append(msg)

    def on_message_received(self, ip, msg):
        name = self.all_users[ip]['name'] if ip in self.all_users else "未知用户"
        full_msg = f"{name} 说: {msg}"
        self.append_chat(ip, full_msg)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = ChatWindow()
    win.show()
    sys.exit(app.exec())
