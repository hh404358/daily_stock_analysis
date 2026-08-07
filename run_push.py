#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
import socket
import ssl
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path

PROXY_HOST = "127.0.0.1"
PROXY_PORT = 18080

def patched_getreply(self):
    resp = []
    code = 0
    while True:
        line = self.file.readline(256)
        if not line:
            break
        if isinstance(line, bytes):
            decoded = line.decode()
        else:
            decoded = line
        if not resp:
            code = int(decoded[:3])
        separator = decoded[3] if len(decoded) > 3 else ' '
        if separator == '-':
            resp.append(decoded[4:].strip(' \t\r\n'))
            continue
        else:
            resp.append(decoded[4:].strip(' \t\r\n'))
            break
    msg = ''.join(resp)
    return code, msg

smtplib.SMTP.getreply = patched_getreply

def create_proxy_smtp_connection(host, port):
    raw_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    raw_sock.settimeout(15)
    raw_sock.connect((PROXY_HOST, PROXY_PORT))
    req = f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n\r\n"
    raw_sock.sendall(req.encode())
    response = b""
    while b"\r\n\r\n" not in response:
        chunk = raw_sock.recv(4096)
        if not chunk:
            raise ConnectionError("Proxy connection closed")
        response += chunk
    if b"200" not in response:
        raise ConnectionError(f"Proxy tunnel failed: {response.decode()}")
    ctx = ssl.create_default_context()
    ssl_sock = ctx.wrap_socket(raw_sock, server_hostname=host)
    server = smtplib.SMTP()
    server.sock = ssl_sock
    server.file = ssl_sock.makefile('r', newline='\r\n')
    code, _ = server.getreply()
    if code != 220:
        raise ConnectionError(f"SMTP greeting failed: {code}")
    server.send(b'EHLO localhost\r\n')
    code, _ = server.getreply()
    if code != 250:
        raise ConnectionError(f"EHLO failed: {code}")
    server.does_esmtp = True
    server.helo_resp = 'localhost'
    server.ses_ehlo = True
    return server

def smtp_login(server, user, pwd):
    server.send(b'AUTH LOGIN\r\n')
    code, _ = server.getreply()
    if code != 334:
        raise smtplib.SMTPAuthenticationError(code, "AUTH LOGIN failed")
    user_b64 = base64.b64encode(user.encode()).decode()
    server.send(f'{user_b64}\r\n'.encode())
    code, _ = server.getreply()
    if code != 334:
        raise smtplib.SMTPAuthenticationError(code, "Username rejected")
    pass_b64 = base64.b64encode(pwd.encode()).decode()
    server.send(f'{pass_b64}\r\n'.encode())
    code, msg = server.getreply()
    if code != 235:
        raise smtplib.SMTPAuthenticationError(code, msg)
    server.ses_auth = True

def send_feishu(url, title, content):
    try:
        import requests
        payload = {"msg_type": "interactive", "card": {"header": {"title": {"tag": "plain_text", "content": title}, "template": "blue"}, "elements": [{"tag": "markdown", "content": content[:4000]}]}}
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                print("[飞书] 成功")
                return True
        print(f"[飞书] 失败: {resp.text}")
    except Exception as e:
        print(f"[飞书] 错误: {e}")
    return False

def send_email(sender, pwd, receivers, subject, content):
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)
        html = f'<html><body style="font-family:Microsoft YaHei;"><div>{content.replace(chr(10), "<br>")}</div></body></html>'
        msg.attach(MIMEText(content, "plain", "utf-8"))
        msg.attach(MIMEText(html, "html", "utf-8"))
        server = create_proxy_smtp_connection("smtp.qq.com", 465)
        smtp_login(server, sender, pwd)
        server.sendmail(sender, receivers, msg.as_string())
        server.quit()
        print("[邮件] 成功")
        return True
    except Exception as e:
        print(f"[邮件] 错误: {e}")
        return False

def push_report(title, content):
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    feishu_url = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
    feishu_ok = send_feishu(feishu_url, full_title, content)
    email_ok = send_email("2770754682@qq.com", "hlcsedrvznxmdeee", ["2770754682@qq.com"], full_title, content)
    return feishu_ok, email_ok

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        sys.exit(1)
    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"
    if filepath.exists():
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        push_report(title, content)
    else:
        print(f"文件不存在: {filepath}")