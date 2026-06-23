#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘脚本（简化版）
直接使用 akshare API 获取数据，不依赖项目复杂结构
"""

import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s',
)
logger = logging.getLogger(__name__)

# Import akshare directly
try:
    import akshare as ak
    import pandas as pd
    import requests
    logger.info("akshare 版本: %s", ak.__version__)
except ImportError as e:
    logger.error("请安装依赖: pip install akshare pandas requests")
    sys.exit(1)


class SimpleEveningReview:
    """简化版晚间复盘"""

    def __init__(self):
        self.today = datetime.now().strftime('%Y%m%d')
        self.today_fmt = datetime.now().strftime('%Y年%m月%d日')

    def get_indices(self) -> List[Dict]:
        """获取主要指数"""
        logger.info("获取主要指数...")
        indices = []
        try:
            # 使用新浪指数接口
            df = ak.stock_zh_index_spot_sina()
            if df is not None and not df.empty:
                # 主要指数代码
                index_map = {
                    'sh000001': '上证指数',
                    'sz399001': '深证成指',
                    'sz399006': '创业板指',
                    'sh000688': '科创50',
                }
                for code, name in index_map.items():
                    row = df[df['代码'] == code]
                    if not row.empty:
                        r = row.iloc[0]
                        current = float(r.get('最新价', 0))
                        prev_close = float(r.get('昨收', 0))
                        change = current - prev_close
                        change_pct = (change / prev_close * 100) if prev_close > 0 else 0
                        indices.append({
                            'code': code,
                            'name': name,
                            'current': current,
                            'change': change,
                            'change_pct': change_pct,
                            'amount': float(r.get('成交额', 0)),
                        })
                        logger.info(f"  {name}: {current:.2f} ({change_pct:+.2f}%)")
        except Exception as e:
            logger.warning(f"获取指数失败: {e}")
        return indices

    def get_market_stats(self) -> Dict:
        """获取市场涨跌统计"""
        logger.info("获取市场涨跌统计...")
        stats = {}
        try:
            df = ak.stock_zh_a_spot_em()
            if df is not None and not df.empty:
                # 统计涨跌
                df['涨跌幅'] = pd.to_numeric(df['涨跌幅'], errors='coerce')
                stats['up_count'] = len(df[df['涨跌幅'] > 0])
                stats['down_count'] = len(df[df['涨跌幅'] < 0])
                stats['flat_count'] = len(df[df['涨跌幅'] == 0])
                stats['limit_up_count'] = len(df[df['涨跌幅'] >= 9.9])
                stats['limit_down_count'] = len(df[df['涨跌幅'] <= -9.9])
                # 成交额
                df['成交额'] = pd.to_numeric(df['成交额'], errors='coerce')
                stats['total_amount'] = df['成交额'].sum() / 1e8  # 亿元
                logger.info(f"  上涨: {stats['up_count']} | 下跌: {stats['down_count']}")
                logger.info(f"  涨停: {stats['limit_up_count']} | 跌停: {stats['limit_down_count']}")
                logger.info(f"  成交额: {stats['total_amount']:.0f}亿")
        except Exception as e:
            logger.warning(f"获取市场统计失败: {e}")
        return stats

    def get_sector_rankings(self) -> tuple:
        """获取板块涨跌榜"""
        logger.info("获取板块涨跌榜...")
        top_sectors = []
        bottom_sectors = []
        try:
            df = ak.stock_board_industry_name_em()
            if df is not None and not df.empty:
                df['涨跌幅'] = pd.to_numeric(df['涨跌幅'], errors='coerce')
                df = df.dropna(subset=['涨跌幅'])
                # 涨幅前5
                top = df.nlargest(5, '涨跌幅')
                for _, r in top.iterrows():
                    top_sectors.append({
                        'name': r['板块名称'],
                        'change_pct': r['涨跌幅'],
                    })
                # 跌幅前5
                bottom = df.nsmallest(5, '涨跌幅')
                for _, r in bottom.iterrows():
                    bottom_sectors.append({
                        'name': r['板块名称'],
                        'change_pct': r['涨跌幅'],
                    })
                logger.info(f"  领涨: {[s['name'] for s in top_sectors]}")
                logger.info(f"  领跌: {[s['name'] for s in bottom_sectors]}")
        except Exception as e:
            logger.warning(f"获取板块排行失败: {e}")
        return top_sectors, bottom_sectors

    def get_limit_up_stocks(self) -> List[Dict]:
        """获取涨停股"""
        logger.info("获取涨停股...")
        limit_ups = []
        try:
            df = ak.stock_zt_pool_em(date=self.today)
            if df is not None and not df.empty:
                for _, r in df.iterrows():
                    limit_ups.append({
                        'code': str(r.get('代码', '')),
                        'name': str(r.get('名称', '')),
                        'change_pct': float(r.get('涨停统计', 0) if r.get('涨停统计') else 1),
                        'reason': str(r.get('涨停原因类别', '未知')),
                    })
                logger.info(f"  获取到 {len(limit_ups)} 只涨停股")
        except Exception as e:
            logger.warning(f"获取涨停股失败: {e}")
        return limit_ups[:20]

    def get_stock_quotes(self, codes: List[str]) -> List[Dict]:
        """获取自选股实时行情"""
        logger.info(f"获取 {len(codes)} 只自选股行情...")
        quotes = []
        try:
            # 批量获取
            df = ak.stock_zh_a_spot_em()
            if df is not None and not df.empty:
                for code in codes:
                    row = df[df['代码'] == code]
                    if not row.empty:
                        r = row.iloc[0]
                        quotes.append({
                            'code': code,
                            'name': str(r.get('名称', '')),
                            'price': float(r.get('最新价', 0)),
                            'change_pct': float(r.get('涨跌幅', 0)),
                            'change_amount': float(r.get('涨跌额', 0)),
                            'volume': float(r.get('成交量', 0)),
                            'amount': float(r.get('成交额', 0)),
                            'volume_ratio': float(r.get('量比', 0) if r.get('量比') else 0),
                            'turnover_rate': float(r.get('换手率', 0) if r.get('换手率') else 0),
                            'amplitude': float(r.get('振幅', 0) if r.get('振幅') else 0),
                            'pe_ratio': float(r.get('市盈率-动态', 0) if r.get('市盈率-动态') else 0),
                            'pb_ratio': float(r.get('市净率', 0) if r.get('市净率') else 0),
                            'total_mv': float(r.get('总市值', 0) if r.get('总市值') else 0),
                            'circ_mv': float(r.get('流通市值', 0) if r.get('流通市值') else 0),
                        })
                        logger.info(f"  {r.get('名称', '')}({code}): {r.get('最新价', 0)} ({r.get('涨跌幅', 0):+.2f}%)")
                    else:
                        quotes.append({'code': code, 'name': '未找到', 'price': 0, 'change_pct': 0})
                        logger.warning(f"  {code}: 未找到")
        except Exception as e:
            logger.error(f"获取自选股行情失败: {e}")
        return quotes

    def generate_report(
        self,
        indices: List[Dict],
        stats: Dict,
        top_sectors: List[Dict],
        bottom_sectors: List[Dict],
        limit_ups: List[Dict],
        stock_quotes: List[Dict],
    ) -> str:
        """生成复盘报告"""
        now = datetime.now()
        time_str = now.strftime('%H:%M')

        report = f"""# 📊 {self.today_fmt} A股晚间复盘

