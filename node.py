import socket, sys, time

PRIMARY = (sys.argv[1], int(sys.argv[2]))
BACKUP = (sys.argv[3], int(sys.argv[4]))
K_FAIL = 3      # missed acks in a row before the primary is called dead
M_REJOIN = 3    # good probes in a row before it is trusted again

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def ping(addr, tag):
    """Send one message, wait up to 0.8 s for its ack."""
    try:
        s.sendto(tag.encode(), addr)
        end = time.time() + 0.8
        while time.time() < end:
            s.settimeout(max(end - time.time(), 0.01))
            data, _ = s.recvfrom(1024)
            if data.decode() == "ACK " + tag:
                return True
    except (socket.timeout, ConnectionResetError, OSError):
        pass
    return False


seq = miss = good = delivered = 0
down = False
first_miss = None
print(f"primary {PRIMARY}, backup {BACKUP}. Ctrl+C to stop.\n")
try:
    while True:
        seq += 1
        t = time.strftime("%H:%M:%S")
        if not down:
            if ping(PRIMARY, f"MSG{seq}"):
                miss = 0
                delivered += 1
                print(f"{t}  msg {seq}: delivered via PRIMARY")
            else:
                miss += 1
                if miss == 1:
                    first_miss = time.time()
                print(f"{t}  msg {seq}: NO ACK from primary (missed {miss} in a row)")
                if miss >= K_FAIL:
                    down, good = True, 0
                    print(f"{t}  *** primary DOWN after {K_FAIL} missed acks "
                          f"({time.time() - first_miss:.1f} s) -> switching to backup ***")
        else:
            if ping(BACKUP, f"MSG{seq}"):
                delivered += 1
                print(f"{t}  msg {seq}: delivered via BACKUP")
            else:
                print(f"{t}  msg {seq}: LOST (backup also not answering)")
            if ping(PRIMARY, f"PROBE{seq}"):
                good += 1
                if good >= M_REJOIN:
                    down, miss = False, 0
                    print(f"{t}  *** primary trusted again after {M_REJOIN} good probes ***")
            else:
                good = 0
        time.sleep(1)
except KeyboardInterrupt:
    print(f"\nsent {seq}, delivered {delivered}, ratio {delivered / seq:.3f}")
