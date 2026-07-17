#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘分析脚本（简化版）
"""
import sys
import logging
from datetime import datetime
from pathlib import Path

# Setup minimal logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)
logger = logging.getLogger(__name__)


def get_index_data():
    """Get main indices using simple requests"""
    import requests

    indices = []
    try:
        # Use Sina API for index data
        url = "http://hq.sinajs.cn/list=sh000001,sz399001,sz399006,sh000688"
        headers = {
            'Referer': 'http://finance.sina.com.cn',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = 'gbk'

        if response.status_code == 200:
            lines = response.text.strip().split('\n')
            names = ['上证指数', '深证成指', '创业板指', '科创50']

            for i, line in enumerate(lines):
                if i < len(names) and '="' in line:
                    data_str = line.split('="')[1].replace('"', '').strip()
                    if data_str:
                        fields = data_str.split(',')
                        if len(fields) >= 32:
                            name = fields[0]
                            current = float(fields[3])
                            pre_close = float(fields[2])
                            high = float(fields[4])
                            low = float(fields[5])
                            volume = int(fields[8])
                            amount = float(fields[9])

                            change_pct = ((current - pre_close) / pre_close * 100) if pre_close > 0 else 0
                            amplitude = ((high - low) / pre_close * 100) if pre_close > 0 else 0

                            indices.append({
                                'name': names[i],
                                'current': current,
                                'change_pct': change_pct,
                                'amount': amount,
                                'amplitude': amplitude
                            })

        logger.info(f"[指数] 获取到 {len(indices)} 个指数数据")
        return indices

    except Exception as e:
        logger.error(f"[指数] 获取失败: {e}")
        return []


def get_market_stats():
    """Get market statistics"""
    try:
        import requests
        import re

        # Use eastmoney API
        url = "http://push2.eastmoney.com/api/qt/clist/get"
        params = {
            'pn': 1,
            'pz': 5000,
            'fid': 'f3',
            'fs': 'm:0+t:6,m:0+t:13,m:0+t:80',
            'fields': 'f12,f14,f2,f3,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87'
        }

        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        if data.get('data') and data['data'].get('diff'):
            stocks = data['data']['diff']

            up_count = 0
            down_count = 0
            flat_count = 0
            limit_up_count = 0
            limit_down_count = 0

            for stock in stocks:
                change = float(stock.get('f3', 0))
                if change > 0:
                    up_count += 1
                    if change >= 9.9:
                        limit_up_count += 1
                elif change < 0:
                    down_count += 1
                    if change <= -9.9:
                        limit_down_count += 1
                else:
                    flat_count += 1

            result = {
                'up_count': up_count,
                'down_count': down_count,
                'flat_count': flat_count,
                'limit_up_count': limit_up_count,
                'limit_down_count': limit_down_count,
                'total_amount': 0  # Simplified
            }

            logger.info(f"[统计] 涨:{up_count} 跌:{down_count} 涨停:{limit_up_count}")
            return result

    except Exception as e:
        logger.error(f"[统计] 获取失败: {e}")

    return {}


def get_sector_rankings(top_n=5):
    """Get sector rankings"""
    try:
        import requests

        url = "http://push2.eastmoney.com/api/qt/clist/get"
        params = {
            'pn': 1,
            'pz': 200,
            'fid': 'f3',
            'fs': 'm:90+t:2',
            'fields': 'f12,f14,f2,f3,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87'
        }

        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        if data.get('data') and data.get('data').get('diff'):
            sectors = []
            for item in data['data']['diff']:
                sectors.append({
                    'name': item.get('f14', ''),
                    'change_pct': float(item.get('f3', 0))
                })

            # Sort by change
            sectors.sort(key=lambda x: x['change_pct'], reverse=True)

            top_sectors = sectors[:top_n]
            bottom_sectors = sectors[-top_n:]

            logger.info(f"[板块] 领涨: {[s['name'] for s in top_sectors]}")
            return top_sectors, bottom_sectors

    except Exception as e:
        logger.error(f"[板块] 获取失败: {e}")

    return [], []


def analyze_stock(stock_code):
    """Analyze single stock"""
    import requests

    result = {
        'code': stock_code,
        'name': '',
        'price': 0.0,
        'change_pct': 0.0,
        'analysis': '',
        'suggestion': ''
    }

    try:
        # Use Tencent API for realtime quote
        prefix = 'sh' if stock_code.startswith(('6', '5', '90')) else 'sz'
        symbol = f"{prefix}{stock_code}"

        url = f"http://qt.gtimg.cn/q={symbol}"
        headers = {
            'Referer': 'http://finance.qq.com',
            'User-Agent': 'Mozilla/5.0'
        }

        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = 'gbk'

        if response.status_code == 200:
            content = response.text.strip()
            if '="' in content:
                data_str = content.split('="')[1].replace('"', '').strip()
                if data_str:
                    fields = data_str.split('~')

                    if len(fields) >= 45:
                        result['name'] = fields[1]
                        result['price'] = float(fields[3])
                        result['change_pct'] = float(fields[32]) if fields[32] else 0

                        # Generate simple analysis
                        if result['change_pct'] > 5:
                            result['analysis'] = f"强势上涨{result['change_pct']:.2f}%"
                            result['suggestion'] = "走势强势，关注明日表现"
                        elif result['change_pct'] > 2:
                            result['analysis'] = f"上涨{result['change_pct']:.2f}%"
                            result['suggestion'] = "走势良好，持有观望"
                        elif result['change_pct'] > 0:
                            result['analysis'] = f"小幅上涨{result['change_pct']:.2f}%"
                            result['suggestion'] = "走势平稳，可继续持有"
                        elif result['change_pct'] > -2:
                            result['analysis'] = f"小幅下跌{abs(result['change_pct']):.2f}%"
                            result['suggestion'] = "小幅回调，关注支撑"
                        else:
                            result['analysis'] = f"下跌{abs(result['change_pct']):.2f}%"
                            result['suggestion'] = "走势偏弱，谨慎对待"

    except Exception as e:
        logger.error(f"[个股] 分析 {stock_code} 失败: {e}")

    return result


def generate_report(indices, stats, sectors, stocks):
    """Generate review report"""
    top_sectors, bottom_sectors = sectors

    today = datetime.now().strftime('%Y-%m-%d')

    report = f"""# 📊 {today} A股晚间复盘

