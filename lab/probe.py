"""Local-only TCP and UDP probes, plus a DNS and HTTPS tunnel check."""
import json, os, pathlib, secrets, socket, statistics, struct, subprocess as sp, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

image = sys.argv[1]
loop = '127.0.0.1'
proxy = (loop, 27005)
pw = secrets.token_hex(16)
cmd = lambda *a: sp.check_output(a, text=True).strip()
now = time.perf_counter


def receive(s, n):
    b = s.recv(n, socket.MSG_WAITALL)
    assert len(b) == n, b
    return b


def connect(op, port=0):
    s = socket.create_connection(proxy, 5)
    s.sendall(bytes([5,1,2]))
    assert receive(s,2) == bytes([5,2])
    s.sendall(b'\x01\x04test' + bytes([len(pw)]) + pw.encode())
    assert receive(s,2) == bytes([1,0])
    s.sendall(bytes([5,op,0,1])+socket.inet_aton(loop if port else '0.0.0.0')+struct.pack('!H',port))
    r = receive(s,10)
    assert r[:4] == bytes([5,0,0,1]), r
    return s,(socket.inet_ntoa(r[4:8]),int.from_bytes(r[8:],'big'))


def echo(sock, n, udp):
    for _ in range(n):
        if udp:
            data, addr = sock.recvfrom(2048)
            sock.sendto(data, addr)
        else:
            conn,_ = sock.accept()
            with conn:
                conn.settimeout(4)
                conn.sendall(receive(conn,1024))


def bench(udp):
    n = 300 if udp else 100
    payload = os.urandom(1024)
    with socket.socket(type=socket.SOCK_DGRAM if udp else socket.SOCK_STREAM) as origin, ThreadPoolExecutor(1) as pool:
        origin.bind((loop,0))
        origin.settimeout(6)
        port = origin.getsockname()[1]
        if not udp:
            origin.listen()
        worker = pool.submit(echo,origin,n,udp)
        if udp:
            ctl, relay = connect(3)
            assert relay[0] == loop and relay[1] > 0
            d = socket.socket(type=socket.SOCK_DGRAM)
            d.settimeout(3)
            packet = bytes([0,0,0,1])+socket.inet_aton(loop)+struct.pack('!H',port)+payload
        samples = []
        for _ in range(n):
            t = now()
            if udp:
                d.sendto(packet,relay)
                assert d.recv(2048) == packet
            else:
                with connect(1,port)[0] as c:
                    c.sendall(payload)
                    assert receive(c,1024) == payload
            samples.append((now()-t)*1000)
        if udp:
            d.close()
            ctl.close()
        worker.result()
        return round(statistics.median(samples),4)


with tempfile.TemporaryDirectory() as tmp:
    cfg = pathlib.Path(tmp)/'config'
    cfg.write_text(f'log\nusers test:CL:{pw}\nauth strong\nallow test * * * CONNECT,UDPASSOC\nsocks -i127.0.0.1 -p27005\n')
    cfg.chmod(0o644)
    t = now()
    cid = cmd('docker','run','--rm','-d','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges:true','--network=host','-v',f'{cfg}:/etc/3proxy.cfg:ro',image)
    try:
        for _ in range(100):
            try:
                socket.create_connection(proxy,1).close()
                break
            except OSError:
                time.sleep(.02)
        start = round((now()-t)*1000)
        pid = cmd('docker','inspect','-f','{{.State.Pid}}',cid)
        time.sleep(1)
        rss = int(next(l for l in pathlib.Path('/proc/'+pid+'/status').read_text().splitlines() if l.startswith('VmRSS')).split()[1])
        tcp = statistics.median(bench(False) for _ in range(3))
        udp = statistics.median(bench(True) for _ in range(3))
        web = sp.run(['curl','-qsS','--max-time','10','--retry','1','--noproxy','','--socks5-hostname','127.0.0.1:27005','-K','-','-o','/dev/null','-w','%{http_code}','https://example.com'],input=f'proxy-user = "test:{pw}"\n',text=True,capture_output=True)
        print('PROBE',image,dict(start_ms=start,rss_kib=rss,tcp_ms=tcp,udp_ms=udp,https=web.stdout,rc=web.returncode))
        assert web.returncode == 0 and web.stdout=='200'
    finally:
        sp.run(['docker','stop','-t','5',cid],check=True)
