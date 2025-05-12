# 需要改的地方：
# 1.不使用text框，改用list；这样便于实现 多次对所点击的信息 进行
# 2025.4.21 以上ok；
# 1.增加一个广播 用户；广播聊天区   ok
# 2.密码加密解密再检查；出现问题    OK  /的编码不能变
# 3.接收时的声音                 ok
# 4.增加 点击项目 进行解码         ok
# 2025.4.22 以上ok
# 新的问题：别的电脑 刷新不出用户列表；但是能播放声音  main3
# 用户解决 （参照edge）
#
import socket
import sys
import threading

import numpy as np
import pygame
import time
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QHeaderView, QTableWidgetItem
)
from queue import Queue

from window_ui import Ui_MainWindow

# 5个不同的密码本映射（简单示例，可以根据需求扩展）
morse_dicts = [  # .-/
    {
        'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.', 'G': '--.', 'H': '....', 'I': '..', 'J': '.---',
        'K': '-.-', 'L': '.-..', 'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.', 'S': '...', 'T': '-',
        'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-', 'Y': '-.--', 'Z': '--..', '1': '.----', '2': '..---', '3': '...--',
        '4': '....-', '5': '.....', '6': '-....', '7': '--...', '8': '---..', '9': '----.', '0': '-----', ' ': '/'
    },
    {
        '1': '.-', '2': '-...', '3': '-.-.', '4': '-..', '5': '.', '6': '..-.', '7': '--.', '8': '....', '9': '..', '0': '.---',
        'A': '-.-', 'B': '.-..', 'C': '--', 'D': '-.', 'E': '---', 'F': '.--.', 'G': '--.-', 'H': '.-.', 'I': '...', 'J': '-',
        'K': '..-', 'L': '...-', 'M': '.--', 'N': '-..-', 'O': '-.--', 'P': '--..', 'Q': '.----', 'R': '..---', 'S': '...--',
        'T': '....-', 'U': '.....', 'V': '-....', 'W': '--...', 'X': '---..', 'Y': '----.', 'Z': '-----', ' ': '/'
    },
    {
        'Q': '.-', 'W': '-...', 'E': '-.-.', 'R': '-..', 'T': '.', 'Y': '..-.', 'U': '--.', 'I': '....', 'O': '..', 'P': '.---',
        '1': '-.-', '2': '.-..', '3': '--', '4': '-.', '5': '---', '6': '.--.', '7': '--.-', '8': '.-.', '9': '...', '0': '-',
        'A': '..-', 'S': '...-', 'D': '.--', 'F': '-..-', 'G': '-.--', 'H': '--..', 'J': '.----', 'K': '..---', 'L': '...--',
        'Z': '....-', 'X': '.....', 'C': '-....', 'V': '--...', 'B': '---..', 'N': '----.', 'M': '-----', ' ': '/'
    },
    {
        'Z': '.-', 'X': '-...', 'C': '-.-.', 'V': '-..', 'B': '.', 'N': '..-.', 'M': '--.', '9': '....', '8': '..', '7': '.---',
        '6': '-.-', '5': '.-..', '4': '--', '3': '-.', '2': '---', '1': '.--.', '0': '--.-', 'Q': '.-.', 'W': '...', 'E': '-',
        'R': '..-', 'T': '...-', 'Y': '.--', 'U': '-..-', 'I': '-.--', 'O': '--..', 'P': '.----', 'A': '..---', 'S': '...--',
        'D': '....-', 'F': '.....', 'G': '-....', 'H': '--...', 'J': '---..', 'K': '----.', 'L': '-----', ' ': '/'
    },
    {
        'P': '.-', 'O': '-...', 'I': '-.-.', 'U': '-..', 'Y': '.', 'T': '..-.', 'R': '--.', 'E': '....', 'W': '..', 'Q': '.---',
        'M': '-.-', 'N': '.-..', 'B': '--', 'V': '-.', 'C': '---', 'X': '.--.', 'Z': '--.-', '9': '.-.', '8': '...', '7': '-',
        '6': '..-', '5': '...-', '4': '.--', '3': '-..-', '2': '-.--', '1': '--..', '0': '.----', 'A': '..---', 'S': '...--',
        'L': '....-', 'K': '.....', 'J': '-....', 'H': '--...', 'G': '---..', 'F': '----.', 'D': '-----', ' ': '/'
    },
]

