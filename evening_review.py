#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===================================
A股晚间复盘分析脚本
===================================

职责：
1. 获取主要指数表现
2. 分析板块涨跌榜
3. 统计涨停个股
4. 分析自选股表现
5. 生成次日操作建议
"""
import os
import sys
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

# Setup environment
from src.config import setup_env
setup_env()

import pandas as pd

from src.config import get_config
from src.logging_config import setup_logging
from data_provider.akshare_fetcher import AkshareFetcher
from data_provider.base import DataFetcherManager

logger = logging.getLogger(__name__)


class EveningReview:
    """晚间复盘分析器"""

    def __init__(self):
        """Initialize review analyzer"""
        self.fetcher = AkshareFetcher()
        self.data_manager = DataFetcherManager()
        self.today = datetime.now()
        self.date_str = self.today.strftime('%Y-%m-%d')

    def get_main_indices(self) -> List[Dict[str, Any]]:
        """
        Get main index performance

        Returns:
            List of dict with index data
        """
        logger.info("[指数] 获取主要指数表现...")
        try:
            # Get index data from akshare
            indices = self.fetcher.get_main_indices(region="cn")
            if indices:
                logger.info(f"[指数] 获取到 {len(indices)} 个指数数据")
                return indices
        except Exception as e:
            logger.error(f"[指数] 获取失败: {e}")
        return []

    def get_market_stats(self) -> Dict[str, Any]:
        """
        Get market statistics

        Returns:
            Dict with up/down/limit stats
        """
        logger.info("[统计] 获取市场涨跌统计...")
        try:
            stats = self.fetcher.get_market_stats()
            if stats:
                logger.info(f"[统计] 涨:{stats['up_count']} 跌:{stats['down_count']} 涨停:{stats['limit_up_count']} 跌停:{stats['limit_down_count']}")
                return stats
        except Exception as e:
            logger.error(f"[统计] 获取失败: {e}")
        return {}

    def get_sector_rankings(self, top_n: int = 5) -> Tuple[List[Dict], List[Dict]]:
        """
        Get sector rankings

        Args:
            top_n: Number of top/bottom sectors to return

        Returns:
            Tuple of (top_sectors, bottom_sectors)
        """
        logger.info("[板块] 获取板块涨跌榜...")
        try:
            result = self.fetcher.get_sector_rankings(top_n)
            if result:
                top_sectors, bottom_sectors = result
                logger.info(f"[板块] 领涨: {[s['name'] for s in top_sectors]}")
                logger.info(f"[板块] 领跌: {[s['name'] for s in bottom_sectors]}")
                return top_sectors, bottom_sectors
        except Exception as e:
            logger.error(f"[板块] 获取失败: {e}")
        return [], []

    def get_limit_up_stocks(self) -> Dict[str, Any]:
        """
        Get limit-up stocks statistics

        Returns:
            Dict with limit-up stock data
        """
        logger.info("[涨停] 获取涨停个股数据...")
        try:
            import akshare as ak
            df = ak.stock_zh_a_spot_em()

            if df is not None and not df.empty:
                # Filter limit-up stocks (涨跌幅 >= 9.9%)
                df['涨跌幅'] = pd.to_numeric(df['涨跌幅'], errors='coerce')
                limit_up = df[df['涨跌幅'] >= 9.9].copy()

                result = {
                    'count': len(limit_up),
                    'stocks': []
                }

                # Get top 10 limit-up stocks
                if not limit_up.empty:
                    top_10 = limit_up.nlargest(10, '涨跌幅')
                    for _, row in top_10.iterrows():
                        result['stocks'].append({
                            'code': row['代码'],
                            'name': row['名称'],
                            'change_pct': float(row['涨跌幅']),
                            'reason': row.get('涨停统计', '首板') if '涨停统计' in row else '首板'
                        })

                logger.info(f"[涨停] 今日涨停 {result['count']} 只")
                return result
        except Exception as e:
            logger.error(f"[涨停] 获取失败: {e}")
        return {'count': 0, 'stocks': []}

    def analyze_stock(self, stock_code: str) -> Dict[str, Any]:
        """
        Analyze single stock performance

        Args:
            stock_code: Stock code

        Returns:
            Dict with stock analysis
        """
        result = {
            'code': stock_code,
            'name': '',
            'price': 0.0,
            'change_pct': 0.0,
            'volume_ratio': None,
            'turnover_rate': None,
            'pe_ratio': None,
            'pb_ratio': None,
            'total_mv': None,
            'analysis': '',
            'suggestion': ''
        }

        try:
            # Get realtime quote
            quote = self.fetcher.get_realtime_quote(stock_code)

            if quote:
                result['name'] = quote.name
                result['price'] = quote.price or 0.0
                result['change_pct'] = quote.change_pct or 0.0
                result['volume_ratio'] = quote.volume_ratio
                result['turnover_rate'] = quote.turnover_rate
                result['pe_ratio'] = quote.pe_ratio
                result['pb_ratio'] = quote.pb_ratio
                result['total_mv'] = quote.total_mv

                # Generate analysis
                analysis_parts = []

                # Price change analysis
                if result['change_pct'] > 0:
                    if result['change_pct'] > 5:
                        analysis_parts.append(f"强势上涨{result['change_pct']:.2f}%")
                    elif result['change_pct'] > 2:
                        analysis_parts.append(f"上涨{result['change_pct']:.2f}%")
                    else:
                        analysis_parts.append(f"小幅上涨{result['change_pct']:.2f}%")
                elif result['change_pct'] < 0:
                    if result['change_pct'] < -5:
                        analysis_parts.append(f"大幅下跌{abs(result['change_pct']):.2f}%")
                    elif result['change_pct'] < -2:
                        analysis_parts.append(f"下跌{abs(result['change_pct']):.2f}%")
                    else:
                        analysis_parts.append(f"小幅下跌{abs(result['change_pct']):.2f}%")
                else:
                    analysis_parts.append("平盘")

                # Volume analysis
                if result['volume_ratio']:
                    if result['volume_ratio'] > 2:
                        analysis_parts.append(f"放量(量比{result['volume_ratio']:.2f})")
                    elif result['volume_ratio'] < 0.5:
                        analysis_parts.append(f"缩量(量比{result['volume_ratio']:.2f})")

                # Turnover analysis
                if result['turnover_rate'] and result['turnover_rate'] > 10:
                    analysis_parts.append(f"换手率{result['turnover_rate']:.2f}%")

                result['analysis'] = "，".join(analysis_parts)

                # Generate suggestion
                if result['change_pct'] > 5:
                    if result['volume_ratio'] and result['volume_ratio'] > 2:
                        result['suggestion'] = "放量涨停，观望为主，谨防追高"
                    else:
                        result['suggestion'] = "强势上涨，关注明日走势"
                elif result['change_pct'] > 2:
                    result['suggestion'] = "走势良好，持有观望"
                elif result['change_pct'] > 0:
                    result['suggestion'] = "走势平稳，可继续持有"
                elif result['change_pct'] > -2:
                    result['suggestion'] = "小幅回调，关注支撑位"
                else:
                    result['suggestion'] = "走势偏弱，谨慎对待"

        except Exception as e:
            logger.error(f"[个股] 分析 {stock_code} 失败: {e}")

        return result

    def analyze_all_stocks(self, stock_codes: List[str]) -> List[Dict[str, Any]]:
        """
        Analyze all stocks in list

        Args:
            stock_codes: List of stock codes

        Returns:
            List of analysis results
        """
        logger.info(f"[自选股] 开始分析 {len(stock_codes)} 只股票...")
        results = []

        for i, code in enumerate(stock_codes, 1):
            logger.info(f"[自选股] 分析 {i}/{len(stock_codes)}: {code}")
            result = self.analyze_stock(code)
            results.append(result)

            # Small delay to avoid rate limit
            if i < len(stock_codes):
                import time
                time.sleep(0.5)

        logger.info(f"[自选股] 分析完成，共 {len(results)} 只")
        return results

    def generate_report(
        self,
        indices: List[Dict],
        stats: Dict,
        sectors: Tuple[List[Dict], List[Dict]],
        limit_up: Dict,
        stocks: List[Dict]
    ) -> str:
        """
        Generate complete review report

        Args:
            indices: Index data
            stats: Market statistics
            sectors: Sector rankings
            limit_up: Limit-up stocks
            stocks: Stock analysis results

        Returns:
            Markdown report string
        """
        top_sectors, bottom_sectors = sectors

        report = f"""# 📊 {self.date_str} A股晚间复盘

