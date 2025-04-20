import socket
import threading
import time
import sys
from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel, QComboBox, QCheckBox
)
from PySide6.QtCore import QTimer

# 定义多个不同的摩尔斯码字典
morse_dicts = [
    {
        'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.', 'G': '--.', 'H': '....', 'I': '..', 'J': '.---',
        'K': '-.-', 'L': '.-..', 'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.', 'S': '...', 'T': '-',
        'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-', 'Y': '-.--', 'Z': '--..', '1': '.----', '2': '..---', '3': '...--',
        '4': '....-', '5': '.....', '6': '-....', '7': '--...', '8': '---..', '9': '----.', '0': '-----', ' ': '/'
    },
    {
        'A': '--..', 'B': '.-..', 'C': '.-.-', 'D': '--.', 'E': '-..-', 'F': '...-', 'G': '-.-', 'H': '-.-.', 'I': '..', 'J': '----.',
        'K': '.---', 'L': '...', 'M': '-.-.', 'N': '-.-.', 'O': '----', 'P': '..---', 'Q': '--.-', 'R': '-.-..', 'S': '..-.', 'T': '/',
        'U': '...--', 'V': '.--.', 'W': '.----', 'X': '-..-', 'Y': '.-.', 'Z': '....-', '1': '...-', '2': '-..', '3': '---..',
        '4': '.-.-', '5': '-...', '6': '..---', '7': '---.-', '8': '-....', '9': '----.', '0': '-....-', ' ': '-'
    },
    {
        'A': '..-', 'B': '.-.-', 'C': '.--.', 'D': '-.-.', 'E': '-.-.-', 'F': '....', 'G': '.-..', 'H': '---', 'I': '---.-', 'J': '----',
        'K': '---..', 'L': '.---', 'M': '.----', 'N': '.-', 'O': '-..-', 'P': '...--', 'Q': '----.', 'R': '....-', 'S': '.-.', 'T': '-...',
        'U': '-.-', 'V': '--..', 'W': '..', 'X': '.-.-.', 'Y': '..---', 'Z': '-....-', '1': '----.', '2': '.--.', '3': '-..-.',
        '4': '---..', '5': '....-', '6': '.-.-', '7': '.---', '8': '....', '9': '--...', '0': '/ ', ' ': '.-.'
    },
    {
        'A': '.--.', 'B': '----', 'C': '-.-.-', 'D': '....-', 'E': '..---', 'F': '-.-.', 'G': '..', 'H': '--..', 'I': '.-..', 'J': '--.-',
        'K': '.-.-.', 'L': '-.-', 'M': '-..-', 'N': '---..', 'O': '-.-.', 'P': '....', 'Q': '..-.', 'R': '--...', 'S': '.--.', 'T': '--..-',
        'U': '.---', 'V': '-....', 'W': '.-.', 'X': '---.-', 'Y': '-...', 'Z': '---.', '1': '--.', '2': '-..', '3': '...-',
        '4': '...--', '5': '-.-..', '6': '.-.-', '7': '.----', '8': '....-', '9': '.---.', '0': '-.-', ' ': '---'
    },
    {
        'A': '-.-', 'B': '....', 'C': '-..-', 'D': '.-.-', 'E': '-', 'F': '--..', 'G': '.-.', 'H': '----.', 'I': '.---', 'J': '..-',
        'K': '.--.', 'L': '--.-', 'M': '----.', 'N': '--..-', 'O': '.-..', 'P': '.---.', 'Q': '.-', 'R': '-...', 'S': '..-.-',
        'T': '/', 'U': '---..', 'V': '-.-.', 'W': '....-', 'X': '-..-.', 'Y': '.-.', 'Z': '.-.-.', '1': '--..', '2': '-..-',
        '3': '.---', '4': '---', '5': '-.-', '6': '.----', '7': '...--', '8': '-...', '9': '.--.', '0': '--.-', ' ': '....'
    }
]

BROADCAST_IP = '255.255.255.255'  # 广播地址
PORT = 9999  # 用于广播用户信息的端口
MSG_PORT = 9998  # 用于发送聊天消息的端口
BROADCAST_INTERVAL = 2  # 广播消息的时间间隔，单位：秒
TIMEOUT_SECONDS = 5  # 用户离线的超时时间，单位：秒
DEVICE_NAME = socket.gethostname()  # 获取本机的设备名

