#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path
import requests
import time


def send_feishu(url, title, content):
    """
    发送飞书群消息
    """
    try:
        # 构建飞书交互式卡片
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
                        "content": content[:4000]  # 飞书限制内容长度
                    }
                ]
            }
        }
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            result = response.json()
            if result.get("code") == 0:
                print(f"✅ [飞书] 推送成功")
                return True
            else:
                print(f"❌ [飞书] 推送失败: {result}")
        else:
            print(f"❌ [飞书] HTTP错误: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ [飞书] 异常: {e}")
    return False


def send_email(sender, password, receivers, subject, content):
    """
    发送邮件
    """
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)
        
        # 纯文本版本
        text_part = MIMEText(content, "plain", "utf-8")
        msg.attach(text_part)
        
        # HTML版本（简单格式化）
        html_content = f'''
        <html>
        <body style="font-family: 'Microsoft YaHei', Arial, sans-serif; line-height: 1.6;">
            <div style="max-width: 800px; margin: 0 auto; padding: 20px;">
                {content.replace(chr(10), '<br>')}
            </div>
        </body>
        </html>
        '''
        html_part = MIMEText(html_content, "html", "utf-8")
        msg.attach(html_part)
        
        # 连接QQ邮箱SMTP服务器
        with smtplib.SMTP_SSL("smtp.qq.com", 465) as server:
            server.login(sender, password)
            server.sendmail(sender, receivers, msg.as_string())
        
        print(f"✅ [邮件] 推送成功")
        return True
    except Exception as e:
        print(f"❌ [邮件] 推送失败: {e}")
        return False


def push_report(title, content):
    """
    推送报告
    """
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    
    # 配置
    feishu_webhook = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
    email_sender = "2770754682@qq.com"
    email_password = "hlcsedrvznxmdeee"
    email_receivers = ["2770754682@qq.com"]
    
    # 发送飞书
    feishu_success = send_feishu(feishu_webhook, full_title, content)
    
    # 发送邮件
    email_success = send_email(email_sender, email_password, email_receivers, full_title, content)
    
    return feishu_success or email_success


def main():
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python run_push.py <报告标题>")
        print("示例: python run_push.py 早盘分析")
        sys.exit(1)
    
    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"
    
    if not filepath.exists():
        print(f"❌ 文件不存在: {filepath}")
        sys.exit(1)
    
    print(f"📖 读取报告: {filepath}")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print(f"🚀 开始推送报告...")
    max_retry = 3
    retry_count = 0
    
    while retry_count < max_retry:
        if push_report(title, content):
            print(f"🎉 报告推送成功！")
            return 0
        else:
            retry_count += 1
            if retry_count < max_retry:
                print(f"⏳ 推送失败，{retry_count}秒后重试... (第{retry_count}/{max_retry}次)")
                time.sleep(retry_count)
    
    print(f"❌ 推送失败，已重试{max_retry}次")
    return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