# 定义广播地址、端口、广播间隔等常量
BROADCAST_IP = '255.255.255.255'  # 广播地址（局域网内所有主机）
PORT_br = 9999  # 用户广播端口（心跳包）
PORT_msg = 9998  # 消息接收端口
PORT_msg_gb = 9997  # 广播区消息端口
DEVICE_NAME = socket.gethostname()  # 当前设备名称（主机名）

LOCAL_IP = None  # 用于存储本地 IP 地址

# 声音参数
FREQ = 700  # beep 频率（Hz）
DOT_DURATION = 100  # 点的时长（毫秒）
DASH_DURATION = 300  # 横线的时长（毫秒）
SYMBOL_SPACE = 0.1  # 每个符号之间间隔
WORD_SPACE = 0.5  # 每个单词之间间隔
queue_mores = Queue()

# 初始化pygame
pygame.mixer.init(frequency=22050, size=-16, channels=2)


# 播放一个摩斯码符号
def play_morse():
    while True:
        morse = queue_mores.get()  # 获取队列中的摩斯码
        for symbol in morse:
            if symbol == '.':  # 点
                play_beep(DOT_DURATION)
            elif symbol == '-':  # 横线
                play_beep(DASH_DURATION)
            elif symbol == '/':  # 单词间停顿
                time.sleep(WORD_SPACE)
            time.sleep(SYMBOL_SPACE)

        time.sleep(0.1)  # 稍微等待，防止高频次切换


def play_beep(duration_ms):
    # 计算音频数据
    sample_rate = 22050  # 采样率
    samples = int(sample_rate * duration_ms / 1000)  # 样本数量
    t = np.linspace(0, duration_ms / 1000.0, samples, False)  # 生成时间轴
    wave = 0.5 * np.sin(2 * np.pi * FREQ * t)  # 生成正弦波

    # 将音频数据转换为 16-bit PCM 格式
    wave = np.int16(wave * 32767)

    # 创建立体声（复制单通道到两个通道）
    stereo_wave = np.column_stack((wave, wave))  # 转换为二维数组

    # 使用 pygame 播放音频
    sound = pygame.sndarray.make_sound(stereo_wave)
    sound.play()
    time.sleep(duration_ms / 1000.0)  # 播放指定时长的声音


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


# 周期性广播自己的IP和名称
def broadcast():
    # 创建一个UDP套接字（socket）。用于发送UDP数据包的网络对象。
    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # AF_INET表示使用IPv4地址。SOCK_DGRAM表示使用UDP协议（Datagram）。
    sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)  # 启用广播模式
    sender.bind((LOCAL_IP, PORT_br))  # *****************************************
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


# 接收来自其他主机的单独聊天消息
def receive_msg(callback):
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    receiver.bind(('', PORT_msg))  # 9998

    while True:
        data, addr = receiver.recvfrom(4096)
        msg = data.decode()
        queue_mores.put(msg)  # 把要播放的加到队列
        callback(addr[0], msg)


# 之所以上下两个接收  主要就是端口不一样了；每个端口都需要持续检测
# 接收来自其他主机的广播聊天消息
def receive_msg_gb(callback):
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    receiver.bind(('', PORT_msg_gb))  # 9997

    while True:
        data, addr = receiver.recvfrom(4096)  # data: 收到的原始字节数据； addr: 发件人地址（一个元组，如：('192.168.1.10', 9999)）
        msg, name = data.decode().split('|')  # msg=信息 name=“PRINS”  这一步会把自己发的也解析出来
        if addr[0] != LOCAL_IP:  # 广播区；机制： 直接发广播  -》自己收到（不响） -》展示；别人收到（响）-》展示
            queue_mores.put(msg)  # 把要播放的加到队列
        callback(msg, name)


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
    return ''.join([reversed_dict.get(m, '').lower() for m in morse_code.split()])


# table表自动填充
def adjust_col_row(tableWidget):
    tableWidget.horizontalHeader().setStretchLastSection(True)
    for i in range(tableWidget.columnCount()):
        tableWidget.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
    for i in range(tableWidget.rowCount()):
        tableWidget.verticalHeader().setSectionResizeMode(i, QHeaderView.Stretch)


