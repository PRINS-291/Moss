import sys
import socket
import threading
import time

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QMessageBox, QLabel,
    QListWidget, QInputDialog
)
from PySide6.QtCore import Qt, QMetaObject

DISCOVERY_PORT = 9999
BROADCAST_INTERVAL = 5

class MorseChatApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("用户发现与聊天")
        self.setGeometry(100, 100, 700, 450)

        self.my_port = None
        self.nickname = None
        self.client_socket = None
        self.users = {}  # {nickname@ip:port: (ip, port)}

        self.init_ui()
        self.show_settings_dialog()

    def init_ui(self):
        layout = QHBoxLayout()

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

        self.user_list = QListWidget()
        self.user_list.itemDoubleClicked.connect(self.connect_to_user)

        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("在线用户："))
        right_layout.addWidget(self.user_list)

        layout.addLayout(left_layout, 3)
        layout.addLayout(right_layout, 1)

        self.setLayout(layout)

    def show_settings_dialog(self):
        name, ok = QInputDialog.getText(self, "设置昵称", "请输入你的昵称:")
        if ok and name:
            self.nickname = name
        else:
            self.nickname = "匿名"

        port, ok = QInputDialog.getInt(self, "端口设置", "请输入你的端口号:", value=5000)
        if ok:
            self.my_port = port

        threading.Thread(target=self.start_server, daemon=True).start()
        threading.Thread(target=self.broadcast_presence, daemon=True).start()
        threading.Thread(target=self.listen_for_discovery, daemon=True).start()

    def append_chat(self, text, prefix=""):
        self.chat_display.append(f"{prefix}{text}")

    def send_message(self):
        if not self.client_socket:
            QMessageBox.warning(self, "未连接", "请选择一个用户进行连接")
            return

        msg = self.input_line.text().strip()
        if not msg:
            return

        self.client_socket.sendall(msg.encode())
        self.append_chat(msg, prefix="你：")
        self.input_line.clear()

    def start_server(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind(('0.0.0.0', self.my_port))
        server.listen(5)
        print(f"[SERVER] 监听中：{self.my_port}")

        while True:
            conn, addr = server.accept()
            print(f"[SERVER] 连接来自：{addr}")
            threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True).start()

    def handle_client(self, conn, addr):
        while True:
            try:
                data = conn.recv(1024).decode()
                if data:
                    print(f"[SERVER] 收到：{data}")
                    self.append_chat(data, prefix=f"{addr[0]}：")
            except:
                break

    def start_client(self, ip, port):
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.client_socket.connect((ip, port))
            print(f"[CLIENT] 已连接到 {ip}:{port}")
        except Exception as e:
            print("[CLIENT] 连接失败", e)

    def broadcast_presence(self):
        udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        msg = f"{self.nickname}:{self.my_port}"

        while True:
            udp_socket.sendto(msg.encode(), ('<broadcast>', DISCOVERY_PORT))
            time.sleep(BROADCAST_INTERVAL)

    def listen_for_discovery(self):
        udp_listener = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp_listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        udp_listener.bind(('', DISCOVERY_PORT))

        while True:
            try:
                data, addr = udp_listener.recvfrom(1024)
                msg = data.decode()
                name, port = msg.split(":")
                ip = addr[0]
                port = int(port)

                identifier = f"{name}@{ip}:{port}"
                if identifier not in self.users and ip != self.get_own_ip():
                    self.users[identifier] = (ip, port)

                    # 在主线程中更新用户列表
                    QMetaObject.invokeMethod(self, "update_user_list", Qt.QueuedConnection, identifier)
            except Exception as e:
                print("[DISCOVERY] 错误：", e)

    def update_user_list(self, identifier):
        self.user_list.addItem(identifier)

    def connect_to_user(self, item):
        identifier = item.text()
        ip, port = self.users[identifier]
        self.partner_ip = ip
        self.partner_port = port
        threading.Thread(target=self.start_client, args=(ip, port), daemon=True).start()

    def get_own_ip(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
        except:
            return "127.0.0.1"
        finally:
            s.close()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MorseChatApp()
    window.show()
    sys.exit(app.exec())