> 复盘时间: {time_str}

---

## 一、主要指数复盘

### 1. 指数表现

| 指数 | 最新点位 | 涨跌幅 | 成交额(亿) |
|------|----------|--------|-----------|
"""
        for idx in indices:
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
            top_stock = limit_ups[0]
            report += f"- 今日市场关注焦点: **{top_stock['name']}({top_stock['code']})**\n"
            report += f"- 涨停原因: {top_stock['reason']}\n"

        report += """
### 4. 热门概念

"""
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
            tech_judge = self._analyze_technical(quote)

            # 明日建议
            advice = self._generate_advice(quote)

            report += f"| {code} | {name} | {price:.2f} | {change_pct:+.2f}% | {volume_ratio:.2f} | {turnover_rate:.2f}% | {tech_judge} | {advice} |\n"

        report += """
---

## 五、次日关注方向

### 1. 大盘预判

"""
        sh_idx = next((i for i in indices if '上证' in i['name']), None)
        if sh_idx:
            current = sh_idx['current']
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

    def _analyze_technical(self, quote: Dict) -> str:
        """技术判断"""
        change_pct = quote.get('change_pct', 0)
        volume_ratio = quote.get('volume_ratio', 0) or 0

        if volume_ratio > 2:
            volume_status = "放量"
        elif volume_ratio < 0.5:
            volume_status = "缩量"
        else:
            volume_status = "量能正常"

        if change_pct > 3:
            trend = "强势上涨"
        elif change_pct > 0:
            trend = "小幅上涨"
        elif change_pct > -3:
            trend = "小幅调整"
        else:
            trend = "明显下跌"

        return f"{trend}/{volume_status}"

    def _generate_advice(self, quote: Dict) -> str:
        """操作建议"""
        change_pct = quote.get('change_pct', 0)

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
        """执行复盘"""
        logger.info("=" * 60)
        logger.info("开始A股晚间复盘分析")
        logger.info("=" * 60)

        # 1. 指数
        indices = self.get_indices()
        time.sleep(1)

        # 2. 市场统计
        stats = self.get_market_stats()
        time.sleep(1)

        # 3. 板块排行
        top_sectors, bottom_sectors = self.get_sector_rankings()
        time.sleep(1)

        # 4. 涨停股
        limit_ups = self.get_limit_up_stocks()
        time.sleep(1)

        # 5. 自选股
        stock_quotes = self.get_stock_quotes(stock_codes)

        # 6. 生成报告
        report = self.generate_report(
            indices, stats, top_sectors, bottom_sectors,
            limit_ups, stock_quotes
        )

        logger.info("=" * 60)
        logger.info("A股晚间复盘分析完成")
        logger.info("=" * 60)

        return report


def main():
    """主函数"""
    # 自选股列表
    stock_codes = [
        '600519', '300750', '002594', '000601', '600666',
        '601857', '601015', '600815', '002490', '600095',
        '002840', '000735', '300059', '600313',
        '600900', '601868', '002015',
    ]

    analyzer = SimpleEveningReview()
    report = analyzer.run(stock_codes)

    # 保存报告
    logs_dir = Path('/workspace/logs')
    logs_dir.mkdir(parents=True, exist_ok=True)

    date_str = datetime.now().strftime('%Y%m%d')
    report_file = logs_dir / f'晚间复盘_{date_str}.md'

    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)

    logger.info(f"报告已保存: {report_file}")
    print(f"\n报告内容预览:\n{report[:500]}...")

    return report


if __name__ == '__main__':
    main()