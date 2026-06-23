#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘脚本
执行完整的晚间复盘流程：指数、板块、涨停股、自选股分析
"""

import logging
import sys
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Setup environment
sys.path.insert(0, '/workspace')
os.chdir('/workspace')

from src.config import setup_env
setup_env()

from data_provider.akshare_fetcher import AkshareFetcher
from data_provider.base import DataFetcherManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s',
)
logger = logging.getLogger(__name__)


class EveningReviewAnalyzer:
    """晚间复盘分析器"""

    def __init__(self):
        self.fetcher = AkshareFetcher(sleep_min=0.5, sleep_max=1.5)
        self.data_manager = DataFetcherManager()
        self.today = datetime.now().strftime('%Y-%m-%d')

    def get_main_indices(self) -> List[Dict]:
        """获取主要指数数据"""
        logger.info("获取主要指数数据...")
        indices = self.fetcher.get_main_indices(region="cn")
        if indices:
            logger.info(f"获取到 {len(indices)} 个指数")
            for idx in indices:
                logger.info(f"  {idx['name']}: {idx['current']:.2f} ({idx['change_pct']:+.2f}%)")
        return indices or []

    def get_market_stats(self) -> Dict:
        """获取市场涨跌统计"""
        logger.info("获取市场涨跌统计...")
        stats = self.fetcher.get_market_stats()
        if stats:
            logger.info(f"  上涨: {stats['up_count']} | 下跌: {stats['down_count']}")
            logger.info(f"  涨停: {stats['limit_up_count']} | 跌停: {stats['limit_down_count']}")
            logger.info(f"  成交额: {stats['total_amount']:.0f}亿")
        return stats or {}

    def get_sector_rankings(self) -> tuple:
        """获取板块涨跌榜"""
        logger.info("获取板块涨跌榜...")
        result = self.fetcher.get_sector_rankings(n=5)
        if result:
            top, bottom = result
            logger.info(f"  领涨板块: {[s['name'] for s in top]}")
            logger.info(f"  领跌板块: {[s['name'] for s in bottom]}")
            return top, bottom
        return [], []

    def get_limit_up_stocks(self) -> List[Dict]:
        """获取涨停个股数据"""
        logger.info("获取涨停个股数据...")
        try:
            import akshare as ak
            # 获取涨停股列表
            df = ak.stock_zt_pool_em(date=self.today.replace('-', ''))
            if df is not None and not df.empty:
                limit_ups = []
                for _, row in df.iterrows():
                    limit_ups.append({
                        'code': str(row.get('代码', '')),
                        'name': str(row.get('名称', '')),
                        'change_pct': float(row.get('涨停统计', 0) if row.get('涨停统计') else 0),
                        'reason': str(row.get('涨停原因类别', '')),
                    })
                logger.info(f"  获取到 {len(limit_ups)} 只涨停股")
                return limit_ups[:20]  # 返回前20只
        except Exception as e:
            logger.warning(f"获取涨停股失败: {e}")
        return []

    def get_stock_realtime(self, stock_codes: List[str]) -> List[Dict]:
        """获取自选股实时行情"""
        logger.info(f"获取 {len(stock_codes)} 只自选股实时行情...")
        results = []
        for code in stock_codes:
            try:
                quote = self.fetcher.get_realtime_quote(code)
                if quote:
                    results.append({
                        'code': quote.code,
                        'name': quote.name,
                        'price': quote.price,
                        'change_pct': quote.change_pct,
                        'change_amount': quote.change_amount,
                        'volume': quote.volume,
                        'amount': quote.amount,
                        'volume_ratio': quote.volume_ratio,
                        'turnover_rate': quote.turnover_rate,
                        'amplitude': quote.amplitude,
                        'pe_ratio': quote.pe_ratio,
                        'pb_ratio': quote.pb_ratio,
                        'total_mv': quote.total_mv,
                        'circ_mv': quote.circ_mv,
                    })
                    logger.info(f"  {quote.name}({code}): {quote.price} ({quote.change_pct:+.2f}%)")
                else:
                    logger.warning(f"  {code}: 未获取到数据")
                    results.append({'code': code, 'name': '未知', 'price': 0, 'change_pct': 0})
            except Exception as e:
                logger.error(f"  {code}: 获取失败 - {e}")
                results.append({'code': code, 'name': '获取失败', 'price': 0, 'change_pct': 0})
        return results

    def get_stock_history(self, stock_codes: List[str], days: int = 30) -> Dict[str, Any]:
        """获取自选股历史数据"""
        logger.info(f"获取自选股历史数据（{days}天）...")
        history_data = {}
        for code in stock_codes:
            try:
                df = self.fetcher.get_daily_data(code, days=days)
                if df is not None and not df.empty:
                    # 计算技术指标
                    df['ma5'] = df['close'].rolling(5).mean()
                    df['ma10'] = df['close'].rolling(10).mean()
                    df['ma20'] = df['close'].rolling(20).mean()
                    latest = df.iloc[-1]
                    history_data[code] = {
                        'latest_close': latest['close'],
                        'ma5': latest['ma5'],
                        'ma10': latest['ma10'],
                        'ma20': latest['ma20'],
                        'volume': latest['volume'],
                        'high': latest['high'],
                        'low': latest['low'],
                    }
            except Exception as e:
                logger.warning(f"  {code}: 历史数据获取失败 - {e}")
        return history_data

    def generate_report(
        self,
        indices: List[Dict],
        stats: Dict,
        top_sectors: List[Dict],
        bottom_sectors: List[Dict],
        limit_ups: List[Dict],
        stock_quotes: List[Dict],
        stock_history: Dict[str, Any],
    ) -> str:
        """生成晚间复盘报告"""
        now = datetime.now()
        date_str = now.strftime('%Y年%m月%d日')
        time_str = now.strftime('%H:%M')

        report = f"""# 📊 {date_str} A股晚间复盘

