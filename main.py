# 需要改的地方：
# 1.不使用text框，改用list；这样便于实现 多次对所点击的信息 进行
import socket
import threading
import time
import sys
from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel, QComboBox, QCheckBox
)
from PySide6.QtCore import QTimer

# 5个不同的密码本映射（简单示例，可以根据需求扩展）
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

# 定义广播地址、端口、广播间隔等常量
BROADCAST_IP = '255.255.255.255'  # 广播地址（局域网内所有主机）
PORT_br = 9999  # 用户广播端口（心跳包）
PORT_msg = 9998  # 消息接收端口
DEVICE_NAME = socket.gethostname()  # 当前设备名称（主机名）

LOCAL_IP = None  # 用于存储本地 IP 地址


# 获取当前设备的本地IP地址
def get_local_ip():
    global LOCAL_IP
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('8.8.8.8', 80))  # 连接一个外部地址来获取本地 IP
            LOCAL_IP = s.getsockname()[0]
        except:
            LOCAL_IP = '127.0.0.1'  # 若获取失败则使用回环地址
    return LOCAL_IP


get_local_ip()  # 初始化调用


# 周期性广播自己的IP和名称
def broadcast():
    # 创建一个UDP套接字（socket）。用于发送UDP数据包的网络对象。
    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # AF_INET表示使用IPv4地址。SOCK_DGRAM表示使用UDP协议（Datagram）。
    sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)  # 启用广播模式
    while True:
        message = f"{LOCAL_IP}|{DEVICE_NAME}"  # 广播消息格式：IP|主机名
        sender.sendto(message.encode(), (BROADCAST_IP, PORT_br))  # '255.255.255.255' 是局域网广播地址；发到PORT端口
        time.sleep(2)  # 隔2秒广播一次


# 接收来自其他主机的广播信息
def receive(broadcast_callback):
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # 创建一个 UDP socket，专门用于接收广播包；使用IPV4；UDP协议
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # 允许多个 socket 在相同的端口上“复用地址”；加这一行，可以避免“端口冲突”的报错
    receiver.bind(('', PORT_br))  # '' 表示 端口 绑定到所有本地网络接口（不管你是哪个网卡、Wi-Fi还是有线）；接收发到 端口 的所有信息
    while True:
        data, addr = receiver.recvfrom(1024)
        # data: 收到的原始字节数据； addr: 发件人地址（一个元组，如：('192.168.1.10', 9999)）

        ip, name = data.decode().split('|')  # ip=192.168.0.0  name=“PRINS”
        if ip != LOCAL_IP:  # 忽略自己发出的广播
            broadcast_callback(ip, name)


# 接收来自其他主机的聊天消息
def receive_msg(callback):
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    receiver.bind(('', PORT_msg))

    while True:
        data, addr = receiver.recvfrom(4096)
        msg = data.decode()
        callback(addr[0], msg)


# 类里需要用的静态函数 没必要写类里；就放这里了
# 文本转摩斯码函数
# 列表推导式：从右边看  ： 对于在 text中的每一个字符c；执行：
# c.upper()：将每个字符转换为大写字母。因为摩斯码通常不区分大小写，所有字符都处理成大写。
# morse_dict.get(c.upper(), '')：通过 morse_dict 字典查找字符 c 对应的摩斯码。如果字符在字典中不存在（比如空格或无法识别的符号），返回空字符串 ''。
# ' '.join(...)：这个方法将列表中的所有摩斯码元素用空格连接起来，形成一个字符串。
def text_to_morse(text, morse_dict):
    return ' '.join([morse_dict.get(c.upper(), '') for c in text])


# 摩斯码转文本函数
def morse_to_text(morse_code, morse_dict):
    reversed_dict = {v: k for k, v in morse_dict.items()}  # 把密码本字典 对应关系 反过来 可以直接用get查询值
    return ''.join([reversed_dict.get(m, '') for m in morse_code.split()])


