import socket
import threading
import time
import sys
from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel, QMessageBox
)
from PySide6.QtCore import QTimer

BROADCAST_IP = '255.255.255.255'
PORT = 9999
MSG_PORT = 9998
BROADCAST_INTERVAL = 2
TIMEOUT_SECONDS = 5
DEVICE_NAME = socket.gethostname()

online_users = {}  # { ip: (last_seen_timestamp, name) }
lock = threading.Lock()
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


def receive():
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    receiver.bind(('', PORT))
    while True:
        data, addr = receiver.recvfrom(1024)
        ip, name = data.decode().split('|')
        if ip != LOCAL_IP:
            with lock:
                online_users[ip] = (time.time(), name)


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

        self.current_chat_ip = None  # 当前选中的聊天对象 IP
        self.chat_history = {}  # ip -> chat log text

        self.init_ui()

        # 启动后台线程
        threading.Thread(target=broadcast, daemon=True).start()
        threading.Thread(target=receive, daemon=True).start()
        threading.Thread(target=receive_msg, args=(self.on_message_received,), daemon=True).start()

        # 刷新用户列表定时器
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_user_list)
        self.timer.start(3000)

    def init_ui(self):
        layout = QHBoxLayout()

        # 左侧布局：聊天记录 + 输入框 + 发送按钮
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

        # 右侧布局：用户列表
        self.user_list = QListWidget()
        self.user_list.itemDoubleClicked.connect(self.connect_to_user)

        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("在线用户："))
        right_layout.addWidget(self.user_list)

        layout.addLayout(left_layout, 3)
        layout.addLayout(right_layout, 1)

        self.setLayout(layout)

    def update_user_list(self):
        now = time.time()
        with lock:
            to_remove = []
            self.user_list.clear()
            for ip, (last_seen, name) in list(online_users.items()):
                if now - last_seen > TIMEOUT_SECONDS:
                    to_remove.append(ip)
                else:
                    self.user_list.addItem(f"{name} ({ip})")
            for ip in to_remove:
                del online_users[ip]

    def connect_to_user(self, item):
        name_ip = item.text()
        ip = name_ip.split('(')[-1].strip(')')
        self.current_chat_ip = ip
        self.chat_display.clear()
        self.chat_display.append(f"👉 正在与 {name_ip} 聊天")
        # 加载聊天历史
        if ip in self.chat_history:
            self.chat_display.append(self.chat_history[ip])

    def send_message(self):
        text = self.input_line.text().strip()
        if not text or not self.current_chat_ip:
            return
        sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sender.sendto(text.encode(), (self.current_chat_ip, MSG_PORT))

        self.append_chat(self.current_chat_ip, f"我说: {text}")
        self.input_line.clear()

    def append_chat(self, ip, msg):
        if ip not in self.chat_history:
            self.chat_history[ip] = ""
        self.chat_history[ip] += msg + '\n'

        if ip == self.current_chat_ip:
            self.chat_display.append(msg)

    def on_message_received(self, ip, msg):
        with lock:
            name = online_users.get(ip, ('', '未知设备'))[1]
        message = f"{name} 说: {msg}"
        self.append_chat(ip, message)

        # 如果当前没打开这个聊天窗口，也可以考虑弹窗提示（可选）
        if ip != self.current_chat_ip:
            print(f"新消息来自 {name} ({ip}): {msg}")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = ChatWindow()
    win.show()
    sys.exit(app.exec())