## 一、主要指数表现

"""

        # Add index table
        if indices:
            report += "| 指数 | 最新点位 | 涨跌幅 | 成交额(亿) | 振幅 |\n"
            report += "|------|----------|--------|------------|------|\n"
            for idx in indices:
                arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
                amount = idx.get('amount', 0)
                amount_str = f"{amount / 1e8:.0f}" if amount > 0 else "N/A"
                report += f"| {idx['name']} | {idx['current']:.2f} | {arrow} {idx['change_pct']:+.2f}% | {amount_str} | {idx['amplitude']:.2f}% |\n"
        else:
            report += "*指数数据获取失败*\n"

        report += f"\n### 量能分析\n\n"

        if stats and stats.get('total_amount'):
            report += f"- 两市成交额：**{stats['total_amount']:.0f}亿元**\n"
            report += f"- 上涨家数：{stats.get('up_count', 0)} 家\n"
            report += f"- 下跌家数：{stats.get('down_count', 0)} 家\n"
            report += f"- 涨停：**{stats.get('limit_up_count', 0)}家** | 跌停：**{stats.get('limit_down_count', 0)}家**\n"
        else:
            report += "*量能数据获取失败*\n"

        report += f"\n### 大盘总结\n\n"

        # Generate summary based on index performance
        if indices:
            main_index = indices[0]  # Shanghai Composite
            if main_index['change_pct'] > 1:
                summary = "今日大盘强势上涨，市场情绪积极。"
            elif main_index['change_pct'] > 0:
                summary = "今日大盘小幅上涨，市场相对平稳。"
            elif main_index['change_pct'] > -1:
                summary = "今日大盘小幅调整，市场观望情绪浓厚。"
            else:
                summary = "今日大盘明显下跌，市场情绪偏谨慎。"
            report += summary + "\n"

        report += f"""