LOCAL_IP = None  # 本机IP地址，初始化为None


# 获取本地设备的IP地址
def get_local_ip():
    global LOCAL_IP
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('8.8.8.8', 80))  # 连接外部地址来确定本机IP
            LOCAL_IP = s.getsockname()[0]  # 获取本机的IP地址
        except:
            LOCAL_IP = '127.0.0.1'  # 如果失败，返回默认的本地回环地址
    return LOCAL_IP


get_local_ip()  # 获取本机IP地址


# 根据密码本和字符返回对应的摩尔斯码
def text_to_morse(text, morse_dict):
    return ' '.join([morse_dict.get(c.upper(), '') for c in text])


# 根据密码本和摩尔斯码返回对应的字符
def morse_to_text(morse_code, morse_dict):
    reversed_dict = {v: k for k, v in morse_dict.items()}  # 反转字典，以便进行摩尔斯码解码
    return ''.join([reversed_dict.get(m, '') for m in morse_code.split()])


# 广播本地设备信息到局域网
def broadcast():
    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # 创建UDP套接字
    sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)  # 设置为广播模式
    while True:
        message = f"{LOCAL_IP}|{DEVICE_NAME}"  # 广播消息格式：IP|设备名
        sender.sendto(message.encode(), (BROADCAST_IP, PORT))  # 发送广播消息
        time.sleep(BROADCAST_INTERVAL)  # 每隔指定时间发送一次


# 接收其他设备的广播信息
def receive(broadcast_callback):
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # 创建接收UDP消息的套接字
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # 允许重新使用地址
    receiver.bind(('', PORT))  # 绑定端口
    while True:
        data, addr = receiver.recvfrom(1024)  # 接收数据
        ip, name = data.decode().split('|')  # 解码并提取IP和设备名
        if ip != LOCAL_IP:  # 如果是其他设备的消息
            broadcast_callback(ip, name)  # 调用回调处理设备信息


# 接收聊天消息
def receive_msg(callback):
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # 创建接收聊天消息的UDP套接字
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # 允许重新使用地址
    receiver.bind(('', MSG_PORT))  # 绑定消息端口
    while True:
        data, addr = receiver.recvfrom(4096)  # 接收聊天消息
        msg = data.decode()  # 解码消息
        callback(addr[0], msg)  # 调用回调函数处理消息


