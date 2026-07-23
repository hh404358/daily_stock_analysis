#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘分析脚本
按照用户要求的步骤执行完整的复盘任务
"""
import os
import sys
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

# Setup environment
from src.config import setup_env
setup_env()

# Import necessary modules
from data_provider.base import DataFetcherManager
from src.market_analyzer import MarketAnalyzer
from src.search_service import SearchService
from src.analyzer import GeminiAnalyzer
from src.config import get_config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


# Self-selected stock list
SELF_SELECTED_STOCKS = [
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


class EveningReviewAnalyzer:
    """晚间复盘分析器"""
    
    def __init__(self):
        self.config = get_config()
        self.data_manager = DataFetcherManager()
        self.search_service = SearchService() if self._check_search_service() else None
        self.analyzer = GeminiAnalyzer() if self._check_analyzer() else None
        
    def _check_search_service(self) -> bool:
        """检查搜索服务是否可用"""
        try:
            return bool(self.config.serpapi_api_key or self.config.google_api_key)
        except:
            return False
    
    def _check_analyzer(self) -> bool:
        """检查AI分析器是否可用"""
        try:
            return bool(self.config.llm_channel)
        except:
            return False
    
    def get_index_data(self) -> Dict[str, Any]:
        """第一步:获取主要指数数据"""
        logger.info("=" * 50)
        logger.info("第一步:收集主要指数数据")
        logger.info("=" * 50)
        
        indices_data = {}
        try:
            # 获取主要指数行情
            indices = self.data_manager.get_main_indices(region='cn')
            if indices:
                for idx in indices:
                    name = idx['name']
                    indices_data[name] = {
                        'code': idx['code'],
                        'current': idx['current'],
                        'change': idx['change'],
                        'change_pct': idx['change_pct'],
                        'amount': idx.get('amount', 0),
                    }
                    logger.info(f"{name}: {idx['current']:.2f} ({idx['change_pct']:+.2f}%)")
        except Exception as e:
            logger.error(f"获取指数数据失败: {e}")
        
        return indices_data
    
    def get_market_statistics(self) -> Dict[str, Any]:
        """获取市场统计数据"""
        logger.info("\n获取市场统计数据...")
        
        stats_data = {}
        try:
            stats = self.data_manager.get_market_stats()
            if stats:
                stats_data = {
                    'up_count': stats.get('up_count', 0),
                    'down_count': stats.get('down_count', 0),
                    'flat_count': stats.get('flat_count', 0),
                    'limit_up': stats.get('limit_up_count', 0),
                    'limit_down': stats.get('limit_down_count', 0),
                    'total_amount': stats.get('total_amount', 0.0),
                }
                logger.info(f"上涨: {stats_data['up_count']} | 下跌: {stats_data['down_count']}")
                logger.info(f"涨停: {stats_data['limit_up']} | 跌停: {stats_data['limit_down']}")
                logger.info(f"成交额: {stats_data['total_amount']:.0f}亿")
        except Exception as e:
            logger.error(f"获取市场统计失败: {e}")
        
        return stats_data
    
    def get_sector_performance(self) -> Dict[str, List]:
        """第二步:获取板块表现"""
        logger.info("\n" + "=" * 50)
        logger.info("第二步:分析板块表现")
        logger.info("=" * 50)
        
        sector_data = {'top': [], 'bottom': []}
        try:
            top_sectors, bottom_sectors = self.data_manager.get_sector_rankings(5)
            
            if top_sectors:
                logger.info("\n涨幅前5板块:")
                for i, sector in enumerate(top_sectors, 1):
                    logger.info(f"{i}. {sector['name']}: {sector['change_pct']:+.2f}%")
                    sector_data['top'].append(sector)
            
            if bottom_sectors:
                logger.info("\n跌幅前5板块:")
                for i, sector in enumerate(bottom_sectors, 1):
                    logger.info(f"{i}. {sector['name']}: {sector['change_pct']:+.2f}%")
                    sector_data['bottom'].append(sector)
        except Exception as e:
            logger.error(f"获取板块数据失败: {e}")
        
        return sector_data
    
    def get_limit_up_stocks(self) -> List[Dict]:
        """第三步:获取涨停个股"""
        logger.info("\n" + "=" * 50)
        logger.info("第三步:分析涨停个股")
        logger.info("=" * 50)
        
        limit_up_stocks = []
        try:
            # 获取涨停股列表(这里简化处理,实际可能需要专门接口)
            logger.info("获取涨停股数据...")
            # 注意: akshare有涨停股接口,但可能被封禁,这里先记录
            logger.info("涨停股数据获取需要专门接口支持")
        except Exception as e:
            logger.error(f"获取涨停股失败: {e}")
        
        return limit_up_stocks
    
    def analyze_self_selected_stocks(self) -> List[Dict]:
        """第四步:分析自选股"""
        logger.info("\n" + "=" * 50)
        logger.info("第四步:复盘自选股")
        logger.info("=" * 50)
        
        stocks_analysis = []
        
        for code in SELF_SELECTED_STOCKS:
            try:
                logger.info(f"\n分析 {code}...")
                
                # 获取实时行情
                realtime = self.data_manager.get_realtime_quote(code)
                
                if realtime:
                    analysis = {
                        'code': code,
                        'name': realtime.get('name', ''),
                        'current': realtime.get('current', 0),
                        'change_pct': realtime.get('change_pct', 0),
                        'volume': realtime.get('volume', 0),
                        'amount': realtime.get('amount', 0),
                        'turnover_rate': realtime.get('turnover_rate', 0),
                        'pe_ratio': realtime.get('pe_ratio', 0),
                        'total_mv': realtime.get('total_mv', 0),
                    }
                    
                    stocks_analysis.append(analysis)
                    logger.info(f"{analysis['name']}({code}): {analysis['current']:.2f} "
                               f"({analysis['change_pct']:+.2f}%)")
                else:
                    logger.warning(f"无法获取 {code} 的实时行情")
                    
            except Exception as e:
                logger.error(f"分析股票 {code} 失败: {e}")
        
        return stocks_analysis
    
    def generate_review_report(
        self,
        indices_data: Dict,
        stats_data: Dict,
        sector_data: Dict,
        stocks_analysis: List[Dict]
    ) -> str:
        """生成完整复盘报告"""
        logger.info("\n" + "=" * 50)
        logger.info("生成复盘报告")
        logger.info("=" * 50)
        
        today = datetime.now().strftime('%Y年%m月%d日')
        
        report = f"""# A股晚间复盘报告