> 复盘时间: {time_str}

---

## 一、主要指数复盘

### 1. 指数表现

| 指数 | 最新点位 | 涨跌幅 | 成交额(亿) |
|------|----------|--------|-----------|
"""
        for idx in indices[:4]:
            arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
            amount_str = f"{idx['amount']/1e8:.0f}" if idx.get('amount') else "N/A"
            report += f"| {idx['name']} | {idx['current']:.2f} | {arrow} {idx['change_pct']:+.2f}% | {amount_str} |\n"

        report += f"""
### 2. 量能分析

- 两市成交额: **{stats.get('total_amount', 0):.0f}** 亿元
- 上涨家数: **{stats.get('up_count', 0)}** 家
- 下跌家数: **{stats.get('down_count', 0)}** 家
- 涨停家数: **{stats.get('limit_up_count', 0)}** 家
- 跌停家数: **{stats.get('limit_down_count', 0)}** 家

### 3. 大盘涨跌原因

"""
        # 根据指数涨跌情况分析原因
        sh_idx = next((i for i in indices if '上证' in i['name']), None)
        if sh_idx:
            if sh_idx['change_pct'] > 1:
                report += "- 今日大盘强势上涨，市场情绪积极，资金流入明显\n"
            elif sh_idx['change_pct'] > 0:
                report += "- 今日大盘小幅上涨，市场整体平稳，观望情绪较浓\n"
            elif sh_idx['change_pct'] > -1:
                report += "- 今日大盘小幅下跌，市场调整为主，板块轮动明显\n"
            else:
                report += "- 今日大盘明显下跌，市场避险情绪升温，资金流出明显\n"

        report += """
### 4. 资金流向

- 北向资金数据暂不可用（接口已废弃）
- 可通过两市成交额变化判断资金活跃度

---

## 二、板块表现复盘

### 1. 涨幅前5板块

| 板块名称 | 涨跌幅 | 可能原因 |
|----------|--------|----------|
"""
        for sector in top_sectors:
            report += f"| {sector['name']} | {sector['change_pct']:+.2f}% | 政策利好/资金流入/热点题材 |\n"

        report += """
### 2. 跌幅前5板块

| 板块名称 | 涨跌幅 | 可能原因 |
|----------|--------|----------|
"""
        for sector in bottom_sectors:
            report += f"| {sector['name']} | {sector['change_pct']:+.2f}% | 资金流出/获利回吐/行业调整 |\n"

        report += """
### 3. 板块轮动分析