# 主聊天窗口类
class ChatWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("局域网聊天工具")  # 设置窗口标题
        self.resize(700, 400)  # 设置窗口大小

        # 初始化数据结构
        self.all_users = {}  # 存储所有在线用户的字典，格式：IP -> {name, last_seen, online}
        self.chat_history = {}  # 存储聊天记录，格式：IP -> chat text
        self.current_chat_ip = None  # 当前选中的聊天用户IP

        self.init_ui()  # 初始化UI界面

        # 启动线程
        threading.Thread(target=broadcast, daemon=True).start()  # 启动广播线程
        threading.Thread(target=receive, args=(self.on_user_heartbeat,), daemon=True).start()  # 启动接收广播线程
        threading.Thread(target=receive_msg, args=(self.on_message_received,), daemon=True).start()  # 启动接收消息线程

        self.timer = QTimer()  # 创建定时器
        self.timer.timeout.connect(self.refresh_users)  # 每次超时调用刷新用户列表的函数
        self.timer.start(2000)  # 每2秒刷新一次用户列表

    # 初始化UI界面
    def init_ui(self):
        layout = QHBoxLayout()

        # 聊天面板
        left_layout = QVBoxLayout()
        self.chat_display = QTextEdit()  # 聊天记录显示框
        self.chat_display.setReadOnly(True)  # 设置为只读
        self.input_line = QLineEdit()  # 输入框
        self.send_btn = QPushButton("发送")  # 发送按钮
        self.send_btn.clicked.connect(self.send_message)  # 发送按钮点击事件
        bottom_layout = QHBoxLayout()  # 输入框和按钮的水平布局
        bottom_layout.addWidget(self.input_line)
        bottom_layout.addWidget(self.send_btn)
        left_layout.addWidget(QLabel("聊天记录："))
        left_layout.addWidget(self.chat_display)
        left_layout.addLayout(bottom_layout)

        # 密码本选择框
        self.password_book_combobox = QComboBox()  # 密码本选择框
        self.password_book_combobox.addItems(["密码本1", "密码本2", "密码本3", "密码本4", "密码本5"])  # 添加密码本选项

        # 用户列表
        self.user_list = QListWidget()  # 用户列表框
        self.user_list.itemClicked.connect(self.on_user_selected)  # 用户选择事件
        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("用户列表："))
        right_layout.addWidget(self.user_list)
        right_layout.addWidget(QLabel("选择密码本："))
        right_layout.addWidget(self.password_book_combobox)

        layout.addLayout(left_layout, 3)  # 将左侧布局添加到主布局中
        layout.addLayout(right_layout, 1)  # 将右侧布局添加到主布局中

        self.setLayout(layout)  # 设置窗口的整体布局

    # 用户选择事件
    def on_user_selected(self, item):
        ip = item.text().split('|')[0]  # 获取被选中的用户的IP地址
        self.current_chat_ip = ip  # 更新当前聊天的IP地址
        self.chat_display.clear()  # 清除聊天记录显示框
        if ip in self.chat_history:
            self.chat_display.setPlainText(self.chat_history[ip])  # 显示该用户的历史聊天记录

    # 接收到广播的设备信息时
    def on_user_heartbeat(self, ip, name):
        if ip != LOCAL_IP:  # 如果接收到的设备不是当前设备
            if ip not in self.all_users:
                self.all_users[ip] = {'name': name, 'last_seen': time.time(), 'online': True}  # 添加用户信息
                self.user_list.addItem(f"{ip}|{name}")  # 将新用户添加到用户列表
            else:
                self.all_users[ip]['last_seen'] = time.time()  # 更新用户最后一次在线时间
                self.all_users[ip]['online'] = True  # 确认用户在线

    # 刷新用户列表，去除离线用户
    def refresh_users(self):
        current_time = time.time()
        offline_users = []
        for ip, user_info in self.all_users.items():
            if current_time - user_info['last_seen'] > TIMEOUT_SECONDS:  # 如果超过超时时间认为用户离线
                user_info['online'] = False
                offline_users.append(ip)  # 记录下离线用户
        for ip in offline_users:
            self.all_users[ip]['online'] = False  # 标记离线用户
            # 从列表中移除离线用户
            for i in range(self.user_list.count()):
                if self.user_list.item(i).text().startswith(ip):
                    self.user_list.takeItem(i)
                    break

    # 发送消息到选中的用户
    def send_message(self):
        if not self.current_chat_ip:
            return  # 如果没有选中任何用户，直接返回
        message = self.input_line.text()  # 获取输入框中的消息
        if not message:
            return  # 如果消息为空，直接返回
        self.chat_history.setdefault(self.current_chat_ip, '')  # 确保当前用户有聊天记录
        self.chat_history[self.current_chat_ip] += f"我: {message}\n"  # 将消息添加到聊天记录中
        self.chat_display.append(f"我: {message}")  # 在聊天记录框中显示消息
        self.input_line.clear()  # 清空输入框
        # 发送消息到目标用户
        sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sender.sendto(message.encode(), (self.current_chat_ip, MSG_PORT))

    # 接收到其他用户的聊天消息时
    def on_message_received(self, sender_ip, message):
        if sender_ip not in self.chat_history:
            self.chat_history[sender_ip] = ''  # 如果该用户没有历史记录，创建一个空记录
        self.chat_history[sender_ip] += f"{sender_ip}: {message}\n"  # 将接收到的消息添加到历史记录中
        if self.current_chat_ip == sender_ip:  # 如果当前正在和该用户聊天，更新显示框
            self.chat_display.setPlainText(self.chat_history[sender_ip])


# 主程序
if __name__ == "__main__":
    app = QApplication(sys.argv)  # 创建应用程序对象
    window = ChatWindow()  # 创建聊天窗口对象
    window.show()  # 显示聊天窗口
    sys.exit(app.exec())  # 运行Qt应用程序的事件循环
