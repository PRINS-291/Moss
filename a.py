import winsound
import time

# 摩斯密码表：0 = 点，1 = 横线
MORSE_CODE_DICT = {
    'A': '01', 'B': '1000', 'C': '1010',
    'D': '100', 'E': '0', 'F': '0010',
    'G': '110', 'H': '0000', 'I': '00',
    'J': '0111', 'K': '101', 'L': '0100',
    'M': '11', 'N': '10', 'O': '111',
    'P': '0110', 'Q': '1101', 'R': '010',
    'S': '000', 'T': '1', 'U': '001',
    'V': '0001', 'W': '011', 'X': '1001',
    'Y': '1011', 'Z': '1100',
    '1': '01111', '2': '00111', '3': '00011',
    '4': '00001', '5': '00000', '6': '10000',
    '7': '11000', '8': '11100', '9': '11110',
    '0': '11111',
    ' ': '/'  # 单词间空格
}

# 声音参数
FREQ = 800  # beep 频率（Hz）
DOT_DURATION = 100  # 点的时长（毫秒）
DASH_DURATION = 300  # 横线的时长（毫秒）
SYMBOL_SPACE = 0.1  # 每个符号之间间隔
CHAR_SPACE = 0.3  # 每个字符之间间隔
WORD_SPACE = 0.7  # 每个单词之间间隔


# 播放一个摩斯码符号
def play_morse(symbol):
    if symbol == '0':  # 点
        winsound.Beep(FREQ, DOT_DURATION)
        time.sleep(SYMBOL_SPACE)
    elif symbol == '1':  # 横线
        winsound.Beep(FREQ, DASH_DURATION)
        time.sleep(SYMBOL_SPACE)
    elif symbol == '/':  # 单词间停顿
        time.sleep(WORD_SPACE)


# 将文本转为摩斯码
def text_to_morse(text):
    morse_code = ''
    for char in text.upper():
        if char in MORSE_CODE_DICT:
            morse_code += MORSE_CODE_DICT[char] + ' '
    return morse_code.strip()


# 主程序
def main():
    message = input("请输入英文消息：")
    morse = text_to_morse(message)
    print("摩斯码（0=点，1=横）:", morse)

    for symbol in morse:
        if symbol in ['0', '1', '/']:
            play_morse(symbol)
        elif symbol == ' ':
            time.sleep(CHAR_SPACE)


if __name__ == '__main__':
    main()