"""
        if top_sectors and bottom_sectors:
            report += f"- 领涨板块主要集中在: **{top_sectors[0]['name']}** 等领域\n"
            report += f"- 领跌板块主要集中在: **{bottom_sectors[0]['name']}** 等领域\n"
            report += "- 板块轮动明显，资金在不同板块间流动\n"

        report += """
---

## 三、涨停个股复盘

### 1. 连板个股（近10日2连板以上）

"""
        # 从涨停股中筛选连板股
        multi_board = [s for s in limit_ups if s.get('change_pct', 0) >= 2]
        if multi_board:
            report += "| 股票代码 | 股票名称 | 连板数 | 涨停原因 |\n|----------|----------|--------|----------|\n"
            for s in multi_board[:10]:
                report += f"| {s['code']} | {s['name']} | {s['change_pct']}板 | {s['reason']} |\n"
        else:
            report += "- 今日暂无明显连板个股\n"

        report += """
### 2. 首板涨停

"""
        first_board = [s for s in limit_ups if s.get('change_pct', 0) == 1 or not s.get('change_pct')]
        if first_board:
            report += "| 股票代码 | 股票名称 | 涨停原因 |\n|----------|----------|----------|\n"
            for s in first_board[:10]:
                report += f"| {s['code']} | {s['name']} | {s['reason']} |\n"
        else:
            report += "- 涨停股数据获取失败或今日无涨停股\n"

        report += """
### 3. 市场龙头

"""
        if limit_ups:
            # 找出涨幅最高的作为龙头
            top_stock = limit_ups[0] if limit_ups else None
            if top_stock:
                report += f"- 今日市场关注焦点: **{top_stock['name']}({top_stock['code']})**\n"
                report += f"- 涨停原因: {top_stock['reason']}\n"

        report += """
### 4. 热门概念

"""
        # 从涨停原因中提取热门概念
        concepts = set()
        for s in limit_ups:
            reason = s.get('reason', '')
            if reason:
                concepts.add(reason)
        if concepts:
            top_concepts = list(concepts)[:3]
            for i, concept in enumerate(top_concepts, 1):
                report += f"{i}. **{concept}**\n"
        else:
            report += "- 暂无明确热门概念\n"

        report += """
---

## 四、个人持仓分析（17只自选股）

"""
        # 按涨跌幅排序
        sorted_quotes = sorted(stock_quotes, key=lambda x: x.get('change_pct', 0), reverse=True)

        report += "| 股票代码 | 股票名称 | 最新价 | 涨跌幅 | 量比 | 换手率 | 技术判断 | 明日建议 |\n"
        report += "|----------|----------|--------|--------|------|--------|----------|----------|\n"

        for quote in sorted_quotes:
            code = quote['code']
            name = quote.get('name', '未知')
            price = quote.get('price', 0)
            change_pct = quote.get('change_pct', 0)
            volume_ratio = quote.get('volume_ratio', 0) or 0
            turnover_rate = quote.get('turnover_rate', 0) or 0

            # 技术判断
            history = stock_history.get(code, {})
            tech_judge = self._analyze_technical(quote, history)

            # 明日建议
            advice = self._generate_advice(quote, history)

            report += f"| {code} | {name} | {price:.2f} | {change_pct:+.2f}% | {volume_ratio:.2f} | {turnover_rate:.2f}% | {tech_judge} | {advice} |\n"

        report += """
---

## 五、次日关注方向

### 1. 大盘预判

"""
        sh_idx = next((i for i in indices if '上证' in i['name']), None)
        if sh_idx:
            current = sh_idx['current']
            # 简单的支撑压力位估算
            support = current * 0.98
            pressure = current * 1.02
            report += f"- **支撑位**: {support:.2f} 点附近\n"
            report += f"- **压力位**: {pressure:.2f} 点附近\n"

            if sh_idx['change_pct'] > 0:
                report += "- 预判: 大盘有望继续震荡上行，关注量能配合\n"
            else:
                report += "- 预判: 大盘可能继续调整，关注支撑位支撑力度\n"

        report += """
### 2. 热点预测

"""
        if top_sectors:
            report += f"- 可能热点板块: **{top_sectors[0]['name']}**、**{top_sectors[1]['name'] if len(top_sectors) > 1 else '其他'}**\n"
            report += "- 关注板块轮动机会，把握资金流向\n"

        report += """