## 二、板块表现

### 🔥 领涨板块

"""

        if top_sectors:
            report += "| 板块名称 | 涨跌幅 | 分析 |\n"
            report += "|----------|--------|------|\n"
            for sector in top_sectors:
                change = sector['change_pct']
                analysis = "强势领涨" if change > 3 else "表现活跃"
                report += f"| {sector['name']} | {change:+.2f}% | {analysis} |\n"
        else:
            report += "*领涨板块数据获取失败*\n"

        report += f"\n### 💧 领跌板块\n\n"

        if bottom_sectors:
            report += "| 板块名称 | 涨跌幅 | 分析 |\n"
            report += "|----------|--------|------|\n"
            for sector in bottom_sectors:
                change = sector['change_pct']
                analysis = "明显回调" if change < -2 else "表现疲弱"
                report += f"| {sector['name']} | {change:+.2f}% | {analysis} |\n"
        else:
            report += "*领跌板块数据获取失败*\n"

        report += f"""
## 三、涨停个股

### 📈 今日涨停统计

"""

        if limit_up.get('count'):
            report += f"- 涨停家数：**{limit_up['count']}家**\n\n"
            report += "### 涨停个股列表\n\n"
            report += "| 代码 | 名称 | 涨幅 | 涨停原因 |\n"
            report += "|------|------|------|----------|\n"
            for stock in limit_up['stocks'][:10]:
                report += f"| {stock['code']} | {stock['name']} | {stock['change_pct']:.2f}% | {stock['reason']} |\n"
        else:
            report += "*涨停数据获取失败*\n"

        report += f"""
## 四、自选股分析

### 📊 持仓表现

