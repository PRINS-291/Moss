import socket
import sys
import threading
import time

import winsound
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QMessageBox, QLabel, QInputDialog
)

# 摩斯码字典
MORSE_CODE_DICT = {
    'A': '01', 'B': '1000', 'C': '1010', 'D': '100', 'E': '0', 'F': '0010',
    'G': '110', 'H': '0000', 'I': '00', 'J': '0111', 'K': '101', 'L': '0100',
    'M': '11', 'N': '10', 'O': '111', 'P': '0110', 'Q': '1101', 'R': '010',
    'S': '000', 'T': '1', 'U': '001', 'V': '0001', 'W': '011', 'X': '1001',
    'Y': '1011', 'Z': '1100',
    '1': '01111', '2': '00111', '3': '00011', '4': '00001', '5': '00000',
    '6': '10000', '7': '11000', '8': '11100', '9': '11110', '0': '11111',
    ' ': '/'
}

FREQ = 700
DOT_DURATION = 100
DASH_DURATION = 300
SYMBOL_SPACE = 0.1
CHAR_SPACE = 0.3
WORD_SPACE = 0.7


def text_to_morse(text):
    result = ''
    for char in text.upper():
        if char in MORSE_CODE_DICT:
            result += MORSE_CODE_DICT[char] + ' '
    return result.strip()


def play_morse(morse_code):
    for symbol in morse_code:
        if symbol == '0':
            winsound.Beep(FREQ, DOT_DURATION)
            time.sleep(SYMBOL_SPACE)
        elif symbol == '1':
            winsound.Beep(FREQ, DASH_DURATION)
            time.sleep(SYMBOL_SPACE)
        elif symbol == '/':
            time.sleep(WORD_SPACE)
        elif symbol == ' ':
            time.sleep(CHAR_SPACE)


class MorseChatApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("摩斯密码通信器")
        self.setGeometry(100, 100, 600, 400)

        self.my_port = None
        self.partner_ip = None
        self.partner_port = None
        self.client_socket = None

        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)

        self.input_line = QLineEdit()
        self.send_btn = QPushButton("发送")
        self.send_btn.clicked.connect(self.send_message)

        bottom_layout = QHBoxLayout()
        bottom_layout.addWidget(self.input_line)
        bottom_layout.addWidget(self.send_btn)

        layout.addWidget(QLabel("聊天记录："))
        layout.addWidget(self.chat_display)
        layout.addLayout(bottom_layout)

        self.setLayout(layout)

        self.show_settings_dialog()

    def show_settings_dialog(self):
        ip, ok = QInputDialog.getText(self, "输入对方 IP", "对方 IP 地址:")
        if ok:
            self.partner_ip = ip

        my_port, ok = QInputDialog.getInt(self, "你的监听端口", "输入你的端口号:", value=5000)
        if ok:
            self.my_port = my_port

        partner_port, ok = QInputDialog.getInt(self, "对方端口", "输入对方的监听端口:", value=5001)
        if ok:
            self.partner_port = partner_port

        threading.Thread(target=self.start_server, daemon=True).start()
        threading.Thread(target=self.start_client, daemon=True).start()

    def append_chat(self, text, prefix=""):
        self.chat_display.append(f"{prefix}{text}")

    def send_message(self):
        if not self.client_socket:
            QMessageBox.warning(self, "未连接", "还未连接到对方")
            return

        msg = self.input_line.text().strip()
        if not msg:
            return

        morse = text_to_morse(msg)
        self.client_socket.sendall(morse.encode())
        self.append_chat(msg, prefix="你：")
        self.input_line.clear()

    def start_server(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind(('0.0.0.0', self.my_port))
        server.listen(1)
        conn, addr = server.accept()
        print(f"[SERVER] 接收到连接：{addr}")

        while True:
            try:
                data = conn.recv(1024).decode()
                if data:
                    print(f"[SERVER] 收到摩斯码：{data}")
                    threading.Thread(target=play_morse, args=(data,), daemon=True).start()
                    self.append_chat(data, prefix="对方 (摩斯码)：")
            except:
                break

    def start_client(self):
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        while True:
            try:
                self.client_socket.connect((self.partner_ip, self.partner_port))
                print("[CLIENT] 已连接到对方")
                break
            except:
                print("[CLIENT] 等待对方上线...")
                time.sleep(2)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MorseChatApp()
    window.show()
    sys.exit(app.exec())
