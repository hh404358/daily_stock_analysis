#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
午盘总结推送脚本
支持飞书 Webhook 和邮件推送
"""
import sys
import os
from datetime import datetime
from pathlib import Path

def send_feishu_webhook(url: str, title: str, content: str) -> bool:
    """
    发送飞书 Webhook 消息
    
    Args:
        url: 飞书 Webhook URL
        title: 消息标题
        content: 消息内容
        
    Returns:
        bool: 是否发送成功
    """
    try:
        import requests
        
        # 使用飞书交互卡片格式
        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": title
                    },
                    "template": "blue"
                },
                "elements": [
                    {
                        "tag": "markdown",
                        "content": content[:4000]  # 飞书限制4000字符
                    }
                ]
            }
        }
        
        resp = requests.post(url, json=payload, timeout=10, verify=True)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                print("[飞书] 发送成功")
                return True
            else:
                print(f"[飞书] 发送失败: {data}")
        else:
            print(f"[飞书] HTTP错误: {resp.status_code}")
    except Exception as e:
        print(f"[飞书] 发送错误: {e}")
        import traceback
        traceback.print_exc()
    
    return False

def push_report(title: str, content: str):
    """
    推送报告到飞书和邮件
    
    Args:
        title: 报告标题
        content: 报告内容
    """
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    
    # 飞书 Webhook 推送
    feishu_url = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
    send_feishu_webhook(feishu_url, full_title, content)
    
    # 邮件推送（在 sandbox 环境中可能无法使用）
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        sender_email = "2770754682@qq.com"
        sender_password = "hlcsedrvznxmdeee"
        receiver_email = "2770754682@qq.com"
        
        msg = MIMEMultipart("alternative")
        msg["Subject"] = full_title
        msg["From"] = sender_email
        msg["To"] = receiver_email
        
        # 纯文本版本
        msg.attach(MIMEText(content, "plain", "utf-8"))
        
        # HTML版本
        html_content = f'<html><body style="font-family:Microsoft YaHei;line-height:1.6;"><div style="white-space:pre-wrap;">{content}</div></body></html>'
        msg.attach(MIMEText(html_content, "html", "utf-8"))
        
        # 发送邮件
        with smtplib.SMTP_SSL("smtp.qq.com", 465) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, [receiver_email], msg.as_string())
        
        print("[邮件] 发送成功")
    except Exception as e:
        print(f"[邮件] 发送失败: {e}")
        print("[邮件] 提示: sandbox 环境可能无法连接外部 SMTP 服务器")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使用方法: python run_push.py <报告标题>")
        sys.exit(1)
    
    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"
    
    if not filepath.exists():
        print(f"错误: 文件不存在 {filepath}")
        sys.exit(1)
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print(f"开始推送: {title}")
    print(f"文件路径: {filepath}")
    print(f"内容长度: {len(content)} 字符")
    
    push_report(title, content)
    print("推送完成")