# 主聊天窗口类
class ChatWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("局域网聊天工具")
        self.resize(700, 400)

        # 数据结构：存储所有用户信息与聊天记录
        self.all_users = {}  # {ip: {'name': str, 'last_time': timestamp, 'online': bool}}
        self.chat_history = {}  # {ip: 聊天记录文本}
        self.current_chat_ip = None  # 当前聊天的对象 IP

        self.init_ui()  # 初始化界面

        # 启动线程：心跳广播、心跳接收、消息接收
        threading.Thread(target=broadcast, daemon=True).start()
        threading.Thread(target=receive, args=(self.on_user_heartbeat,), daemon=True).start()
        threading.Thread(target=receive_msg, args=(self.on_message_received,), daemon=True).start()

        # 定时刷新用户在线状态
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_users)
        self.timer.start(2000)

    # 初始化界面布局
    def init_ui(self):
        layout = QHBoxLayout()  # 主布局：左右分栏

        # 左边聊天区域
        left_layout = QVBoxLayout()
        self.chat_display = QTextEdit()  # 聊天显示区域
        self.chat_display.setReadOnly(True)  # 只读
        self.input_line = QLineEdit()  # 输入框
        self.send_btn = QPushButton("发送")  # 发送按钮
        self.send_btn.clicked.connect(self.send_message)  # 绑定点击事件

        bottom_layout = QHBoxLayout()  # 输入框和按钮并排
        bottom_layout.addWidget(self.input_line)
        bottom_layout.addWidget(self.send_btn)

        left_layout.addWidget(QLabel("聊天记录："))
        left_layout.addWidget(self.chat_display)
        left_layout.addLayout(bottom_layout)

        # 右边用户和设置区域
        self.password_book_combobox = QComboBox()
        self.password_book_combobox.addItems(["密码本1", "密码本2", "密码本3", "密码本4", "密码本5"])

        self.user_list = QListWidget()
        self.user_list.itemClicked.connect(self.on_user_selected)

        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("用户列表："))
        right_layout.addWidget(self.user_list)
        right_layout.addWidget(QLabel("选择密码本："))
        right_layout.addWidget(self.password_book_combobox)

        # 加入主布局
        layout.addLayout(left_layout, 3)
        layout.addLayout(right_layout, 1)

        self.setLayout(layout)

    # 收到用户广播（心跳）时更新用户状态
    def on_user_heartbeat(self, ip, name):
        now = time.time()
        user = self.all_users.get(ip)  # 获取ip对应的值；即一个字典
        if user:
            user['last_time'] = now
            user['online'] = True
        else:
            self.all_users[ip] = {'name': name, 'last_time': now, 'online': True}
        self.refresh_users()

    # 刷新用户列表显示（检测是否在线）
    def refresh_users(self):
        now = time.time()
        self.user_list.clear()  # 清空原本列表
        for ip, dic in self.all_users.items():
            if now - dic['last_time'] > 5:  # 时间差大于5s 就认为离线
                dic['online'] = False

            status = "✅" if dic['online'] else "👤"  # 在线/离线图标
            self.user_list.addItem(f"{status} {dic['name']} ({ip})")

    # 用户点击联系人开始聊天
    def on_user_selected(self, item):  # item就是listwidget点击的那一行
        text = item.text()  # 获得的是：  "✅ 小王 (192.168.1.102)"
        ip = text.split('(')[-1].strip(')')  # split 表示 （ 做分割；；取最后一个串；把它strip去掉  ） 得到ip数字
        self.current_chat_ip = ip
        self.chat_display.clear()
        self.chat_display.append(f"与 {self.all_users[ip]['name']} 聊天：")
        if ip in self.chat_history:  # 如果是已存在用户；再次点击 展示部分 加上 历史记录
            self.chat_display.append(self.chat_history[ip])

    # 发送消息
    def send_message(self):
        if not self.current_chat_ip:  # 没有聊天对象；返回
            return

        msg = self.input_line.text().strip()  # 从输入框（QLineEdit）里取出文本，并去掉首尾空格
        if not msg:  # 没写什么就返回
            return

        selected_password_book = self.password_book_combobox.currentIndex()  # 获取选中的密码本
        morse_code = text_to_morse(msg, morse_dicts[selected_password_book])  # 编码成摩斯码

        sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sender.sendto(morse_code.encode(), (self.current_chat_ip, PORT_msg))  # 发送消息

        self.append_chat(self.current_chat_ip, f"我说: {morse_code}")
        self.input_line.clear()  # 发送完 文本框清空

    # 接收到消息时解码并显示
    def on_message_received(self, ip, msg):
        selected_password_book = self.password_book_combobox.currentIndex()
        decoded_msg = morse_to_text(msg, morse_dicts[selected_password_book])
        name = self.all_users[ip]['name'] if ip in self.all_users else "未知用户"
        full_msg = f"{name} 说: {decoded_msg}"
        self.append_chat(ip, full_msg)

    # 消息添加到聊天记录中；发送 接收 都调用
    def append_chat(self, ip, msg):
        if ip not in self.chat_history:  # 如果 该ip第一次出现信息；那么先 创建对应的 聊天历史字典
            self.chat_history[ip] = ""

        self.chat_history[ip] += msg + "\n"  # 字典里添加信息；
        if ip == self.current_chat_ip:  # 如果是正在聊天的ip；那就直接显示出来
            self.chat_display.append(msg)


# 主程序入口
if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = ChatWindow()
    win.show()
    sys.exit(app.exec())