"""

        if stocks:
            report += "| 代码 | 名称 | 价格 | 涨跌幅 | 分析 | 明日建议 |\n"
            report += "|------|------|------|--------|------|----------|\n"
            for stock in sorted(stocks, key=lambda x: x['change_pct'], reverse=True):
                arrow = "🔴" if stock['change_pct'] < 0 else "🟢" if stock['change_pct'] > 0 else "⚪"
                report += f"| {stock['code']} | {stock['name']} | {stock['price']:.2f} | {arrow} {stock['change_pct']:+.2f}% | {stock['analysis']} | {stock['suggestion']} |\n"
        else:
            report += "*自选股数据获取失败*\n"

        # Summary statistics
        if stocks:
            up_count = len([s for s in stocks if s['change_pct'] > 0])
            down_count = len([s for s in stocks if s['change_pct'] < 0])
            avg_change = sum([s['change_pct'] for s in stocks]) / len(stocks)

            report += f"\n### 持仓统计\n\n"
            report += f"- 上涨：{up_count}只 | 下跌：{down_count}只\n"
            report += f"- 平均涨跌幅：{avg_change:+.2f}%\n"

        report += f"""
## 五、次日关注方向

### 📌 大盘预判

"""

        # Generate prediction based on today's performance
        if indices:
            main_index = indices[0]
            if main_index['change_pct'] > 1:
                report += "- 支撑位：关注 MA5 支撑\n"
                report += "- 压力位：前高附近\n"
                report += "- 策略：持股待涨，关注量能变化\n"
            elif main_index['change_pct'] > 0:
                report += "- 支撑位：关注整数关口支撑\n"
                report += "- 压力位：MA5 压制\n"
                report += "- 策略：轻仓观望，等待方向明朗\n"
            else:
                report += "- 支撑位：前期低点附近\n"
                report += "- 压力位：MA5 反压\n"
                report += "- 策略：控制仓位，谨慎为主\n"

        report += f"""
### 🔥 热点预测

"""

        # Predict based on today's hot sectors
        if top_sectors:
            hot_sectors = [s['name'] for s in top_sectors[:3]]
            report += f"- 重点关注：{', '.join(hot_sectors)} 板块持续性\n"
            report += "- 资金动向：关注主力资金流入方向\n"
            report += "- 概念轮动：留意低位补涨机会\n"

        report += f"""
### 📝 操作策略

1. **仓位管理**：建议仓位控制在 50%-70%
2. **持仓优化**：淘汰弱势股，集中优质标的
3. **止损纪律**：严格执行止损，避免深套
4. **心态管理**：理性面对波动，不追涨杀跌

---

*复盘时间：{self.today.strftime('%Y-%m-%d %H:%M:%S')}*
*以上分析仅供参考，不构成投资建议*
"""

        return report


def main():
    """Main function"""
    # Setup logging
    setup_logging(log_prefix="evening_review", debug=False)

    logger.info("=" * 60)
    logger.info("A股晚间复盘分析启动")
    logger.info(f"运行时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # Create review analyzer
    review = EveningReview()

    # Define stock list
    stock_codes = [
        '600519',  # 贵州茅台
        '300750',  # 宁德时代
        '002594',  # 比亚迪
        '000601',  # 力帆科技
        '600666',  # 瑞芯微
        '601857',  # 中国石油
        '601015',  # 陕西黑猫
        '600815',  # 厦工股份
        '002490',  # 山东墨龙
        '600095',  # 哈高科
        '002840',  # 华统股份
        '000735',  # 罗牛山
        '300059',  # 东方财富
        '600313',  # 农发种业
        '600900',  # 长江电力
        '601868',  # 能建股份
        '002015',  # 霞客环保
    ]

    # 1. Get main indices
    indices = review.get_main_indices()

    # 2. Get market statistics
    stats = review.get_market_stats()

    # 3. Get sector rankings
    sectors = review.get_sector_rankings(top_n=5)

    # 4. Get limit-up stocks
    limit_up = review.get_limit_up_stocks()

    # 5. Analyze all stocks
    stocks = review.analyze_all_stocks(stock_codes)

    # 6. Generate report
    report = review.generate_report(indices, stats, sectors, limit_up, stocks)

    # 7. Save report
    log_dir = Path("/workspace/logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    date_file = datetime.now().strftime('%Y%m%d')
    report_file = log_dir / f"晚间复盘_{date_file}.md"

    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)

    logger.info(f"报告已保存：{report_file}")

    # Print summary
    print("\n" + "=" * 60)
    print("复盘完成")
    print("=" * 60)
    print(f"报告文件：{report_file}")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())