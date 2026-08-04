#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path

def send_feishu(url, title, content, max_retries=50):
    retry_count = 0
    while retry_count < max_retries:
        try:
            import requests
            payload = {"msg_type": "interactive", "card": {"header": {"title": {"tag": "plain_text", "content": title}, "template": "blue"}, "elements": [{"tag": "markdown", "content": content[:4000]}]}}
            resp = requests.post(url, json=payload, timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("code") == 0:
                    print(f"[飞书] 成功 (第{retry_count+1}次尝试)")
                    return True
            print(f"[飞书] 第{retry_count+1}次失败: {resp.text}")
        except Exception as e:
            print(f"[飞书] 第{retry_count+1}次错误: {e}")
        retry_count += 1
        if retry_count < max_retries:
            time.sleep(5)
    print(f"[飞书] 达到最大重试次数{max_retries}，推送失败")
    return False

def send_email(sender, pwd, receivers, subject, content, max_retries=50):
    retry_count = 0
    while retry_count < max_retries:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject; msg["From"] = sender; msg["To"] = ", ".join(receivers)
            html = f'<html><body style="font-family:Microsoft YaHei;"><div>{content.replace(chr(10), "<br>")}</div></body></html>'
            msg.attach(MIMEText(content, "plain", "utf-8"))
            msg.attach(MIMEText(html, "html", "utf-8"))
            with smtplib.SMTP_SSL("smtp.qq.com", 465, timeout=15) as s:
                s.login(sender, pwd)
                s.sendmail(sender, receivers, msg.as_string())
            print(f"[邮件] 成功 (第{retry_count+1}次尝试)")
            return True
        except Exception as e:
            print(f"[邮件] 第{retry_count+1}次错误: {e}")
        retry_count += 1
        if retry_count < max_retries:
            time.sleep(5)
    print(f"[邮件] 达到最大重试次数{max_retries}，推送失败")
    return False

def push_report(title, content):
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    
    # 飞书推送（必须成功）
    feishu_ok = False
    while not feishu_ok:
        feishu_ok = send_feishu("https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae", full_title, content, max_retries=100)
        if not feishu_ok:
            print("[飞书] 全部重试失败，10秒后从头开始...")
            time.sleep(10)
    
    # 邮件推送（必须成功）
    email_ok = False
    while not email_ok:
        email_ok = send_email("2770754682@qq.com", "hlcsedrvznxmdeee", ["2770754682@qq.com"], full_title, content, max_retries=100)
        if not email_ok:
            print("[邮件] 全部重试失败，10秒后从头开始...")
            time.sleep(10)
    
    print("=== 全部推送成功 ===")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2: sys.exit(1)
    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"
    if filepath.exists():
        with open(filepath, 'r', encoding='utf-8') as f: content = f.read()
        push_report(title, content)
    else:
        print(f"文件不存在: {filepath}")
