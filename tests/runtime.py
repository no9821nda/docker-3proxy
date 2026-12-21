"""Exercise the same loopback-only configuration natively and in CI."""
import http.server
import os
import pathlib
import secrets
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
    cfg.write_text(f"log\nusers tester:CL:{password}\nauth strong\nallow tester\nsocks -i127.0.0.1 -p27005\n")
    cfg.chmod(0o644)
    for _ in range(2):
        check(image, cfg, password)