class ChatWindow(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        adjust_col_row(self.tableWidget)
        self.setWindowTitle("局域网聊天工具")
        self.resize(700, 400)

        # 数据结构：存储所有用户信息与聊天记录
        self.all_users = {
            BROADCAST_IP: {'name': "广播", 'last_time': time.time()}  # 广播用户
        }
        # {ip: {'name': str, 'last_time': timestamp, 'online': bool}}

        self.chat_history = {}  # {ip: [{“header”：发送，left：内容，right：解码},{......}]}
        # {1:[{},{},{}],2:[],3:[]}  self.chat_history[ip][行数]["header"]

        self.chat_history_gb = []  # [{“header”：主机名字，left：内容，right：解码}，{}，{}]
        self.current_chat_ip = None  # 当前聊天的对象 IP

        # 在原有的程序上对接；（当然也可以直接改组件名字）
        self.chat_display = self.tableWidget
        self.chat_display.itemClicked.connect(self.jiema_row)
        self.input_line = self.lineEdit  # 输入框
        self.send_btn = self.pushButton  # 发送按钮
        self.send_btn.clicked.connect(self.send_message)  # 绑定点击事件

        # 右边用户和设置区域
        self.password_book_combobox = self.comboBox
        self.user_list = self.listWidget
        self.user_list.itemClicked.connect(self.on_user_selected)

        '''广播自己的信息；接收广播；2个线程'''
        threading.Thread(target=broadcast, daemon=True).start()
        threading.Thread(target=receive, args=(self.on_user_heartbeat,), daemon=True).start()

        '''接收单个用户；接收广播区；播放声音； 3个线程'''
        threading.Thread(target=receive_msg, args=(self.on_message_received,), daemon=True).start()
        threading.Thread(target=receive_msg_gb, args=(self.on_message_received_gb,), daemon=True).start()
        threading.Thread(target=play_morse, daemon=True).start()

        # 定时刷新用户在线状态
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_users)
        self.timer.start(2000)

    # 收到用户广播（心跳）时更新用户状态
    def on_user_heartbeat(self, ip, name):
        now = time.time()
        user = self.all_users.get(ip)  # 获取ip对应的值；即一个字典
        if user:
            user['last_time'] = now
        else:
            self.all_users[ip] = {'name': name, 'last_time': now}
        self.refresh_users()

    # 刷新用户列表显示（检测是否在线）
    def refresh_users(self):
        now = time.time()
        self.all_users[BROADCAST_IP]["last_time"] = now  # 保证广播区不掉线
        self.user_list.clear()  # 清空原本列表
        for ip, dic in self.all_users.items():
            if now - dic['last_time'] < 5:  # 时间差大于5s 就认为离线
                self.user_list.addItem(f"✅{dic['name']} ({ip})")
            else:
                self.user_list.addItem(f"👤 {dic['name']} ({ip})")

    # 用户点击联系人开始聊天
    def on_user_selected(self, item):  # item就是listwidget点击的那一行
        text = item.text()  # 获得的是：  "✅ 小王 (192.168.1.102)"
        ip = text.split('(')[-1].strip(')')  # split 表示 （ 做分割；；取最后一个串；把它strip去掉  ） 得到ip数字
        self.current_chat_ip = ip

        self.chat_display.setRowCount(0)  # tablewidget的清除行
        if ip == BROADCAST_IP:  # 点的是广播区
            for i in range(len(self.chat_history_gb)):
                self.chat_display.insertRow(i)  # 插入新行
                # 设置这一行的名字（垂直表头）
                self.chat_display.setVerticalHeaderItem(i, QTableWidgetItem(self.chat_history_gb[i]["header"]))
                # 设置这一行的内容
                self.chat_display.setItem(i, 0, QTableWidgetItem(self.chat_history_gb[i]["left"]))
                self.chat_display.setItem(i, 1, QTableWidgetItem(self.chat_history_gb[i]["right"]))
        else:  # 单独用户
            if ip in self.chat_history:  # 如果是已存在用户；再次点击 展示部分 加上 历史记录
                for i in range(len(self.chat_history[ip])):
                    self.chat_display.insertRow(i)  # 插入新行
                    # 设置这一行的名字（垂直表头）
                    self.chat_display.setVerticalHeaderItem(i, QTableWidgetItem(self.chat_history[ip][i]["header"]))
                    # 设置这一行的内容
                    self.chat_display.setItem(i, 0, QTableWidgetItem(self.chat_history[ip][i]["left"]))
                    self.chat_display.setItem(i, 1, QTableWidgetItem(self.chat_history[ip][i]["right"]))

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

        if self.current_chat_ip == BROADCAST_IP:  # 广播区
            morse_code = f"{morse_code}|{DEVICE_NAME}"  # 广播区发的消息 是 内容 + 主机名
            sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)  # 启用广播模式
            sender.bind((LOCAL_IP, PORT_msg_gb))  # ****************************************
            sender.sendto(morse_code.encode(), (BROADCAST_IP, PORT_msg_gb))  # 发送到广播区端口
            self.input_line.clear()  # 发送完 文本框清空
        else:  # 单独用户
            sender.sendto(morse_code.encode(), (self.current_chat_ip, PORT_msg))  # 发送消息
            # 发送信息 显示文本
            self.append_chat(self.current_chat_ip, f"发送: {msg}")
            self.input_line.clear()  # 发送完 文本框清空

    # 接收到消息时解码并显示
    def on_message_received(self, ip, msg):  # 接受的是 莫斯密码
        full_msg = f"接收: {msg}"  # 加个 行头
        self.append_chat(ip, full_msg)

    # 消息添加到聊天记录中；发送 接收 都调用
    def append_chat(self, ip, msg):
        if ip not in self.chat_history:  # 如果 该ip第一次出现信息；那么先 创建对应的 聊天历史字典
            self.chat_history[ip] = []

        if msg.split(":")[0] == "发送":
            self.chat_history[ip].append({
                "header": msg.split(":")[0],  # 行头 ： 发送
                "left": msg.split(":")[-1],  # 发送文本
                "right": ""  # 解码文本
            })
        else:
            selected_password_book = self.password_book_combobox.currentIndex()
            decoded_msg = morse_to_text(msg.split(":")[-1], morse_dicts[selected_password_book])  # 解码
            self.chat_history[ip].append({
                "header": msg.split(":")[0],  # 行头 ： 接收
                "left": msg.split(":")[-1],  # 接收的moss
                "right": decoded_msg  # 解码文本
            })

        if ip == self.current_chat_ip:  # 如果是正在聊天的ip；那就直接显示出来
            row_position = self.chat_display.rowCount()  # 获取当前行数
            self.chat_display.insertRow(row_position)  # 插入新行

            # 设置这一行的名字（垂直表头）
            self.chat_display.setVerticalHeaderItem(row_position, QTableWidgetItem(self.chat_history[ip][row_position]["header"]))
            # 设置这一行的内容
            self.chat_display.setItem(row_position, 0, QTableWidgetItem(self.chat_history[ip][row_position]["left"]))
            self.chat_display.setItem(row_position, 1, QTableWidgetItem(self.chat_history[ip][row_position]["right"]))

    # 广播区的消息 接收 解码 显示
    def on_message_received_gb(self, msg, name):  # ip:发起广播的地址  msg：消息  name:发广播的主机名
        selected_password_book = self.password_book_combobox.currentIndex()
        decoded_msg = morse_to_text(msg, morse_dicts[selected_password_book])  # 解码

        self.chat_history_gb.append({"header": name, "left": msg, "right": decoded_msg})

        if self.current_chat_ip == BROADCAST_IP:  # 如果界面就在广播区；就直接显示
            row_position = self.chat_display.rowCount()  # 获取当前行数
            self.chat_display.insertRow(row_position)  # 插入新行

            # 设置这一行的名字（垂直表头）
            self.chat_display.setVerticalHeaderItem(row_position, QTableWidgetItem(name))
            # 设置这一行的内容
            self.chat_display.setItem(row_position, 0, QTableWidgetItem(msg))
            self.chat_display.setItem(row_position, 1, QTableWidgetItem(decoded_msg))

    def jiema_row(self, item):
        row = item.row()  # 从0开始
        selected_password_book = self.password_book_combobox.currentIndex()

        if self.current_chat_ip == BROADCAST_IP:  # 处于广播区
            decoded_msg = morse_to_text(self.chat_history_gb[row]["left"], morse_dicts[selected_password_book])  # 解码
            self.chat_history_gb[row]["right"] = decoded_msg  # 聊天记录改变
            self.chat_display.item(row, 1).setText(decoded_msg)  # 展示内容改变
        else:  # 单独聊天区  上下区别在于  俩天记录的结构不同；所以格式不同
            decoded_msg = morse_to_text(self.chat_history[self.current_chat_ip][row]["left"], morse_dicts[selected_password_book])  # 解码
            self.chat_history[self.current_chat_ip][row]["right"] = decoded_msg  # 聊天记录改变
            self.chat_display.item(row, 1).setText(decoded_msg)  # 展示内容改变


# 主程序入口
if __name__ == '__main__':
    app = QApplication(sys.argv)
    get_local_ip()  # 初始化调用
    win = ChatWindow()
    win.show()
    sys.exit(app.exec())