### 3. 股票池更新

"""
        # 挑选出表现较好的股票
        good_stocks = [q for q in stock_quotes if q.get('change_pct', 0) > 0]
        bad_stocks = [q for q in stock_quotes if q.get('change_pct', 0) < -3]

        if good_stocks:
            report += f"- 表现较好: {', '.join([q['name'] for q in good_stocks[:3]])}\n"
        if bad_stocks:
            report += f"- 需要关注: {', '.join([q['name'] for q in bad_stocks[:3]])} (跌幅较大)\n"

        report += """
### 4. 操作策略

- **仓位管理**: 建议保持适中仓位，不宜过度激进
- **买卖建议**: 
  - 涨幅较大股票可考虑减仓锁定利润
  - 跌幅较大且基本面良好的股票可考虑逢低布局
  - 关注量比和换手率变化，把握资金动向
- **风险提示**: 市场有风险，投资需谨慎。以上建议仅供参考，不构成投资建议。

---

*本报告由AI自动生成，数据来源于公开市场数据，仅供参考。*
"""
        return report

    def _analyze_technical(self, quote: Dict, history: Dict) -> str:
        """分析技术形态"""
        change_pct = quote.get('change_pct', 0)
        volume_ratio = quote.get('volume_ratio', 0) or 0

        if not history:
            return "数据不足"

        ma5 = history.get('ma5', 0)
        ma10 = history.get('ma10', 0)
        ma20 = history.get('ma20', 0)
        latest_close = history.get('latest_close', 0)

        # 判断均线排列
        if ma5 > ma10 > ma20:
            trend = "多头排列"
        elif ma5 < ma10 < ma20:
            trend = "空头排列"
        else:
            trend = "震荡整理"

        # 判断量能
        if volume_ratio > 2:
            volume_status = "放量"
        elif volume_ratio < 0.5:
            volume_status = "缩量"
        else:
            volume_status = "量能正常"

        return f"{trend}/{volume_status}"

    def _generate_advice(self, quote: Dict, history: Dict) -> str:
        """生成操作建议"""
        change_pct = quote.get('change_pct', 0)
        volume_ratio = quote.get('volume_ratio', 0) or 0

        if change_pct > 5:
            return "涨幅较大，注意风险"
        elif change_pct > 2:
            return "表现较好，可持有"
        elif change_pct > 0:
            return "小幅上涨，观望"
        elif change_pct > -2:
            return "小幅调整，观望"
        elif change_pct > -5:
            return "跌幅较大，关注支撑"
        else:
            return "跌幅明显，谨慎操作"

    def run(self, stock_codes: List[str]) -> str:
        """执行完整复盘流程"""
        logger.info("=" * 60)
        logger.info("开始A股晚间复盘分析")
        logger.info("=" * 60)

        # 1. 获取主要指数
        indices = self.get_main_indices()

        # 2. 获取市场统计
        stats = self.get_market_stats()

        # 3. 获取板块涨跌榜
        top_sectors, bottom_sectors = self.get_sector_rankings()

        # 4. 获取涨停股
        limit_ups = self.get_limit_up_stocks()

        # 5. 获取自选股实时行情
        stock_quotes = self.get_stock_realtime(stock_codes)

        # 6. 获取自选股历史数据
        stock_history = self.get_stock_history(stock_codes, days=30)

        # 7. 生成报告
        report = self.generate_report(
            indices, stats, top_sectors, bottom_sectors,
            limit_ups, stock_quotes, stock_history
        )

        logger.info("=" * 60)
        logger.info("A股晚间复盘分析完成")
        logger.info("=" * 60)

        return report


def main():
    """主函数"""
    # 自选股列表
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

    analyzer = EveningReviewAnalyzer()
    report = analyzer.run(stock_codes)

    # 保存报告
    logs_dir = Path('/workspace/logs')
    logs_dir.mkdir(parents=True, exist_ok=True)

    date_str = datetime.now().strftime('%Y%m%d')
    report_file = logs_dir / f'晚间复盘_{date_str}.md'

    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)

    logger.info(f"报告已保存: {report_file}")

    return report


if __name__ == '__main__':
    main()