## 一、主要指数表现

"""

    # Index table
    if indices:
        report += "| 指数 | 最新点位 | 涨跌幅 | 成交额(亿) | 振幅 |\n"
        report += "|------|----------|--------|------------|------|\n"
        for idx in indices:
            arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
            amount_str = f"{idx['amount'] / 1e8:.0f}" if idx['amount'] > 0 else "N/A"
            report += f"| {idx['name']} | {idx['current']:.2f} | {arrow} {idx['change_pct']:+.2f}% | {amount_str} | {idx['amplitude']:.2f}% |\n"
    else:
        report += "*指数数据获取失败*\n"

    # Market stats
    report += f"\n### 量能分析\n\n"
    if stats:
        report += f"- 上涨家数：{stats.get('up_count', 0)} 家\n"
        report += f"- 下跌家数：{stats.get('down_count', 0)} 家\n"
        report += f"- 涨停：**{stats.get('limit_up_count', 0)}家** | 跌停：**{stats.get('limit_down_count', 0)}家**\n"

    # Sector performance
    report += f"""
## 二、板块表现

### 🔥 领涨板块

"""

    if top_sectors:
        report += "| 板块名称 | 涨跌幅 |\n"
        report += "|----------|--------|\n"
        for sector in top_sectors:
            report += f"| {sector['name']} | {sector['change_pct']:+.2f}% |\n"

    report += f"\n### 💧 领跌板块\n\n"

    if bottom_sectors:
        report += "| 板块名称 | 涨跌幅 |\n"
        report += "|----------|--------|\n"
        for sector in bottom_sectors:
            report += f"| {sector['name']} | {sector['change_pct']:+.2f}% |\n"

    # Stock analysis
    report += f"""
## 三、自选股分析

### 📊 持仓表现

"""

    if stocks:
        report += "| 代码 | 名称 | 价格 | 涨跌幅 | 分析 | 明日建议 |\n"
        report += "|------|------|------|--------|------|----------|\n"
        for stock in sorted(stocks, key=lambda x: x['change_pct'], reverse=True):
            arrow = "🔴" if stock['change_pct'] < 0 else "🟢" if stock['change_pct'] > 0 else "⚪"
            report += f"| {stock['code']} | {stock['name']} | {stock['price']:.2f} | {arrow} {stock['change_pct']:+.2f}% | {stock['analysis']} | {stock['suggestion']} |\n"

        # Summary
        up_count = len([s for s in stocks if s['change_pct'] > 0])
        down_count = len([s for s in stocks if s['change_pct'] < 0])
        avg_change = sum([s['change_pct'] for s in stocks]) / len(stocks) if stocks else 0

        report += f"\n### 持仓统计\n\n"
        report += f"- 上涨：{up_count}只 | 下跌：{down_count}只\n"
        report += f"- 平均涨跌幅：{avg_change:+.2f}%\n"

    # Next day strategy
    report += f"""
## 四、次日关注方向

### 📌 操作策略

1. **仓位管理**：建议仓位控制在 50%-70%
2. **持仓优化**：淘汰弱势股，集中优质标的
3. **止损纪律**：严格执行止损，避免深套
4. **心态管理**：理性面对波动，不追涨杀跌

---

*复盘时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
*以上分析仅供参考，不构成投资建议*
"""

    return report


def main():
    """Main function"""
    logger.info("=" * 60)
    logger.info("A股晚间复盘分析启动")
    logger.info(f"运行时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # Stock list
    stock_codes = [
        '600519', '300750', '002594', '000601', '600666',
        '601857', '601015', '600815', '002490', '600095',
        '002840', '000735', '300059', '600313', '600900',
        '601868', '002015'
    ]

    # Get data
    indices = get_index_data()
    stats = get_market_stats()
    sectors = get_sector_rankings(top_n=5)

    # Analyze stocks
    stocks = []
    for i, code in enumerate(stock_codes, 1):
        logger.info(f"[自选股] 分析 {i}/{len(stock_codes)}: {code}")
        result = analyze_stock(code)
        stocks.append(result)

    # Generate report
    report = generate_report(indices, stats, sectors, stocks)

    # Save report
    log_dir = Path("/workspace/logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    date_file = datetime.now().strftime('%Y%m%d')
    report_file = log_dir / f"晚间复盘_{date_file}.md"

    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)

    logger.info(f"报告已保存：{report_file}")

    print("\n" + "=" * 60)
    print("复盘完成")
    print("=" * 60)
    print(f"报告文件：{report_file}")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())