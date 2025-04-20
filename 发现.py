import socket
import threading
import time

BROADCAST_IP = '255.255.255.255'
PORT = 9999
BROADCAST_INTERVAL = 2  # 秒
TIMEOUT_SECONDS = 5  # 用户超时判定

# 在线用户列表 { ip: last_seen_timestamp }
online_users = {}
lock = threading.Lock()


# 获取本机 IP 地址
def get_local_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('8.8.8.8', 80))
            ip = s.getsockname()[0]
        except Exception:
            ip = '127.0.0.1'
    return ip


LOCAL_IP = get_local_ip()


# 广播线程
def broadcast():
    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    message = LOCAL_IP
    while True:
        sender.sendto(message.encode(), (BROADCAST_IP, PORT))
        time.sleep(BROADCAST_INTERVAL)


# 接收线程
def receive():
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    receiver.bind(('', PORT))
    while True:
        data, addr = receiver.recvfrom(1024)
        sender_ip = data.decode()
        if sender_ip != LOCAL_IP:
            with lock:
                online_users[sender_ip] = time.time()


# 清理超时用户线程
def cleanup_users():
    while True:
        now = time.time()
        with lock:
            expired = [ip for ip, last_seen in online_users.items() if now - last_seen > TIMEOUT_SECONDS]
            for ip in expired:
                print(f"[离线] {ip} 超过 {TIMEOUT_SECONDS}s 未响应，移除")
                del online_users[ip]
        time.sleep(1)


# 打印在线用户列表线程
def display_users():
    while True:
        with lock:
            print(f"\n[在线用户列表]（共 {len(online_users)} 个）：")
            for ip, last_seen in online_users.items():
                seconds_ago = time.time() - last_seen
                print(f" - {ip} (最后活动 {seconds_ago:.1f}s 前)")
        time.sleep(3)


# 主程序
if __name__ == '__main__':
    print(f"本机 IP: {LOCAL_IP}，开始广播和监听")
    threading.Thread(target=broadcast, daemon=True).start()
    threading.Thread(target=receive, daemon=True).start()
    threading.Thread(target=cleanup_users, daemon=True).start()
    display_users()  # 主线程打印在线用户