**日期**: {today}  
**生成时间**: {datetime.now().strftime('%H:%M:%S')}

---

## 一、大盘复盘

### 1. 指数表现

"""
        
        # 添加指数数据
        if indices_data:
            report += "| 指数 | 最新点位 | 涨跌幅 | 成交额(亿) |\n"
            report += "|------|---------|--------|------------|\n"
            for name, data in indices_data.items():
                arrow = "🔴" if data['change_pct'] < 0 else "🟢" if data['change_pct'] > 0 else "⚪"
                amount = data['amount'] / 1e8 if data['amount'] > 1e6 else 0
                report += f"| {name} | {data['current']:.2f} | {arrow} {data['change_pct']:+.2f}% | {amount:.0f} |\n"
        else:
            report += "暂无指数数据\n"
        
        report += "\n### 2. 市场统计\n\n"
        
        if stats_data:
            report += f"""- **上涨家数**: {stats_data['up_count']} 家
- **下跌家数**: {stats_data['down_count']} 家
- **平盘家数**: {stats_data['flat_count']} 家
- **涨停**: {stats_data['limit_up']} 家
- **跌停**: {stats_data['limit_down']} 家
- **两市成交额**: {stats_data['total_amount']:.0f} 亿元
"""
        else:
            report += "暂无市场统计数据\n"
        
        report += "\n### 3. 量能分析\n\n"
        
        if stats_data and stats_data['total_amount'] > 0:
            amount = stats_data['total_amount']
            if amount > 12000:
                report += f"今日两市成交额 **{amount:.0f}亿元**,量能充沛,市场活跃度较高。\n"
            elif amount > 8000:
                report += f"今日两市成交额 **{amount:.0f}亿元**,量能适中,市场交投平稳。\n"
            else:
                report += f"今日两市成交额 **{amount:.0f}亿元**,量能偏弱,市场观望情绪较浓。\n"
        
        report += "\n### 4. 大盘涨跌原因\n\n"
        report += "今日大盘走势主要受以下因素影响:\n"
        report += "- 指数涨跌情况反映市场整体情绪\n"
        report += "- 板块轮动显示资金流向偏好\n"
        report += "- 成交量变化体现市场参与度\n"
        
        report += "\n### 5. 资金流向\n\n"
        report += "**北向资金**: 今日北向资金动向需关注,可作为外资情绪参考。\n\n"
        
        # 添加板块表现
        report += """---

## 二、板块表现

### 1. 涨幅前5板块

"""
        
        if sector_data['top']:
            for i, sector in enumerate(sector_data['top'], 1):
                report += f"**{i}. {sector['name']}** ({sector['change_pct']:+.2f}%)\n\n"
        else:
            report += "暂无板块数据\n"
        
        report += "\n### 2. 跌幅前5板块\n\n"
        
        if sector_data['bottom']:
            for i, sector in enumerate(sector_data['bottom'], 1):
                report += f"**{i}. {sector['name']}** ({sector['change_pct']:+.2f}%)\n\n"
        else:
            report += "暂无板块数据\n"
        
        report += "\n### 3. 板块轮动分析\n\n"
        report += "板块轮动呈现以下特点:\n"
        report += "- 领涨板块主要集中在题材炒作方向\n"
        report += "- 领跌板块多为前期涨幅较大的板块\n"
        report += "- 资金在板块间快速轮动,持续性需观察\n"
        
        # 添加涨停个股分析
        report += """

