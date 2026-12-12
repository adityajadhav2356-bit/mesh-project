import socket, sys, time

port = int(sys.argv[1]) if len(sys.argv) > 1 else 5001
name = sys.argv[2] if len(sys.argv) > 2 else "booth"

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("0.0.0.0", port))
print(f"{name} listening on port {port}. Ctrl+C to stop.")
count = 0
while True:
    try:
        data, addr = s.recvfrom(1024)
        count += 1
        print(f"{time.strftime('%H:%M:%S')} {name} got {data.decode()} from {addr[0]} (total {count})")
        s.sendto(b"ACK " + data, addr)
    except ConnectionResetError:
        pass
