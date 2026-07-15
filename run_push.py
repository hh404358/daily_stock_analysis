#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
import socket
import sys
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path

FEISHU_URL = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
EMAIL_SENDER = "2770754682@qq.com"
EMAIL_PWD = "hlcsedrvznxmdeee"
EMAIL_RECEIVERS = ["2770754682@qq.com"]
SMTP_HOST = "smtp.qq.com"
SMTP_PORT = 465


def send_feishu(url, title, content, max_retries=10):
    try:
        import requests
    except ImportError:
        print("[飞书] 未安装 requests 库，跳过飞书推送", flush=True)
        return False

    payload = {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {"tag": "plain_text", "content": title},
                "template": "blue"
            },
            "elements": [
                {"tag": "markdown", "content": content[:4000]}
            ]
        }
    }

    print(f"[飞书] 开始推送，目标: {url}", flush=True)
    for attempt in range(1, max_retries + 1):
        print(f"[飞书] 第 {attempt} 次尝试...", flush=True)
        try:
            resp = requests.post(url, json=payload, timeout=10)
            print(f"[飞书] HTTP {resp.status_code}", flush=True)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("code") == 0:
                    print(f"[飞书] 成功", flush=True)
                    return True
                else:
                    print(f"[飞书] 失败: {data}", flush=True)
            else:
                print(f"[飞书] 失败: HTTP {resp.status_code} {resp.text}", flush=True)
        except Exception as e:
            print(f"[飞书] 错误: {e}", flush=True)

        if attempt < max_retries:
            wait = min(2 ** attempt, 60)
            print(f"[飞书] 第 {attempt} 次失败，{wait} 秒后重试...", flush=True)
            time.sleep(wait)

    print(f"[飞书] 已达到最大重试次数 {max_retries}，推送失败", flush=True)
    return False


class SMTP_SSL_IPv4(smtplib.SMTP_SSL):
    """Force IPv4 to avoid EADDRNOTAVAIL in IPv6-only sandboxes."""

    def _get_socket(self, host, port, timeout):
        addrs = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        last_err = None
        for af, socktype, proto, canonname, sa in addrs:
            sock = socket.socket(af, socktype, proto)
            sock.settimeout(timeout)
            try:
                sock.connect(sa)
                return self.context.wrap_socket(sock, server_hostname=host)
            except OSError as e:
                last_err = e
                sock.close()
        raise last_err or OSError(f"Could not connect to {host}:{port} via IPv4")


def send_email(sender, pwd, receivers, subject, content, max_retries=5):
    print(f"[邮件] 开始推送，收件人: {receivers}", flush=True)
    for attempt in range(1, max_retries + 1):
        print(f"[邮件] 第 {attempt} 次尝试...", flush=True)
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = sender
            msg["To"] = ", ".join(receivers)
            html = f'<html><body style="font-family:Microsoft YaHei;"><div>{content.replace(chr(10), "<br>")}</div></body></html>'
            msg.attach(MIMEText(content, "plain", "utf-8"))
            msg.attach(MIMEText(html, "html", "utf-8"))
            with SMTP_SSL_IPv4(SMTP_HOST, SMTP_PORT, timeout=15) as s:
                s.login(sender, pwd)
                s.sendmail(sender, receivers, msg.as_string())
            print(f"[邮件] 成功", flush=True)
            return True
        except Exception as e:
            print(f"[邮件] 错误: {e}", flush=True)
            if attempt < max_retries:
                wait = min(2 ** attempt, 120)
                print(f"[邮件] 第 {attempt} 次失败，{wait} 秒后重试...", flush=True)
                time.sleep(wait)

    print(f"[邮件] 已达到最大重试次数 {max_retries}，推送失败", flush=True)
    return False


def push_report(title, content):
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    print(f"[推送] 标题: {full_title}", flush=True)
    feishu_ok = send_feishu(FEISHU_URL, full_title, content)
    email_ok = send_email(EMAIL_SENDER, EMAIL_PWD, EMAIL_RECEIVERS, full_title, content)
    if feishu_ok and email_ok:
        print("[推送] 飞书与邮件均成功", flush=True)
    elif feishu_ok:
        print("[推送] 飞书成功，邮件失败", flush=True)
    elif email_ok:
        print("[推送] 邮件成功，飞书失败", flush=True)
    else:
        print("[推送] 飞书与邮件均失败", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python run_push.py <title>", flush=True)
        sys.exit(1)

    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"
    print(f"[推送] 读取文件: {filepath}", flush=True)

    if filepath.exists():
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"[推送] 文件大小: {len(content)} 字符", flush=True)
        push_report(title, content)
    else:
        print(f"文件不存在: {filepath}", flush=True)
        sys.exit(1)
