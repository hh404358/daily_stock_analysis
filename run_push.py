#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path


def send_feishu(url, title, content):
    try:
        import requests
        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": "blue",
                },
                "elements": [{"tag": "markdown", "content": content[:4000]}],
            },
        }
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                print(f"[飞书] 成功", flush=True)
                return True
        print(f"[飞书] 失败: {resp.text}", flush=True)
    except Exception as e:
        print(f"[飞书] 错误: {e}", flush=True)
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
        with smtplib.SMTP_SSL("smtp.qq.com", 465, timeout=15) as s:
            s.login(sender, pwd)
            s.sendmail(sender, receivers, msg.as_string())
        print(f"[邮件] 成功", flush=True)
        return True
    except Exception as e:
        print(f"[邮件] 错误: {e}", flush=True)
        return False


def push_report(title, content):
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    feishu_url = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
    ok_fs = send_feishu(feishu_url, full_title, content)
    ok_mail = send_email(
        "2770754682@qq.com",
        "hlcsedrvznxmdeee",
        ["2770754682@qq.com"],
        full_title,
        content,
    )
    return ok_fs, ok_mail


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("用法: python run_push.py <标题>")
        sys.exit(1)

    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"

    if not filepath.exists():
        print(f"文件不存在: {filepath}")
        sys.exit(1)

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Retry until both channels succeed (keep trying on failure)
    attempt = 0
    while True:
        attempt += 1
        print(f"\n===== 第 {attempt} 次推送尝试 =====", flush=True)
        ok_fs, ok_mail = push_report(title, content)
        if ok_fs and ok_mail:
            print("===== 飞书与邮件均推送成功 =====", flush=True)
            break
        if ok_fs:
            print("飞书已成功，邮件失败，继续重试邮件...", flush=True)
        if ok_mail:
            print("邮件已成功，飞书失败，继续重试飞书...", flush=True)
        print("将在 5 秒后重试...", flush=True)
        time.sleep(5)
