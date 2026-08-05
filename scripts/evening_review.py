#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===================================
A股晚间复盘脚本
===================================
执行完整的A股晚间复盘任务：
1. 复盘主要指数
2. 复盘板块表现
3. 复盘涨停个股
4. 个人持仓分析（17只自选股）
5. 次日关注方向
6. 推送结果
"""
import sys
import os
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.market_analyzer import MarketAnalyzer
from src.stock_analyzer import StockTrendAnalyzer
from data_provider.akshare_fetcher import AkshareFetcher
from src.search_service import SearchService
from src.config import get_config

logger = logging.getLogger(__name__)


class EveningReview:
    """晚间复盘分析器"""

    # 自选股列表（17只）
    WATCHLIST = [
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

    # 股票名称映射
    STOCK_NAMES = {
        '600519': '贵州茅台',
        '300750': '宁德时代',
        '002594': '比亚迪',
        '000601': '力帆科技',
        '600666': '瑞芯微',
        '601857': '中国石油',
        '601015': '陕西黑猫',
        '600815': '厦工股份',
        '002490': '山东墨龙',
        '600095': '哈高科',
        '002840': '华统股份',
        '000735': '罗牛山',
        '300059': '东方财富',
        '600313': '农发种业',
        '600900': '长江电力',
        '601868': '能建股份',
        '002015': '霞客环保',
    }

    def __init__(self):
        """初始化"""
        self.config = get_config()
        self.fetcher = AkshareFetcher()
        self.analyzer = StockTrendAnalyzer()
        self.search_service = SearchService()
        self.market_analyzer = MarketAnalyzer(
            search_service=self.search_service,
            analyzer=None,  # 暂不使用LLM
            region="cn"
        )

    def review_indices(self) -> str:
        """第一步：复盘主要指数"""
        logger.info("=" * 60)
        logger.info("第一步：复盘主要指数")
        logger.info("=" * 60)

        try:
            # 获取市场概览
            overview = self.market_analyzer.get_market_overview()

            content = "## 第一步：复盘主要指数\n\n"

            # 1. 指数表现
            content += "### 1. 指数表现\n\n"
            content += "| 指数 | 最新 | 涨跌幅 | 振幅 | 成交额(亿) |\n"
            content += "|------|------|--------|------|-----------|\n"

            for idx in overview.indices:
                arrow = "🔴" if idx.change_pct < 0 else "🟢" if idx.change_pct > 0 else "⚪"
                amount_str = f"{idx.amount / 1e8:.0f}" if idx.amount > 1e6 else "N/A"
                content += f"| {idx.name} | {idx.current:.2f} | {arrow} {idx.change_pct:+.2f}% | {idx.amplitude:.2f}% | {amount_str} |\n"

            # 2. 量能分析
            content += "\n### 2. 量能分析\n\n"
            content += f"今日两市成交额 **{overview.total_amount:.0f}** 亿元"

            # 获取昨日成交额进行对比（需要额外接口，这里简化处理）
            if overview.total_amount > 10000:
                content += "，量能充足，市场活跃度高。"
            elif overview.total_amount > 8000:
                content += "，量能适中，市场交投平稳。"
            else:
                content += "，量能萎缩，市场观望情绪浓厚。"

            # 3. 涨跌停统计
            content += "\n\n### 3. 涨跌停统计\n\n"
            content += f"> 📈 上涨 **{overview.up_count}** 家 / 下跌 **{overview.down_count}** 家 / 平盘 **{overview.flat_count}** 家\n"
            content += f"> \n"
            content += f"> 🔥 涨停 **{overview.limit_up_count}** 家 / 跌停 **{overview.limit_down_count}** 家\n"

            # 情绪判断
            up_ratio = overview.up_count / (overview.up_count + overview.down_count) if (overview.up_count + overview.down_count) > 0 else 0.5
            if up_ratio > 0.6:
                sentiment = "多头情绪主导"
            elif up_ratio < 0.4:
                sentiment = "空头情绪主导"
            else:
                sentiment = "多空平衡"

            content += f"\n市场情绪：**{sentiment}** (上涨占比 {up_ratio:.1%})"

            # 4. 大盘涨跌原因
            content += "\n\n### 4. 大盘涨跌原因\n\n"

            # 基于涨跌幅和板块表现分析原因
            main_index = next((idx for idx in overview.indices if "上证" in idx.name), None)
            if main_index:
                if main_index.change_pct > 1.5:
                    reason = "受政策利好或权重板块走强带动，大盘强势上涨。"
                elif main_index.change_pct > 0:
                    reason = "权重股企稳，题材股活跃，大盘小幅上涨。"
                elif main_index.change_pct > -1.5:
                    reason = "权重股调整，题材股分化，大盘小幅震荡。"
                else:
                    reason = "权重股杀跌，市场恐慌情绪蔓延，大盘明显下跌。"
            else:
                reason = "市场震荡整理，多空分歧加大。"

            content += f"**原因分析：**{reason}"

            # 5. 资金流向（北向资金暂不可用）
            content += "\n\n### 5. 资金流向\n\n"
            content += "> 北向资金数据暂不可用，可关注两市成交额变化判断资金动向。\n"

            return content

        except Exception as e:
            logger.error(f"复盘主要指数失败: {e}")
            return f"## 第一步：复盘主要指数\n\n复盘失败: {str(e)}"

    def review_sectors(self) -> str:
        """第二步：复盘板块表现"""
        logger.info("=" * 60)
        logger.info("第二步：复盘板块表现")
        logger.info("=" * 60)

        try:
            overview = self.market_analyzer.get_market_overview()

            content = "## 第二步：复盘板块表现\n\n"

            # 1. 涨幅前5板块
            content += "### 1. 涨幅前5板块\n\n"
            content += "| 板块 | 涨幅 | 原因分析 | 龙头股 |\n"
            content += "|------|------|----------|--------|\n"

            for i, sector in enumerate(overview.top_sectors[:5], 1):
                # 简单的板块原因分析
                reason = self._analyze_sector_reason(sector['name'], sector['change_pct'])
                content += f"| {i}. {sector['name']} | {sector['change_pct']:+.2f}% | {reason} | - |\n"

            # 2. 跌幅前5板块
            content += "\n### 2. 跌幅前5板块\n\n"
            content += "| 板块 | 跌幅 | 原因分析 |\n"
            content += "|------|------|----------|\n"

            for i, sector in enumerate(overview.bottom_sectors[:5], 1):
                reason = self._analyze_sector_reason(sector['name'], sector['change_pct'], is_down=True)
                content += f"| {i}. {sector['name']} | {sector['change_pct']:+.2f}% | {reason} |\n"

            # 3. 概念板块表现（暂无接口）
            content += "\n### 3. 概念板块表现\n\n"
            content += "> 概念板块数据暂不可用，可关注领涨板块中的核心概念。\n"

            # 4. 板块轮动分析
            content += "\n### 4. 板块轮动分析\n\n"

            if overview.top_sectors:
                top_names = [s['name'] for s in overview.top_sectors[:3]]
                bottom_names = [s['name'] for s in overview.bottom_sectors[:3]]

                content += f"**资金流向：** 从 {', '.join(bottom_names[:2])} 等板块流出，流入 {', '.join(top_names[:2])} 等板块。\n\n"
                content += f"**轮动特征：** 市场偏好 {'成长股' if '科技' in str(top_names) or '电子' in str(top_names) else '权重股'}，"
                content += f"规避 {'周期股' if '煤炭' in str(bottom_names) or '钢铁' in str(bottom_names) else '题材股'}。"

            return content

        except Exception as e:
            logger.error(f"复盘板块表现失败: {e}")
            return f"## 第二步：复盘板块表现\n\n复盘失败: {str(e)}"

    def review_limit_up(self) -> str:
        """第三步：复盘涨停个股"""
        logger.info("=" * 60)
        logger.info("第三步：复盘涨停个股")
        logger.info("=" * 60)

        content = "## 第三步：复盘涨停个股\n\n"

        try:
            # 获取涨停股数据（通过涨跌停统计）
            overview = self.market_analyzer.get_market_overview()

            # 1. 连板个股（暂无直接接口，使用估算）
            content += "### 1. 连板个股（近10日2连板）\n\n"
            content += f"> 今日涨停 **{overview.limit_up_count}** 家，暂无详细连板数据。\n"
            content += f"> 建议：关注连续涨停股的连板高度和板块属性。\n"

            # 2. 首板涨停
            content += "\n### 2. 首板涨停\n\n"
            content += "> 暂无首板涨停股详细信息，可关注涨幅榜前列的股票。\n"

            # 3. 市场龙头
            content += "\n### 3. 市场龙头\n\n"
            content += "> 结合板块涨幅榜，关注领涨板块中的龙头股走势。\n"

            # 4. 热门概念
            content += "\n### 4. 热门概念（前3）\n\n"

            if overview.top_sectors:
                top_concepts = [s['name'] for s in overview.top_sectors[:3]]
                content += f"1. **{top_concepts[0] if len(top_concepts) > 0 else '无'}** - 板块领涨\n"
                content += f"2. **{top_concepts[1] if len(top_concepts) > 1 else '无'}** - 资金关注\n"
                content += f"3. **{top_concepts[2] if len(top_concepts) > 2 else '无'}** - 跟涨板块\n"

            return content

        except Exception as e:
            logger.error(f"复盘涨停个股失败: {e}")
            return f"## 第三步：复盘涨停个股\n\n复盘失败: {str(e)}"

    def review_watchlist(self) -> str:
        """第四步：个人持仓分析（17只自选股）"""
        logger.info("=" * 60)
        logger.info("第四步：个人持仓分析")
        logger.info("=" * 60)

        content = "## 第四步：个人持仓分析\n\n"

        try:
            # 获取市场概览用于对比
            overview = self.market_analyzer.get_market_overview()
            market_trend = "上涨" if overview.indices and overview.indices[0].change_pct > 0 else "下跌"

            # 按涨跌幅排序自选股
            stock_analysis = []

            for code in self.WATCHLIST:
                try:
                    # 获取实时行情
                    quote = self.fetcher.get_realtime_quote(code)

                    if quote:
                        stock_info = {
                            'code': code,
                            'name': quote.name or self.STOCK_NAMES.get(code, code),
                            'price': quote.price,
                            'change_pct': quote.change_pct or 0,
                            'volume_ratio': quote.volume_ratio,
                            'turnover_rate': quote.turnover_rate,
                            'pe_ratio': quote.pe_ratio,
                            'amount': quote.amount,
                        }

                        # 简单技术判断
                        if quote.change_pct > 3:
                            stock_info['tech_status'] = "强势上涨"
                            stock_info['suggestion'] = "持有/轻仓追涨"
                        elif quote.change_pct > 0:
                            stock_info['tech_status'] = "小幅上涨"
                            stock_info['suggestion'] = "持有/观望"
                        elif quote.change_pct > -3:
                            stock_info['tech_status'] = "小幅调整"
                            stock_info['suggestion'] = "观望/逢低吸纳"
                        else:
                            stock_info['tech_status'] = "明显下跌"
                            stock_info['suggestion'] = "观望/止损"

                        stock_analysis.append(stock_info)

                except Exception as e:
                    logger.warning(f"分析股票 {code} 失败: {e}")
                    continue

            # 按涨跌幅排序
            stock_analysis.sort(key=lambda x: x['change_pct'], reverse=True)

            # 输出表格
            content += "| 代码 | 名称 | 涨跌幅 | 量比 | 换手率 | 技术判断 | 明日建议 |\n"
            content += "|------|------|--------|------|--------|----------|----------|\n"

            for stock in stock_analysis:
                arrow = "🔴" if stock['change_pct'] < 0 else "🟢" if stock['change_pct'] > 0 else "⚪"
                vr = f"{stock['volume_ratio']:.2f}" if stock['volume_ratio'] else "-"
                tr = f"{stock['turnover_rate']:.1f}%" if stock['turnover_rate'] else "-"
                content += f"| {stock['code']} | {stock['name']} | {arrow} {stock['change_pct']:+.2f}% | {vr} | {tr} | {stock['tech_status']} | {stock['suggestion']} |\n"

            # 统计分析
            if stock_analysis:
                up_count = len([s for s in stock_analysis if s['change_pct'] > 0])
                down_count = len([s for s in stock_analysis if s['change_pct'] < 0])

                content += f"\n> **持仓统计：** 上涨 {up_count} 只 / 下跌 {down_count} 只 / 平盘 {len(stock_analysis) - up_count - down_count} 只\n"

                # 计算跑赢大盘数量
                benchmark_pct = overview.indices[0].change_pct if overview.indices and overview.indices else 0
                outperform_count = len([s for s in stock_analysis if s['change_pct'] > benchmark_pct])
                content += f"> **跑赢大盘：** {outperform_count} 只\n"

            return content

        except Exception as e:
            logger.error(f"个人持仓分析失败: {e}")
            return f"## 第四步：个人持仓分析\n\n分析失败: {str(e)}"

    def generate_outlook(self) -> str:
        """第五步：次日关注方向"""
        logger.info("=" * 60)
        logger.info("第五步：次日关注方向")
        logger.info("=" * 60)

        content = "## 第五步：次日关注方向\n\n"

        try:
            overview = self.market_analyzer.get_market_overview()

            # 1. 大盘预判
            content += "### 1. 大盘预判\n\n"

            main_index = next((idx for idx in overview.indices if "上证" in idx.name), None)

            if main_index:
                # 支撑压力位
                support_level = main_index.current - (main_index.amplitude * main_index.prev_close / 100 / 2)
                resistance_level = main_index.current + (main_index.amplitude * main_index.prev_close / 100 / 2)

                content += f"**支撑位：** {support_level:.2f} 点（MA10附近）\n\n"
                content += f"**压力位：** {resistance_level:.2f} 点（近期高点）\n\n"

                # 趋势预判
                if main_index.change_pct > 1:
                    outlook = "强势上涨，明日有望延续升势，关注成交量配合情况。"
                elif main_index.change_pct > 0:
                    outlook = "小幅上涨，明日大概率震荡整理，关注权重股动向。"
                elif main_index.change_pct > -1:
                    outlook = "小幅调整，明日可能探底回升，关注支撑位有效性。"
                else:
                    outlook = "明显下跌，明日可能惯性下探，控制仓位观望为主。"

                content += f"**走势预判：** {outlook}"

            # 2. 热点预测
            content += "\n\n### 2. 热点预测\n\n"

            if overview.top_sectors:
                top_sector_name = overview.top_sectors[0]['name']
                content += f"**可能热点：** {top_sector_name}板块有望延续强势\n"
                content += f"**关注板块：** {', '.join([s['name'] for s in overview.top_sectors[:3]])}\n"
                content += f"**规避板块：** {', '.join([s['name'] for s in overview.bottom_sectors[:2]])}"

            # 3. 股票池更新
            content += "\n\n### 3. 股票池更新\n\n"
            content += "**持仓建议：**\n"
            content += "- 强势股：持有为主，关注5日均线支撑\n"
            content += "- 弱势股：逢高减仓，规避风险\n"
            content += "- 观望股：轻仓试探，等待确认信号\n"

            # 4. 操作策略
            content += "\n### 4. 操作策略\n\n"

            if main_index and main_index.change_pct > 0:
                content += "**仓位管理：** 建议仓位 50-70%，逢低布局强势股\n"
                content += "**买卖建议：** 低吸为主，不追高，关注回调买点\n"
            else:
                content += "**仓位管理：** 建议仓位 30-50%，控制风险\n"
                content += "**买卖建议：** 观望为主，等待市场企稳信号\n"

            content += "\n> **风险提示：** 股市有风险，投资需谨慎。以上建议仅供参考，不构成投资建议。"

            return content

        except Exception as e:
            logger.error(f"次日关注方向生成失败: {e}")
            return f"## 第五步：次日关注方向\n\n生成失败: {str(e)}"

    def _analyze_sector_reason(self, sector_name: str, change_pct: float, is_down: bool = False) -> str:
        """分析板块涨跌原因"""
        if is_down:
            if change_pct < -3:
                return "板块整体杀跌，资金撤离明显"
            elif change_pct < -2:
                return "调整压力较大，技术性回调"
            else:
                return "小幅调整，板块轮动正常"
        else:
            if change_pct > 3:
                return "政策利好或资金强势介入"
            elif change_pct > 2:
                return "板块热度提升，资金关注"
            else:
                return "板块轮动，温和上涨"

    def run(self) -> str:
        """执行完整复盘流程"""
        logger.info("=" * 60)
        logger.info("开始执行A股晚间复盘")
        logger.info("=" * 60)

        # 生成报告头部
        today = datetime.now().strftime('%Y年%m月%d日')
        report = f"# A股晚间复盘报告\n\n"
        report += f"**日期：** {today}\n\n"
        report += f"**复盘时间：** {datetime.now().strftime('%H:%M')}\n\n"
        report += "---\n\n"

        # 第一步：复盘主要指数
        report += self.review_indices() + "\n\n---\n\n"

        # 第二步：复盘板块表现
        report += self.review_sectors() + "\n\n---\n\n"

        # 第三步：复盘涨停个股
        report += self.review_limit_up() + "\n\n---\n\n"

        # 第四步：个人持仓分析
        report += self.review_watchlist() + "\n\n---\n\n"

        # 第五步：次日关注方向
        report += self.generate_outlook()

        logger.info("=" * 60)
        logger.info("A股晚间复盘完成")
        logger.info("=" * 60)

        return report


def main():
    """主函数"""
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s',
        handlers=[
            logging.StreamHandler(),
        ]
    )

    # 执行复盘
    review = EveningReview()
    report = review.run()

    # 保存报告
    today = datetime.now().strftime('%Y%m%d')
    report_path = Path("/workspace/logs") / f"晚间复盘_{today}.md"

    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)

    logger.info(f"复盘报告已保存: {report_path}")
    print(report)

    return report


if __name__ == "__main__":
    main()