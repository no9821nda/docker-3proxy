"""Exercise the same loopback-only configuration natively and in CI."""
import http.server
import os
import pathlib
import secrets
import socket
import struct
import subprocess as sp
import sys
import tempfile
import threading
import time


class Origin(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"proxy-ok")


def check_udp(password):
    with socket.create_connection(('127.0.0.1', 27005), timeout=5) as control, \
            socket.socket(type=socket.SOCK_DGRAM) as origin, socket.socket(type=socket.SOCK_DGRAM) as client:
        origin.bind(('127.0.0.1', 0))
        origin.settimeout(4)
        client.settimeout(4)
        control.sendall(bytes([5, 1, 2]))
        assert control.recv(2, socket.MSG_WAITALL) == bytes([5, 2])
        control.sendall(b'\x01\x06tester' + bytes([len(password)]) + password.encode())
        assert control.recv(2, socket.MSG_WAITALL) == bytes([1, 0])
        control.sendall(bytes([5, 3, 0, 1]) + bytes(6))
        reply = control.recv(10, socket.MSG_WAITALL)
        assert reply[:4] == bytes([5, 0, 0, 1])
        relay = (socket.inet_ntoa(reply[4:8]), int.from_bytes(reply[8:], 'big'))
        assert relay[0] == '127.0.0.1' and relay[1] > 0
        data = secrets.token_bytes(32)
        header = bytes([0, 0, 0, 1]) + socket.inet_aton('127.0.0.1') + struct.pack('!H', origin.getsockname()[1])
        client.sendto(header + data, relay)
        payload, address = origin.recvfrom(1024)
        assert payload == data
        origin.sendto(payload, address)
        assert client.recvfrom(1024) == (header + data, relay)


def check(image, cfg, password):
    if image:
        name = f"proxy-test-{secrets.token_hex(16)}"
        command = ["docker", "run", "--rm", "--name", name, "--read-only",
                   "--cap-drop=ALL", "--network=host", "-v", f"{cfg}:/etc/3proxy.cfg:ro", image]
    else:
        command = [os.environ["BINARY"], str(cfg)]
    with http.server.HTTPServer(("127.0.0.1", 0), Origin) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        proc = sp.Popen(command, stdout=sp.PIPE)
        try:
            time.sleep(2)
            check_udp(password)
            for auth, expected in [(password, True), ("wrong", False), (None, False), (password, True)]:
                args = ["curl", "-qsS", "--max-time", "5", "--noproxy", "",
                        "--socks5", "127.0.0.1:27005"]
                if auth:
                    args.extend(["--proxy-user", "tester:" + auth])
                result = sp.run(args + [f"http://127.0.0.1:{server.server_port}/"], stdout=sp.PIPE)
                if expected:
                    assert result.returncode == 0 and result.stdout == b"proxy-ok"
                else:
                    assert result.returncode == 97 and not result.stdout
        finally:
            server.shutdown()
            if image:
                sp.run(["docker", "stop", "-t", "8", name], check=True)
            else:
                proc.terminate()
            output = proc.communicate(timeout=10)[0]
        assert proc.returncode != 137 and b"tester" in output, output


image = sys.argv[1] if len(sys.argv) > 1 else None
if image:
    missing = sp.run(["docker", "run", "--rm", "--network=none", image], timeout=15)
    assert missing.returncode == 78
with tempfile.TemporaryDirectory() as tmp:
    cfg = pathlib.Path(tmp) / "test.cfg"
    password = secrets.token_hex(16)
    cfg.write_text(f"log\nusers tester:CL:{password}\nauth strong\nallow tester * * * CONNECT,UDPASSOC\nsocks -i127.0.0.1 -p27005\n")
    cfg.chmod(0o644)
    for _ in range(2):
        check(image, cfg, password)
