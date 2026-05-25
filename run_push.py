#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path
import time


def send_feishu(url, title, content):
    try:
        import requests
        payload = {"msg_type": "interactive", "card": {"header": {"title": {"tag": "plain_text", "content": title}, "template": "blue"}, "elements": [{"tag": "markdown", "content": content[:4000]}]}}
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                print(f"[飞书] 成功")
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
        with smtplib.SMTP_SSL("smtp.qq.com", 465) as s:
            s.login(sender, pwd)
            s.sendmail(sender, receivers, msg.as_string())
        print(f"[邮件] 成功")
        return True
    except Exception as e:
        print(f"[邮件] 错误: {e}")
        return False


def push_report(title, content):
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    
    feishu_url = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
    email_sender = "2770754682@qq.com"
    email_pwd = "hlcsedrvznxmdeee"
    email_receivers = ["2770754682@qq.com"]
    
    feishu_success = False
    email_success = False
    retry_count = 0
    max_retries = 3
    
    while (not feishu_success or not email_success) and retry_count < max_retries:
        if not feishu_success:
            feishu_success = send_feishu(feishu_url, full_title, content)
        if not email_success:
            email_success = send_email(email_sender, email_pwd, email_receivers, full_title, content)
        
        if not feishu_success or not email_success:
            retry_count += 1
            print(f"推送失败，第{retry_count}次重试...")
            time.sleep(2)
    
    if feishu_success and email_success:
        print("所有推送成功！")
    else:
        print("部分推送失败，请检查！")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("请传入标题参数，例如：python run_push.py \"早盘分析\"")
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
