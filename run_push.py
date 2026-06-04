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
    
    feishu_success = False
    email_success = False
    
    # 尝试推送飞书
    feishu_url = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
    for i in range(3):
        if send_feishu(feishu_url, full_title, content):
            feishu_success = True
            break
        print(f"飞书推送失败，第 {i+1} 次重试...")
        time.sleep(2)
    
    # 尝试发送邮件
    email_sender = "2770754682@qq.com"
    email_pwd = "hlcsedrvznxmdeee"
    email_receivers = ["2770754682@qq.com"]
    for i in range(3):
        if send_email(email_sender, email_pwd, email_receivers, full_title, content):
            email_success = True
            break
        print(f"邮件发送失败，第 {i+1} 次重试...")
        time.sleep(2)
    
    return feishu_success or email_success

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("使用方法: python run_push.py <报告标题>")
        sys.exit(1)
    
    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"
    
    if filepath.exists():
        print(f"找到报告文件: {filepath}")
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print("开始推送...")
        success = push_report(title, content)
        
        if success:
            print("推送完成!")
            sys.exit(0)
        else:
            print("推送失败!")
            sys.exit(1)
    else:
        print(f"文件不存在: {filepath}")
        sys.exit(1)
