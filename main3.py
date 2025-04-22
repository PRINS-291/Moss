import socket
import sys
import time
from threading import Event

import numpy as np
from PySide6.QtCore import QThread, Signal, QTimer
from PySide6.QtWidgets import QApplication, QMainWindow, QHeaderView

from window_ui import Ui_MainWindow

# 定义广播地址、端口、广播间隔等常量
BROADCAST_IP = '255.255.255.255'  # 广播地址（局域网内所有主机）
PORT_br = 9999  # 用户广播端口（心跳包）
PORT_msg = 9998  # 消息接收端口
PORT_msg_gb = 9997  # 广播区消息端口
DEVICE_NAME = socket.gethostname()  # 当前设备名称（主机名）
LOCAL_IP = None  # 用于存储本地 IP 地址


class Guang(QThread):  # 广播线程 不断运行
    def __init__(self):
        super().__init__()
        global LOCAL_IP  # 广播前 先初始化，获得自己的ip；一会发出去
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            try:
                s.connect(('8.8.8.8', 80))  # 连接一个外部地址来获取本地 IP
                LOCAL_IP = s.getsockname()[0]
            except:
                LOCAL_IP = '127.0.0.1'  # 若获取失败则使用回环地址

        # 创建一个UDP套接字（socket）。用于发送UDP数据包的网络对象。
        self.sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # AF_INET表示使用IPv4地址。SOCK_DGRAM表示使用UDP协议（Datagram）。
        self.sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)  # 启用广播模式

    def run(self):
        message = f"{LOCAL_IP}|{DEVICE_NAME}"  # 广播消息格式：IP|主机名
        while not self.isInterruptionRequested():
            self.sender.sendto(message.encode(), (BROADCAST_IP, PORT_br))  # '255.255.255.255' 是局域网广播地址；发到PORT端口
            time.sleep(2)  # 隔2秒广播一次

    def stop(self):
        if self.sender:
            self.sender.close()
        self.requestInterruption()


class Guang_rec(QThread):  # 广播接收线程 不断运行
    ip_name_signal = Signal(np.ndarray)

    def __init__(self):
        super().__init__()
        # 创建一个UDP套接字（socket）。用于发送UDP数据包的网络对象。
        self.receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # AF_INET表示使用IPv4地址。SOCK_DGRAM表示使用UDP协议（Datagram）。
        self.receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # 允许多个 socket 在相同的端口上“复用地址”；加这一行，可以避免“端口冲突”的报错
        self.receiver.bind(('', PORT_br))

    def run(self):
        ip_name = {}
        while not self.isInterruptionRequested():
            data, addr = self.receiver.recvfrom(1024)
            # data: 收到的原始字节数据； addr: 发件人地址（一个元组，如：('192.168.1.10', 9999)）

            ip, name = data.decode().split('|')  # ip=192.168.0.0  name=“PRINS”
            if ip != LOCAL_IP:  # 忽略自己发出的广播
                ip_name['ip'] = ip
                ip_name['name'] = name
                self.ip_name_signal.emit(ip_name)
            time.sleep(0.01)


    def stop(self):
        self.requestInterruption()
        if self.receiver:
            # 优雅关闭发送通道
            self.receiver.close()


# table表自动填充
def adjust_col_row(tableWidget):
    tableWidget.horizontalHeader().setStretchLastSection(True)
    for i in range(tableWidget.columnCount()):
        tableWidget.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
    for i in range(tableWidget.rowCount()):
        tableWidget.verticalHeader().setSectionResizeMode(i, QHeaderView.Stretch)


class MainWindow(QMainWindow, Ui_MainWindow):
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

        # 在原有的程序上对接；（当然也可以直接改组件名字）
        # self.chat_display = self.tableWidget
        # self.chat_display.itemClicked.connect(self.jiema_row)
        self.input_line = self.lineEdit  # 输入框
        # self.send_btn = self.pushButton  # 发送按钮
        # self.send_btn.clicked.connect(self.send_message)  # 绑定点击事件
        self.password_book_combobox = self.comboBox
        self.user_list = self.listWidget
        # self.user_list.itemClicked.connect(self.on_user_selected)

        self.stop_event = Event()  # 停止事件
        self.guang = Guang()
        self.guang_rec = Guang_rec()
        self.guang_rec.ip_name_signal.connect(self.add_user)

        self.guang.start()
        self.guang_rec.start()

        # 定时刷新用户在线状态
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_users)
        self.timer.start(2000)

    def add_user(self, ip_name):
        ip = ip_name['ip']
        now = time.time()
        if ip_name['ip'] in self.all_users.keys():  # 用户已添加
            self.all_users[ip]['last_time'] = now
        else:  # 新用户 添加信息
            self.all_users[ip] = {'name': ip_name['name'], 'last_time': now}

        self.refresh_users()

    def refresh_users(self):  # 刷新列表
        now = time.time()
        self.all_users[BROADCAST_IP]["last_time"] = now  # 保证广播区不掉线
        self.user_list.clear()  # 清空原本列表

        for ip, dic in self.all_users.items():
            if now - dic['last_time'] < 5:  # 时间差大于5s 就认为离线
                self.user_list.addItem(f"✅{dic['name']} ({ip})")
            else:
                self.user_list.addItem(f"👤 {dic['name']} ({ip})")

    def closeEvent(self, event):
        self.guang.stop()
        self.guang_rec.stop()

        self.guang.wait()
        self.guang_rec.wait()

        event.accept()


# 主程序入口
if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
