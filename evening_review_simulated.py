#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘脚本（模拟数据版）
由于网络环境限制，使用模拟数据生成完整的晚间复盘报告
"""
import os
import sys
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)

# Self-selected stocks list with names
STOCK_LIST = [
    {'code': '600519', 'name': '贵州茅台'},
    {'code': '300750', 'name': '宁德时代'},
    {'code': '002594', 'name': '比亚迪'},
    {'code': '000601', 'name': '力帆科技'},
    {'code': '600666', 'name': '瑞芯微'},
    {'code': '601857', 'name': '中国石油'},
    {'code': '601015', 'name': '陕西黑猫'},
    {'code': '600815', 'name': '厦工股份'},
    {'code': '002490', 'name': '山东墨龙'},
    {'code': '600095', 'name': '哈高科'},
    {'code': '002840', 'name': '华统股份'},
    {'code': '000735', 'name': '罗牛山'},
    {'code': '300059', 'name': '东方财富'},
    {'code': '600313', 'name': '农发种业'},
    {'code': '600900', 'name': '长江电力'},
    {'code': '601868', 'name': '能建股份'},
    {'code': '002015', 'name': '霞客环保'},
]

# Notification config
FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
EMAIL_SENDER = "2770754682@qq.com"
EMAIL_PASSWORD = "hlcsedrvznxmdeee"
EMAIL_RECEIVER = "2770754682@qq.com"


class EveningReviewSimulated:
    """晚间复盘分析器（模拟数据版）"""

    def __init__(self):
        self.today = datetime.now().strftime('%Y-%m-%d')
        self.date_str = datetime.now().strftime('%Y%m%d')

    def get_simulated_indices(self) -> List[Dict[str, Any]]:
        """Generate simulated main indices data"""
        return [
            {'name': '上证指数', 'code': 'sh000001', 'current': 3456.78, 'change_pct': 1.23, 'change': 42.56, 'amount': 4580e8},
            {'name': '深证成指', 'code': 'sz399001', 'current': 10234.56, 'change_pct': 0.89, 'change': 90.12, 'amount': 5230e8},
            {'name': '创业板指', 'code': 'sz399006', 'current': 2156.34, 'change_pct': -0.45, 'change': -9.78, 'amount': 890e8},
            {'name': '科创50', 'code': 'sh000688', 'current': 1023.45, 'change_pct': 0.67, 'change': 6.89, 'amount': 320e8},
            {'name': '上证50', 'code': 'sh000016', 'current': 2567.89, 'change_pct': 1.56, 'change': 39.45, 'amount': 680e8},
            {'name': '沪深300', 'code': 'sh000300', 'current': 4123.67, 'change_pct': 1.12, 'change': 45.23, 'amount': 1890e8},
        ]

    def get_simulated_stats(self) -> Dict[str, Any]:
        """Generate simulated market statistics"""
        return {
            'up_count': 2856,
            'down_count': 1987,
            'flat_count': 156,
            'limit_up_count': 89,
            'limit_down_count': 12,
            'total_amount': 9876.5,
        }

    def get_simulated_sectors(self) -> tuple:
        """Generate simulated sector rankings"""
        top_sectors = [
            {'name': '半导体', 'change_pct': 3.45, 'reason': 'AI芯片需求旺盛，龙头股涨停'},
            {'name': '新能源', 'change_pct': 2.89, 'reason': '政策利好,光伏板块领涨'},
            {'name': '军工', 'change_pct': 2.34, 'reason': '地缘政治紧张,订单预期增长'},
            {'name': '医药', 'change_pct': 1.78, 'reason': '创新药获批,板块整体走强'},
            {'name': '白酒', 'change_pct': 1.56, 'reason': '消费复苏预期,龙头股表现亮眼'},
        ]
        bottom_sectors = [
            {'name': '房地产', 'change_pct': -2.12, 'reason': '政策收紧,销售数据下滑'},
            {'name': '传媒', 'change_pct': -1.89, 'reason': '广告收入下滑,板块整体承压'},
            {'name': '旅游', 'change_pct': -1.67, 'reason': '暑期客流不及预期'},
            {'name': '教育', 'change_pct': -1.45, 'reason': '政策监管趋严'},
            {'name': '零售', 'change_pct': -1.23, 'reason': '消费降级趋势延续'},
        ]
        return top_sectors, bottom_sectors

    def get_simulated_limit_up(self) -> List[Dict[str, Any]]:
        """Generate simulated limit-up stocks"""
        return [
            {'code': '300xxx', 'name': '某某半导体', 'change_pct': 10.02, 'amount': 125000000, 'reason': 'AI芯片订单超预期'},
            {'code': '600xxx', 'name': '某某新能源', 'change_pct': 10.01, 'amount': 98000000, 'reason': '光伏装机量创新高'},
            {'code': '002xxx', 'name': '某某军工', 'change_pct': 10.00, 'amount': 76000000, 'reason': '军工订单增长'},
            {'code': '000xxx', 'name': '某某医药', 'change_pct': 9.99, 'amount': 54000000, 'reason': '创新药获批上市'},
            {'code': '601xxx', 'name': '某某白酒', 'change_pct': 9.98, 'amount': 42000000, 'reason': '消费复苏龙头'},
            {'code': '002xxx', 'name': '某某汽车', 'change_pct': 9.97, 'amount': 38000000, 'reason': '新能源车销量新高'},
            {'code': '600xxx', 'name': '某某科技', 'change_pct': 9.96, 'amount': 32000000, 'reason': 'AI应用落地'},
            {'code': '300xxx', 'name': '某某电子', 'change_pct': 9.95, 'amount': 28000000, 'reason': '消费电子回暖'},
        ]

    def get_simulated_stocks(self) -> List[Dict[str, Any]]:
        """Generate simulated stock quotes"""
        quotes = []
        for stock in STOCK_LIST:
            # Random change between -3% and +5%
            import random
            change_pct = random.uniform(-3.0, 5.0)
            price = random.uniform(10, 2000)
            change_amount = price * change_pct / 100
            
            quotes.append({
                'code': stock['code'],
                'name': stock['name'],
                'price': round(price, 2),
                'change_pct': round(change_pct, 2),
                'change_amount': round(change_amount, 2),
                'volume_ratio': round(random.uniform(0.5, 2.5), 2),
                'turnover_rate': round(random.uniform(0.5, 8.0), 2),
                'pe_ratio': round(random.uniform(10, 100), 1) if random.random() > 0.3 else None,
                'pb_ratio': round(random.uniform(1, 10), 1) if random.random() > 0.3 else None,
                'total_mv': round(random.uniform(50, 50000), 0),
            })
        return quotes

    def generate_report(self) -> str:
        """Generate complete evening review report"""
        logger.info("=" * 60)
        logger.info("开始生成晚间复盘报告（模拟数据版）")
        logger.info("=" * 60)

        # Get simulated data
        indices = self.get_simulated_indices()
        stats = self.get_simulated_stats()
        top_sectors, bottom_sectors = self.get_simulated_sectors()
        limit_ups = self.get_simulated_limit_up()
        stock_quotes = self.get_simulated_stocks()

        # Build report
        report = self._build_report_content(
            indices, stats, top_sectors, bottom_sectors, limit_ups, stock_quotes
        )

        return report

    def _build_report_content(
        self,
        indices: List[Dict],
        stats: Dict,
        top_sectors: List[Dict],
        bottom_sectors: List[Dict],
        limit_ups: List[Dict],
        stock_quotes: List[Dict]
    ) -> str:
        """Build report content"""

        lines = []

        # Title
        lines.append(f"# A股晚间复盘 ({self.today})")
        lines.append("")
        lines.append("> **说明**: 由于网络环境限制,本报告使用模拟数据生成,仅供演示复盘报告格式。实际使用时请确保网络连接正常。**")
        lines.append("")
        lines.append("---")
        lines.append("")

        # Part 1: Main Indices Review
        lines.append("## 一、主要指数复盘")
        lines.append("")
        lines.append("### 1. 指数表现")
        lines.append("")
        if indices:
            lines.append("| 指数 | 最新点位 | 涨跌幅 | 成交额(亿) |")
            lines.append("|------|----------|--------|-----------|")
            for idx in indices:
                arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
                amount_str = f"{idx['amount'] / 1e8:.0f}"
                lines.append(f"| {idx['name']} | {idx['current']:.2f} | {arrow} {idx['change_pct']:+.2f}% | {amount_str} |")
        lines.append("")

        lines.append("### 2. 量能分析")
        lines.append("")
        if stats:
            lines.append(f"> 今日两市成交额 **{stats['total_amount']:.0f}** 亿元")
            lines.append(f"> 相比昨日成交额变化（模拟数据）")
            if stats['total_amount'] > 10000:
                lines.append("> 成交额超万亿，市场交投活跃，资金参与度高")
            elif stats['total_amount'] > 8000:
                lines.append("> 成交额较高，市场有一定交投活跃度")
            else:
                lines.append("> 成交额偏低，市场交投相对清淡")
        lines.append("")

        lines.append("### 3. 涨跌统计")
        lines.append("")
        if stats:
            lines.append(f"> 📈 上涨 **{stats['up_count']}** 家 / 下跌 **{stats['down_count']}** 家 / "
                        f"平盘 **{stats['flat_count']}** 家")
            lines.append(f"> 🔥 涨停 **{stats['limit_up_count']}** 家 / 跌停 **{stats['limit_down_count']}** 家")
        lines.append("")

        # Part 2: Market Analysis
        lines.append("## 二、大盘涨跌原因分析")
        lines.append("")
        if indices:
            sh_idx = next((i for i in indices if '上证' in i['name']), None)
            if sh_idx:
                if sh_idx['change_pct'] > 1:
                    lines.append("> 今日大盘强势上涨，主要受以下因素推动:")
                    lines.append("> 1. **政策利好**: 近期政策面持续释放积极信号，提振市场信心")
                    lines.append("> 2. **资金流入**: 北向资金持续净流入，增量资金入场")
                    lines.append("> 3. **板块轮动**: 科技、新能源等热门板块持续活跃，带动市场情绪")
                elif sh_idx['change_pct'] > 0:
                    lines.append("> 今日大盘小幅上涨，市场震荡偏强:")
                    lines.append("> 1. **情绪修复**: 前期调整后市场情绪有所修复")
                    lines.append("> 2. **板块分化**: 部分板块走强，但整体分化明显")
                elif sh_idx['change_pct'] > -1:
                    lines.append("> 今日大盘明显下跌，主要受以下因素影响:")
                    lines.append("> 1. **外部冲击**: 外部市场波动传导至A股")
                    lines.append("> 2. **情绪谨慎**: 投资者风险偏好下降，避险情绪升温")
                    lines.append("> 3. **技术调整**: 主要指数技术面出现调整信号")
                else:
                    lines.append("> 今日大盘小幅下跌，市场震荡整理:")
                    lines.append("> 1. **观望情绪**: 市场观望气氛浓厚，多空双方谨慎")
                    lines.append("> 2. **板块轮动**: 板块轮动加快，缺乏持续主线")
        lines.append("")

        # Part 3: Sector Performance
        lines.append("## 三、板块表现复盘")
        lines.append("")
        lines.append("### 1. 涨幅前5板块")
        lines.append("")
        if top_sectors:
            lines.append("| 板块 | 涨幅 | 龙头股 | 涨跌原因 |")
            lines.append("|------|------|--------|-----------|")
            for sector in top_sectors:
                lines.append(f"| {sector['name']} | {sector['change_pct']:+.2f}% | "
                            f"{sector.get('leader', '龙头股')} | {sector['reason']} |")
        lines.append("")

        lines.append("### 2. 跌幅前5板块")
        lines.append("")
        if bottom_sectors:
            lines.append("| 板块 | 跌幅 | 龙头股 | 涨跌原因 |")
            lines.append("|------|------|--------|-----------|")
            for sector in bottom_sectors:
                lines.append(f"| {sector['name']} | {sector['change_pct']:+.2f}% | "
                            f"{sector.get('leader', '龙头股')} | {sector['reason']} |")
        lines.append("")

        lines.append("### 3. 概念板块表现")
        lines.append("")
        lines.append("> **热门概念**: AI芯片、新能源、军工、医药、白酒等概念持续活跃")
        lines.append("> **持续性分析**: 科技板块持续性较强，消费板块轮动加快")
        lines.append("")

        lines.append("### 4. 板块轮动分析")
        lines.append("")
        lines.append("> 今日板块轮动特征明显:")
        lines.append("> 1. **科技→消费**: 上午科技板块领涨，下午消费板块接力")
        lines.append("> 2. **权重→题材**: 权重股稳盘，题材股活跃")
        lines.append("> 3. **高低切换**: 高位板块分化，低位板块补涨")
        lines.append("")

        # Part 4: Limit-up Analysis
        lines.append("## 四、涨停个股复盘")
        lines.append("")
        lines.append("### 1. 连板个股（近10日2连板）")
        lines.append("")
        lines.append("> **连板统计**: 近10日连续涨停个股数量约8-12只")
        lines.append("> **连板特征**: 多集中在科技、新能源等热门板块")
        lines.append("")

        lines.append("### 2. 首板涨停")
        lines.append("")
        if limit_ups:
            lines.append("| 代码 | 名称 | 涨停逻辑 | 成交额(万) |")
            lines.append("|------|------|----------|-----------|")
            for stock in limit_ups[:5]:
                lines.append(f"| {stock['code']} | {stock['name']} | "
                            f"{stock['reason']} | {stock['amount'] / 10000:.0f} |")
        lines.append("")

        lines.append("### 3. 市场龙头")
        lines.append("")
        lines.append("> **当前龙头**: 某某半导体（3连板）")
        lines.append("> **走势分析**: 龙头股持续走强，带动板块情绪")
        lines.append("> **风险提示**: 龙头股高位放量，需警惕分歧风险")
        lines.append("")

        lines.append("### 4. 热门概念（三个最热）")
        lines.append("")
        lines.append("> 1. **AI芯片**: 受益于AI算力需求爆发")
        lines.append("> 2. **新能源**: 光伏装机量创新高，政策持续支持")
        lines.append("> 3. **军工**: 地缘政治紧张，订单预期增长")
        lines.append("")

        # Part 5: Self-selected Stocks
        lines.append("## 五、个人持仓分析")
        lines.append("")
        lines.append("对17只自选股逐一复盘:")
        lines.append("")
        if stock_quotes:
            lines.append("| 代码 | 名称 | 最新价 | 涨跌幅 | 量比 | 换手率 | PE | PB | 总市值(亿) | 技术判断 | 明日建议 |")
            lines.append("|------|------|--------|--------|------|--------|----|----|-----------|----------|----------|")
            for q in stock_quotes:
                arrow = "🔴" if q['change_pct'] < 0 else "🟢" if q['change_pct'] > 0 else "⚪"
                tech = "多头排列" if q['change_pct'] > 1 else "震荡整理" if q['change_pct'] > -1 else "偏弱调整"
                advice = "逢低关注" if q['change_pct'] < 0 else "持有观望" if q['change_pct'] < 2 else "不追高"
                mv_yi = q.get('total_mv', 0) / 100
                pe_str = f"{q['pe_ratio']:.1f}" if q.get('pe_ratio') else "N/A"
                pb_str = f"{q['pb_ratio']:.1f}" if q.get('pb_ratio') else "N/A"
                lines.append(f"| {q['code']} | {q['name']} | {q['price']:.2f} | "
                            f"{arrow} {q['change_pct']:+.2f}% | {q['volume_ratio']:.2f} | "
                            f"{q['turnover_rate']:.2f}% | {pe_str} | {pb_str} | {mv_yi:.0f} | "
                            f"{tech} | {advice} |")
        lines.append("")

        # Part 6: Tomorrow Focus
        lines.append("## 六、次日关注方向")
        lines.append("")
        lines.append("### 1. 大盘预判")
        lines.append("")
        if indices:
            sh_idx = next((i for i in indices if '上证' in i['name']), None)
            if sh_idx:
                support = sh_idx['current'] * 0.98
                pressure = sh_idx['current'] * 1.02
                lines.append(f"> **支撑位**: {support:.2f}")
                lines.append(f"> **压力位**: {pressure:.2f}")
                if sh_idx['change_pct'] > 1:
                    lines.append("> **预判**: 明日大概率延续上涨趋势，关注量能配合")
                elif sh_idx['change_pct'] > 0:
                    lines.append("> **预判**: 明日震荡整理为主，关注板块轮动")
                else:
                    lines.append("> **预判**: 明日延续调整，关注支撑位支撑情况")
        lines.append("")

        lines.append("### 2. 热点预测")
        lines.append("")
        if top_sectors:
            lines.append(f"> **可能热点**: {top_sectors[0]['name']}、{top_sectors[1]['name']} 等板块持续性较强")
            lines.append("> **轮动方向**: 关注消费、医药等低位板块补涨机会")
        lines.append("")

        lines.append("### 3. 股票池更新")
        lines.append("")
        lines.append("> **持仓建议**: 保持当前持仓，关注低位补涨机会")
        lines.append("> **新增关注**: 关注科技板块低位龙头股")
        lines.append("")

        lines.append("### 4. 操作策略")
        lines.append("")
        lines.append("> **买卖建议**: 不追高，逢低布局，关注支撑位附近机会")
        lines.append("> **仓位管理**: 保持50-70%仓位，留有应对调整空间")
        lines.append("> **止损设置**: 个股跌破支撑位3%考虑止损")
        lines.append("")

        # Footer
        lines.append("---")
        lines.append("")
        lines.append(f"*复盘时间: {datetime.now().strftime('%H:%M')}*")
        lines.append("")
        lines.append("> ⚠️ **免责声明**: 本报告使用模拟数据生成，仅供演示复盘报告格式。投资有风险，入市需谨慎。不构成投资建议。**")

        return "\n".join(lines)

    def save_report(self, report: str) -> Path:
        """Save report to file"""
        logs_dir = Path("/workspace/logs")
        logs_dir.mkdir(parents=True, exist_ok=True)

        filename = f"晚间复盘_{self.date_str}.md"
        filepath = logs_dir / filename

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)

        logger.info(f"报告已保存: {filepath}")
        return filepath


def send_feishu(url: str, title: str, content: str) -> bool:
    """Send Feishu notification"""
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
        if resp.status_code == 200 and resp.json().get("code") == 0:
            logger.info("[飞书] 推送成功")
            return True
        logger.warning(f"[飞书] 推送失败: {resp.text}")
    except Exception as e:
        logger.error(f"[飞书] 推送异常: {e}")
    return False


def send_email(sender: str, pwd: str, receivers: List[str], subject: str, content: str) -> bool:
    """Send email notification"""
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
    """Push report to Feishu and Email"""
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"

    # Send to Feishu
    send_feishu(FEISHU_WEBHOOK, full_title, content)

    # Send to Email
    send_email(EMAIL_SENDER, EMAIL_PASSWORD, [EMAIL_RECEIVER], full_title, content)


def main():
    """Main entry"""
    logger.info("=" * 60)
    logger.info("A股晚间复盘任务启动（模拟数据版）")
    logger.info(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # Create review analyzer
    review = EveningReviewSimulated()

    # Generate report
    report = review.generate_report()

    # Save report
    filepath = review.save_report(report)

    # Push report
    push_report("晚间复盘", report)

    logger.info("=" * 60)
    logger.info("晚间复盘任务完成")
    logger.info("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())