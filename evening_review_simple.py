#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘脚本 - 简化版
直接使用akshare获取数据，避免复杂依赖
"""
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)

# Self-selected stocks list
STOCK_LIST = [
    ('600519', '贵州茅台'),
    ('300750', '宁德时代'),
    ('002594', '比亚迪'),
    ('000601', '力帆科技'),
    ('600666', '瑞芯微'),
    ('601857', '中国石油'),
    ('601015', '陕西黑猫'),
    ('600815', '厦工股份'),
    ('002490', '山东墨龙'),
    ('600095', '哈高科'),
    ('002840', '华统股份'),
    ('000735', '罗牛山'),
    ('300059', '东方财富'),
    ('600313', '农发种业'),
    ('600900', '长江电力'),
    ('601868', '能建股份'),
    ('002015', '霞客环保'),
]

# Notification config
FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
EMAIL_SENDER = "2770754682@qq.com"
EMAIL_PASSWORD = "hlcsedrvznxmdeee"
EMAIL_RECEIVER = "2770754682@qq.com"


def get_main_indices() -> List[Dict[str, Any]]:
    """获取主要指数数据"""
    logger.info("获取主要指数数据...")
    indices = []
    try:
        import akshare as ak

        # Get index quotes
        df = ak.stock_zh_index_spot_sina()
        if df is not None and not df.empty:
            # Filter main indices
            main_codes = ['sh000001', 'sz399001', 'sz399006', 'sh000688']
            main_names = ['上证指数', '深证成指', '创业板指', '科创50']

            for code, name in zip(main_codes, main_names):
                row = df[df['代码'] == code]
                if not row.empty:
                    row = row.iloc[0]
                    indices.append({
                        'code': code,
                        'name': name,
                        'current': float(row.get('最新价', 0)),
                        'change_pct': float(row.get('涨跌幅', 0)),
                        'change': float(row.get('涨跌额', 0)),
                        'open': float(row.get('今开', 0)),
                        'high': float(row.get('最高', 0)),
                        'low': float(row.get('最低', 0)),
                        'volume': float(row.get('成交量', 0)),
                        'amount': float(row.get('成交额', 0)),
                    })
                    logger.info(f"  {name}: {indices[-1]['current']:.2f} ({indices[-1]['change_pct']:+.2f}%)")
    except Exception as e:
        logger.error(f"获取指数数据失败: {e}")
    return indices


def get_market_stats() -> Dict[str, Any]:
    """获取市场涨跌统计"""
    logger.info("获取市场涨跌统计...")
    stats = {
        'up_count': 0,
        'down_count': 0,
        'flat_count': 0,
        'limit_up_count': 0,
        'limit_down_count': 0,
        'total_amount': 0.0,
    }
    try:
        import akshare as ak

        # Get all A-share quotes
        df = ak.stock_zh_a_spot_em()
        if df is not None and not df.empty:
            # Calculate stats
            change_col = '涨跌幅'
            df[change_col] = df[change_col].astype(float)

            stats['up_count'] = len(df[df[change_col] > 0])
            stats['down_count'] = len(df[df[change_col] < 0])
            stats['flat_count'] = len(df[df[change_col] == 0])
            stats['limit_up_count'] = len(df[df[change_col] >= 9.9])
            stats['limit_down_count'] = len(df[df[change_col] <= -9.9])

            # Total amount
            if '成交额' in df.columns:
                stats['total_amount'] = df['成交额'].astype(float).sum() / 1e8

            logger.info(f"涨:{stats['up_count']} 跌:{stats['down_count']} "
                       f"涨停:{stats['limit_up_count']} 跌停:{stats['limit_down_count']} "
                       f"成交额:{stats['total_amount']:.0f}亿")
    except Exception as e:
        logger.error(f"获取市场统计失败: {e}")
    return stats


def get_sector_rankings() -> tuple:
    """获取板块涨跌榜"""
    logger.info("获取板块涨跌榜...")
    top_sectors = []
    bottom_sectors = []
    try:
        import akshare as ak

        # Get sector rankings
        df = ak.stock_board_industry_name_em()
        if df is not None and not df.empty:
            change_col = '涨跌幅'
            df[change_col] = df[change_col].astype(float)
            df = df.dropna(subset=[change_col])

            # Top 5
            top = df.nlargest(5, change_col)
            for _, row in top.iterrows():
                top_sectors.append({
                    'name': row['板块名称'],
                    'change_pct': float(row[change_col]),
                })

            # Bottom 5
            bottom = df.nsmallest(5, change_col)
            for _, row in bottom.iterrows():
                bottom_sectors.append({
                    'name': row['板块名称'],
                    'change_pct': float(row[change_col]),
                })

            logger.info(f"领涨板块: {[s['name'] for s in top_sectors]}")
            logger.info(f"领跌板块: {[s['name'] for s in bottom_sectors]}")
    except Exception as e:
        logger.error(f"获取板块排行失败: {e}")
    return top_sectors, bottom_sectors


def get_limit_up_stocks() -> List[Dict[str, Any]]:
    """获取涨停个股数据"""
    logger.info("获取涨停个股数据...")
    limit_ups = []
    try:
        import akshare as ak

        df = ak.stock_zh_a_spot_em()
        if df is not None and not df.empty:
            # Filter limit-up stocks (涨跌幅 >= 9.9%)
            df['涨跌幅'] = df['涨跌幅'].astype(float)
            limit_up_df = df[df['涨跌幅'] >= 9.9].copy()

            for _, row in limit_up_df.iterrows():
                limit_ups.append({
                    'code': row['代码'],
                    'name': row['名称'],
                    'change_pct': float(row['涨跌幅']),
                    'amount': float(row.get('成交额', 0)),
                })

            logger.info(f"涨停家数: {len(limit_ups)}")
            return limit_ups[:20]  # Top 20
    except Exception as e:
        logger.error(f"获取涨停个股失败: {e}")
    return limit_ups


def get_stock_quotes(stock_list: List[tuple]) -> List[Dict[str, Any]]:
    """获取自选股实时行情"""
    logger.info(f"获取 {len(stock_list)} 只自选股行情...")
    quotes = []
    try:
        import akshare as ak

        # Get all quotes once
        df = ak.stock_zh_a_spot_em()
        if df is not None and not df.empty:
            for code, name in stock_list:
                row = df[df['代码'] == code]
                if not row.empty:
                    row = row.iloc[0]
                    quote = {
                        'code': code,
                        'name': row['名称'],
                        'price': float(row.get('最新价', 0)),
                        'change_pct': float(row.get('涨跌幅', 0)),
                        'change_amount': float(row.get('涨跌额', 0)),
                        'volume': float(row.get('成交量', 0)),
                        'amount': float(row.get('成交额', 0)),
                        'volume_ratio': float(row.get('量比', 0)) if '量比' in row else 0,
                        'turnover_rate': float(row.get('换手率', 0)) if '换手率' in row else 0,
                        'pe_ratio': float(row.get('市盈率-动态', 0)) if '市盈率-动态' in row else 0,
                        'pb_ratio': float(row.get('市净率', 0)) if '市净率' in row else 0,
                        'total_mv': float(row.get('总市值', 0)) if '总市值' in row else 0,
                    }
                    quotes.append(quote)
                    logger.info(f"  {code} {quote['name']}: {quote['price']:.2f} ({quote['change_pct']:+.2f}%)")
    except Exception as e:
        logger.error(f"获取自选股行情失败: {e}")
    return quotes


def build_report(
    indices: List[Dict],
    stats: Dict,
    top_sectors: List[Dict],
    bottom_sectors: List[Dict],
    limit_ups: List[Dict],
    stock_quotes: List[Dict]
) -> str:
    """构建报告内容"""
    today = datetime.now().strftime('%Y-%m-%d')
    lines = []

    # Title
    lines.append(f"# A股晚间复盘 ({today})")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Part 1: Main Indices
    lines.append("## 一、主要指数复盘")
    lines.append("")
    if indices:
        lines.append("| 指数 | 最新点位 | 涨跌幅 | 成交额(亿) |")
        lines.append("|------|----------|--------|-----------|")
        for idx in indices:
            arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
            amount_str = f"{idx['amount'] / 1e8:.0f}" if idx.get('amount') else "N/A"
            lines.append(f"| {idx['name']} | {idx['current']:.2f} | {arrow} {idx['change_pct']:+.2f}% | {amount_str} |")
    else:
        lines.append("> 指数数据获取失败")
    lines.append("")

    # Part 2: Market Stats
    lines.append("## 二、量能与涨跌统计")
    lines.append("")
    if stats and stats['up_count'] > 0:
        lines.append(f"> 📈 上涨 **{stats['up_count']}** 家 / 下跌 **{stats['down_count']}** 家 / "
                    f"平盘 **{stats['flat_count']}** 家")
        lines.append(f"> 🔥 涨停 **{stats['limit_up_count']}** 家 / 跌停 **{stats['limit_down_count']}** 家")
        lines.append(f"> 💰 两市成交额 **{stats['total_amount']:.0f}** 亿元")
    else:
        lines.append("> 市场统计数据获取失败")
    lines.append("")

    # Part 3: Sector Rankings
    lines.append("## 三、板块表现")
    lines.append("")
    if top_sectors:
        top_str = " | ".join([f"**{s['name']}**({s['change_pct']:+.2f}%)" for s in top_sectors])
        lines.append(f"> 🔥 领涨板块: {top_str}")
    if bottom_sectors:
        bot_str = " | ".join([f"**{s['name']}**({s['change_pct']:+.2f}%)" for s in bottom_sectors])
        lines.append(f"> 💧 领跌板块: {bot_str}")
    lines.append("")

    # Part 4: Limit-up Analysis
    lines.append("## 四、涨停个股分析")
    lines.append("")
    if limit_ups:
        lines.append(f"> 今日涨停 **{len(limit_ups)}** 家")
        lines.append("")
        lines.append("| 代码 | 名称 | 涨跌幅 | 成交额(万) |")
        lines.append("|------|------|--------|-----------|")
        for stock in limit_ups[:10]:
            amount_wan = stock.get('amount', 0) / 10000
            lines.append(f"| {stock['code']} | {stock['name']} | {stock['change_pct']:.2f}% | {amount_wan:.0f} |")
    else:
        lines.append("> 涨停数据获取失败")
    lines.append("")

    # Part 5: Self-selected Stocks
    lines.append("## 五、自选股复盘")
    lines.append("")
    if stock_quotes:
        lines.append("| 代码 | 名称 | 最新价 | 涨跌幅 | 量比 | 换手率 | PE | PB | 总市值(亿) |")
        lines.append("|------|------|--------|--------|------|--------|----|----|-----------|")
        for q in stock_quotes:
            arrow = "🔴" if q['change_pct'] < 0 else "🟢" if q['change_pct'] > 0 else "⚪"
            mv_yi = q.get('total_mv', 0) / 1e8 if q.get('total_mv') else 0
            pe_str = f"{q['pe_ratio']:.1f}" if q.get('pe_ratio') else "N/A"
            pb_str = f"{q['pb_ratio']:.1f}" if q.get('pb_ratio') else "N/A"
            vr_str = f"{q['volume_ratio']:.2f}" if q.get('volume_ratio') else "N/A"
            tr_str = f"{q['turnover_rate']:.2f}%" if q.get('turnover_rate') else "N/A"
            lines.append(f"| {q['code']} | {q['name']} | {q['price']:.2f} | {arrow} {q['change_pct']:+.2f}% | "
                        f"{vr_str} | {tr_str} | {pe_str} | {pb_str} | {mv_yi:.0f} |")
    else:
        lines.append("> 自选股数据获取失败")
    lines.append("")

    # Part 6: Market Analysis
    lines.append("## 六、大盘涨跌原因分析")
    lines.append("")
    if indices and stats and stats['up_count'] > 0:
        sh_idx = next((i for i in indices if '上证' in i['name']), None)
        if sh_idx:
            if sh_idx['change_pct'] > 1:
                lines.append("> 今日大盘强势上涨，市场情绪较好。")
            elif sh_idx['change_pct'] > 0:
                lines.append("> 今日大盘小幅上涨，市场震荡偏强。")
            elif sh_idx['change_pct'] > -1:
                lines.append("> 今日大盘小幅下跌，市场震荡偏弱。")
            else:
                lines.append("> 今日大盘明显下跌，市场情绪偏谨慎。")

        if stats['limit_up_count'] > 100:
            lines.append("> 涨停家数较多，市场活跃度较高，题材炒作热情高涨。")
        elif stats['limit_up_count'] > 50:
            lines.append("> 涨停家数适中，市场有一定活跃度。")
        else:
            lines.append("> 涨停家数较少，市场活跃度偏低。")

        if stats['total_amount'] > 10000:
            lines.append("> 两市成交额超万亿，市场交投活跃，资金参与度高。")
        elif stats['total_amount'] > 8000:
            lines.append("> 两市成交额较高，市场有一定交投活跃度。")
        else:
            lines.append("> 两市成交额偏低，市场交投相对清淡。")
    else:
        lines.append("> 数据不足，无法进行详细分析")
    lines.append("")

    # Part 7: Tomorrow Focus
    lines.append("## 七、次日关注方向")
    lines.append("")
    if top_sectors:
        lines.append(f"> 🎯 **热点预测**: 关注 {top_sectors[0]['name']}、{top_sectors[1]['name']} 等领涨板块的持续性")
    if indices:
        sh_idx = next((i for i in indices if '上证' in i['name']), None)
        if sh_idx:
            support = sh_idx['current'] * 0.98
            pressure = sh_idx['current'] * 1.02
            lines.append(f"> 📍 **支撑位**: {support:.2f}  |  **压力位**: {pressure:.2f}")
    lines.append("> 💡 **操作策略**: 建议保持谨慎，关注成交量变化，不追高，逢低布局优质标的")
    lines.append("")

    # Footer
    lines.append("---")
    lines.append(f"*复盘时间: {datetime.now().strftime('%H:%M')}*")
    lines.append("")
    lines.append("> ⚠️ **免责声明**: 本报告仅供参考，不构成投资建议。投资有风险，入市需谨慎。")

    return "\n".join(lines)


def save_report(report: str) -> Path:
    """保存报告到文件"""
    logs_dir = Path("/workspace/logs")
    logs_dir.mkdir(parents=True, exist_ok=True)

    date_str = datetime.now().strftime('%Y%m%d')
    filename = f"晚间复盘_{date_str}.md"
    filepath = logs_dir / filename

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(report)

    logger.info(f"报告已保存: {filepath}")
    return filepath


def send_feishu(url: str, title: str, content: str) -> bool:
    """发送飞书通知"""
    try:
        import requests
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
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200 and resp.json().get("StatusCode") == 0:
            logger.info("[飞书] 推送成功")
            return True
        logger.warning(f"[飞书] 推送失败: {resp.text}")
    except Exception as e:
        logger.error(f"[飞书] 推送异常: {e}")
    return False


def send_email(sender: str, pwd: str, receivers: List[str], subject: str, content: str) -> bool:
    """发送邮件通知"""
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)

        # Plain text
        msg.attach(MIMEText(content, "plain", "utf-8"))

        # HTML
        html = f'<html><body style="font-family:Microsoft YaHei;"><div>{content.replace(chr(10), "<br>")}</div></body></html>'
        msg.attach(MIMEText(html, "html", "utf-8"))

        with smtplib.SMTP_SSL("smtp.qq.com", 465) as s:
            s.login(sender, pwd)
            s.sendmail(sender, receivers, msg.as_string())

        logger.info("[邮件] 推送成功")
        return True
    except Exception as e:
        logger.error(f"[邮件] 推送异常: {e}")
    return False


def push_report(title: str, content: str):
    """推送报告"""
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"

    # Send to Feishu
    send_feishu(FEISHU_WEBHOOK, full_title, content)

    # Send to Email
    send_email(EMAIL_SENDER, EMAIL_PASSWORD, [EMAIL_RECEIVER], full_title, content)


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("A股晚间复盘任务启动")
    logger.info(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # 1. Get main indices
    indices = get_main_indices()

    # 2. Get market stats
    stats = get_market_stats()

    # 3. Get sector rankings
    top_sectors, bottom_sectors = get_sector_rankings()

    # 4. Get limit-up stocks
    limit_ups = get_limit_up_stocks()

    # 5. Get self-selected stocks quotes
    stock_quotes = get_stock_quotes(STOCK_LIST)

    # Build report
    report = build_report(indices, stats, top_sectors, bottom_sectors, limit_ups, stock_quotes)

    # Save report
    filepath = save_report(report)

    # Push report
    push_report("晚间复盘", report)

    logger.info("=" * 60)
    logger.info("晚间复盘任务完成")
    logger.info("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())