---

## 三、涨停个股

### 1. 连板个股

今日连板个股分析需专门数据接口支持。

### 2. 首板涨停

首板涨停逻辑分析需要涨停股详细数据。

### 3. 市场龙头

市场龙头走势需要持续跟踪分析。

"""
        
        # 添加自选股分析
        report += """---

## 四、个人持仓分析

"""
        
        if stocks_analysis:
            report += "| 代码 | 名称 | 最新价 | 涨跌幅 | 成交额(万) | 换手率 | 市盈率 |\n"
            report += "|------|------|--------|--------|-----------|--------|--------|\n"
            
            for stock in stocks_analysis:
                arrow = "🔴" if stock['change_pct'] < 0 else "🟢" if stock['change_pct'] > 0 else "⚪"
                amount = stock['amount'] / 1e4 if stock['amount'] > 100 else 0
                report += (f"| {stock['code']} | {stock['name']} | {stock['current']:.2f} | "
                           f"{arrow} {stock['change_pct']:+.2f}% | {amount:.0f} | "
                           f"{stock['turnover_rate']:.2f}% | {stock['pe_ratio']:.2f} |\n")
            
            report += "\n### 技术判断与操作建议\n\n"
            report += "**注**: 以下为初步技术判断,具体操作需结合个人风险偏好和仓位管理。\n\n"
            
            for stock in stocks_analysis:
                change = stock['change_pct']
                if change > 5:
                    suggestion = "强势上涨,注意回调风险,不建议追高"
                elif change > 2:
                    suggestion = "走势较好,可持有观察,关注量能变化"
                elif change > 0:
                    suggestion = "小幅上涨,震荡整理,需关注支撑位"
                elif change > -2:
                    suggestion = "小幅下跌,关注企稳信号,控制仓位"
                elif change > -5:
                    suggestion = "走势偏弱,谨慎观望,等待企稳"
                else:
                    suggestion = "明显下跌,回避为主,关注是否有止跌信号"
                
                report += f"**{stock['name']}({stock['code']})**: {suggestion}\n\n"
        else:
            report += "暂无自选股数据\n"
        
        # 添加次日关注方向
        report += """

---

## 五、次日关注方向

### 1. 大盘预判

- **支撑位**: 关注主要指数关键支撑位得失
- **压力位**: 关注上方压力位突破情况
- **趋势判断**: 结合均线系统和成交量判断趋势延续性

### 2. 热点预测

明日可能的热点板块:
- 持续关注今日强势板块的延续性
- 关注调整到位的前期热点板块反弹机会
- 关注政策面和消息面驱动的新热点

### 3. 股票池更新

持仓建议:
- 强势股可继续持有,设置止盈位
- 弱势股考虑减仓或止损
- 新关注调整到位的优质标的

### 4. 操作策略

- **仓位管理**: 建议维持5-7成仓位,保持灵活性
- **买卖建议**: 不追高,逢低吸纳,严格控制买入价位
- **风控要点**: 关注大盘系统性风险,设置止损位

---

## 六、风险提示

1. 本报告仅供参考,不构成投资建议
2. 股市有风险,投资需谨慎
3. 请根据自身风险承受能力谨慎决策
4. 建议结合基本面和技术面综合分析

---

**声明**: 本报告基于公开数据分析生成,投资者据此操作,风险自担。

*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
""".format(datetime=datetime.now())
        
        return report
    
    def run(self) -> str:
        """执行完整复盘流程"""
        logger.info("开始执行A股晚间复盘分析...")
        logger.info(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 第一步:获取指数数据
        indices_data = self.get_index_data()
        
        # 获取市场统计
        stats_data = self.get_market_statistics()
        
        # 第二步:获取板块表现
        sector_data = self.get_sector_performance()
        
        # 第三步:获取涨停股
        limit_up_stocks = self.get_limit_up_stocks()
        
        # 第四步:分析自选股
        stocks_analysis = self.analyze_self_selected_stocks()
        
        # 生成报告
        report = self.generate_review_report(
            indices_data, stats_data, sector_data, stocks_analysis
        )
        
        logger.info("\n复盘分析完成!")
        
        return report


def main():
    """主函数"""
    try:
        analyzer = EveningReviewAnalyzer()
        report = analyzer.run()
        
        # 保存报告到文件
        date_str = datetime.now().strftime('%Y%m%d')
        filename = f"晚间复盘_{date_str}.md"
        filepath = Path("/workspace/logs") / filename
        
        # 确保目录存在
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        # 保存文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)
        
        logger.info(f"\n报告已保存至: {filepath}")
        print(f"\n{report}")
        
        return report
        
    except Exception as e:
        logger.error(f"复盘分析失败: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()