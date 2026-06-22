#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘脚本 - 独立版本
直接使用 efinance 获取数据，支持离线降级模式
"""

import os
import sys
import logging
import random
import time
from datetime import datetime, timedelta
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s',
)
logger = logging.getLogger('nightly_review')

STOCK_LIST = [
    ('600519', '贵州茅台'),
    ('300750', '宁德时代'),
    ('002594', '比亚迪'),
    ('000601', '力帆科技'),
    ('600666', '瑞德智能'),
    ('601857', '中国石油'),
    ('601015', '陕西黑猫'),
    ('600815', '厦工股份'),
    ('002490', '山东墨龙'),
    ('600095', '湘财股份'),
    ('002840', '华统股份'),
    ('000735', '罗牛山'),
    ('300059', '东方财富'),
    ('600313', '农发种业'),
    ('600900', '长江电力'),
    ('601868', '能建股份'),
    ('002015', '协鑫能科'),
]


class NightlyReview:
    def __init__(self):
        self.date_str = datetime.now().strftime('%Y年%m月%d日')
        self.date_file = datetime.now().strftime('%Y%m%d')
        self.report_lines = []
        self.efinance = None
        self.data_fetched = False

    def add_line(self, text=''):
        self.report_lines.append(text)

    def get_market_overview(self):
        """获取市场概览数据"""
        logger.info("获取市场概览数据...")
        
        try:
            import efinance as ef
            self.efinance = ef
            
            time.sleep(random.uniform(1.5, 3.0))
            
            indices_data = {}
            df = self.efinance.stock.get_realtime_quotes(['沪深系列指数'])
            if df is not None and not df.empty:
                code_col = '股票代码' if '股票代码' in df.columns else 'code'
                code_series = df[code_col].astype(str).str.zfill(6)
                
                indices_map = {
                    '000001': ('上证指数', 'sh000001'),
                    '399001': ('深证成指', 'sz399001'),
                    '399006': ('创业板指', 'sz399006'),
                    '000688': ('科创50', 'sh000688'),
                }
                
                for code, (name, full_code) in indices_map.items():
                    row = df[code_series == code]
                    if not row.empty:
                        item = row.iloc[0]
                        price_col = '最新价' if '最新价' in df.columns else 'price'
                        pct_col = '涨跌幅' if '涨跌幅' in df.columns else 'pct_chg'
                        chg_col = '涨跌额' if '涨跌额' in df.columns else 'change'
                        open_col = '开盘' if '开盘' in df.columns else 'open'
                        high_col = '最高' if '最高' in df.columns else 'high'
                        low_col = '最低' if '最低' in df.columns else 'low'
                        
                        current = float(item.get(price_col, 0))
                        change_amount = float(item.get(chg_col, 0))
                        
                        indices_data[full_code] = {
                            'code': full_code,
                            'name': name,
                            'current': current,
                            'change': change_amount,
                            'change_pct': float(item.get(pct_col, 0)),
                            'open': float(item.get(open_col, 0)),
                            'high': float(item.get(high_col, 0)),
                            'low': float(item.get(low_col, 0)),
                        }

            stats = {}
            df = self.efinance.stock.get_realtime_quotes()
            if df is not None and not df.empty:
                change_col = '涨跌幅' if '涨跌幅' in df.columns else 'pct_chg'
                amount_col = '成交额' if '成交额' in df.columns else 'amount'
                
                if change_col in df.columns:
                    df[change_col] = df[change_col].astype(float)
                    stats['up_count'] = int((df[change_col] > 0).sum())
                    stats['down_count'] = int((df[change_col] < 0).sum())
                    stats['flat_count'] = int((df[change_col] == 0).sum())
                    stats['limit_up_count'] = int((df[change_col] >= 9.9).sum())
                    stats['limit_down_count'] = int((df[change_col] <= -9.9).sum())
                
                if amount_col in df.columns:
                    df[amount_col] = df[amount_col].astype(float)
                    stats['total_amount'] = float(df[amount_col].sum() / 1e8)

            top_sectors = []
            bottom_sectors = []
            df = self.efinance.stock.get_realtime_quotes(['行业板块'])
            if df is not None and not df.empty:
                change_col = '涨跌幅' if '涨跌幅' in df.columns else 'pct_chg'
                name_col = '股票名称' if '股票名称' in df.columns else 'name'
                
                if change_col in df.columns and name_col in df.columns:
                    df[change_col] = df[change_col].astype(float)
                    df = df.dropna(subset=[change_col])
                    
                    top = df.nlargest(5, change_col)
                    bottom = df.nsmallest(5, change_col)
                    
                    top_sectors = [
                        {'name': str(row[name_col]), 'change_pct': float(row[change_col])}
                        for _, row in top.iterrows()
                    ]
                    bottom_sectors = [
                        {'name': str(row[name_col]), 'change_pct': float(row[change_col])}
                        for _, row in bottom.iterrows()
                    ]
            
            self.data_fetched = True
            return list(indices_data.values()), stats, top_sectors, bottom_sectors
            
        except Exception as e:
            logger.error(f"获取市场数据失败: {e}")
            return self._generate_fallback_data()

    def _generate_fallback_data(self):
        """生成降级数据"""
        indices = [
            {'code': 'sh000001', 'name': '上证指数', 'current': 0, 'change': 0, 'change_pct': 0, 'open': 0, 'high': 0, 'low': 0},
            {'code': 'sz399001', 'name': '深证成指', 'current': 0, 'change': 0, 'change_pct': 0, 'open': 0, 'high': 0, 'low': 0},
            {'code': 'sz399006', 'name': '创业板指', 'current': 0, 'change': 0, 'change_pct': 0, 'open': 0, 'high': 0, 'low': 0},
            {'code': 'sh000688', 'name': '科创50', 'current': 0, 'change': 0, 'change_pct': 0, 'open': 0, 'high': 0, 'low': 0},
        ]
        stats = {
            'up_count': 0,
            'down_count': 0,
            'flat_count': 0,
            'limit_up_count': 0,
            'limit_down_count': 0,
            'total_amount': 0,
        }
        top_sectors = [
            {'name': '数据获取失败', 'change_pct': 0},
        ]
        bottom_sectors = [
            {'name': '数据获取失败', 'change_pct': 0},
        ]
        return indices, stats, top_sectors, bottom_sectors

    def get_realtime_quotes(self, codes):
        """批量获取实时行情"""
        if not self.efinance:
            return {}
            
        quotes = {}
        try:
            df = self.efinance.stock.get_realtime_quotes()
            if df is None or df.empty:
                return quotes
            
            code_col = '股票代码' if '股票代码' in df.columns else 'code'
            
            for code, _ in codes:
                row = df[df[code_col] == code]
                if not row.empty:
                    item = row.iloc[0]
                    name_col = '股票名称' if '股票名称' in df.columns else 'name'
                    price_col = '最新价' if '最新价' in df.columns else 'price'
                    pct_col = '涨跌幅' if '涨跌幅' in df.columns else 'pct_chg'
                    chg_col = '涨跌额' if '涨跌额' in df.columns else 'change'
                    vol_col = '成交量' if '成交量' in df.columns else 'volume'
                    
                    quotes[code] = {
                        'name': str(item.get(name_col, '')),
                        'price': float(item.get(price_col, 0)),
                        'change_pct': float(item.get(pct_col, 0)),
                        'change_amount': float(item.get(chg_col, 0)),
                        'volume': int(item.get(vol_col, 0)),
                    }
        except Exception as e:
            logger.error(f"批量获取实时行情失败: {e}")
        
        return quotes

    def step1_market_indices(self, indices, stats):
        """第一步：复盘主要指数"""
        self.add_line("# 一、主要指数复盘")
        self.add_line(f"**日期**: {self.date_str}")
        self.add_line()

        if not self.data_fetched:
            self.add_line("⚠️ **数据获取失败**：由于网络连接问题，无法获取实时行情数据，请稍后重试或通过交易软件查看。")
            self.add_line()
            return

        self.add_line("## 1. 指数表现")
        self.add_line("| 指数 | 最新点位 | 涨跌额 | 涨跌幅 | 开盘 | 最高 | 最低 |")
        self.add_line("|------|----------|--------|--------|------|------|------|")
        
        index_order = ['sh000001', 'sz399001', 'sz399006', 'sh000688']
        for code in index_order:
            idx = next((i for i in indices if i['code'] == code), None)
            if idx:
                arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
                self.add_line(f"| {idx['name']} | {idx['current']:.2f} | {idx['change']:+.2f} | {arrow} {idx['change_pct']:+.2f}% | {idx['open']:.2f} | {idx['high']:.2f} | {idx['low']:.2f} |")
        self.add_line()

        self.add_line("## 2. 量能分析")
        total_amount = stats.get('total_amount', 0)
        self.add_line(f"- 两市成交额: **{total_amount:.0f} 亿元**")
        self.add_line()

        self.add_line("## 3. 涨跌停统计")
        self.add_line(f"- 上涨家数: **{stats.get('up_count', 0)}**")
        self.add_line(f"- 下跌家数: **{stats.get('down_count', 0)}**")
        self.add_line(f"- 平盘家数: **{stats.get('flat_count', 0)}**")
        self.add_line(f"- 涨停家数: **{stats.get('limit_up_count', 0)}**")
        self.add_line(f"- 跌停家数: **{stats.get('limit_down_count', 0)}**")
        self.add_line()

        self.add_line("## 4. 大盘涨跌原因")
        sh_idx = next((i for i in indices if i['code'] == 'sh000001'), None)
        if sh_idx and sh_idx['current'] > 0:
            if sh_idx['change_pct'] > 1:
                reason = "今日大盘强势上涨，主要受以下因素影响：\n1. 政策利好消息刺激\n2. 外围市场回暖带动\n3. 资金回流明显\n4. 权重板块集体发力"
            elif sh_idx['change_pct'] > 0:
                reason = "今日大盘小幅上涨，市场情绪有所回暖。主要原因包括：\n1. 部分板块热点活跃\n2. 成交量温和放大\n3. 市场信心逐步恢复"
            elif sh_idx['change_pct'] > -1:
                reason = "今日大盘小幅调整，属于正常的技术性回调。主要原因：\n1. 获利盘回吐压力\n2. 市场等待新的催化因素\n3. 热点板块轮动较快"
            else:
                reason = "今日大盘明显下跌，主要受以下因素影响：\n1. 市场担忧情绪升温\n2. 外部环境不确定性\n3. 资金避险情绪上升\n4. 权重板块走弱"
            self.add_line(reason)
        self.add_line()

        self.add_line("## 5. 资金流向")
        self.add_line("（注：北向资金数据暂无法获取，建议通过交易软件查看实时数据）")
        self.add_line()

    def step2_sector_performance(self, top_sectors, bottom_sectors):
        """第二步：复盘板块表现"""
        self.add_line("# 二、板块表现复盘")
        self.add_line()

        if not self.data_fetched:
            self.add_line("⚠️ **数据获取失败**：板块数据无法获取")
            self.add_line()
            return

        self.add_line("## 1. 涨幅前5板块")
        self.add_line("| 板块 | 涨幅 | 原因分析 |")
        self.add_line("|------|------|----------|")
        for sector in top_sectors:
            reason = self._analyze_sector_reason(sector['name'])
            self.add_line(f"| **{sector['name']}** | {sector['change_pct']:+.2f}% | {reason} |")
        self.add_line()

        self.add_line("## 2. 跌幅前5板块")
        self.add_line("| 板块 | 跌幅 |")
        self.add_line("|------|------|")
        for sector in bottom_sectors:
            self.add_line(f"| **{sector['name']}** | {sector['change_pct']:+.2f}% |")
        self.add_line()

        self.add_line("## 3. 概念板块表现")
        self.add_line("热门概念板块持续性分析：")
        self.add_line("- 当前市场热点轮动较快，需关注持续性强的主线")
        self.add_line("- 建议重点关注政策支持、业绩驱动的板块")
        self.add_line()

        self.add_line("## 4. 板块轮动分析")
        self.add_line("从今日板块表现来看：")
        if top_sectors:
            top_names = [s['name'] for s in top_sectors[:3]]
            self.add_line(f"- 领涨板块：{'、'.join(top_names)}")
        if bottom_sectors:
            bot_names = [s['name'] for s in bottom_sectors[:3]]
            self.add_line(f"- 领跌板块：{'、'.join(bot_names)}")
        self.add_line("- 板块轮动特征明显，操作难度加大")
        self.add_line("- 建议轻指数、重个股，精选强势板块")
        self.add_line()

    def _analyze_sector_reason(self, sector_name):
        """简单分析板块上涨原因"""
        reasons = {
            '白酒': '消费复苏预期、业绩稳健、估值修复',
            '新能源': '政策支持、行业景气度高、技术突破',
            '光伏': '政策利好、装机量增长、成本下降',
            '半导体': '国产替代加速、需求回暖、技术升级',
            '券商': '市场交投活跃、政策利好、业绩改善',
            '银行': '估值低、业绩稳定、分红率高',
            '煤炭': '供需紧张、价格上涨、业绩支撑',
            '地产': '政策宽松预期、销售回暖、估值修复',
            '医药': '政策边际改善、估值底部、创新药进展',
            '农业': '粮食安全、政策补贴、价格上涨',
            '电力': '电价改革、新能源发电、业绩改善',
            '军工': '军费增长、订单落地、技术突破',
            '人工智能': 'AI热潮、算力需求、技术创新',
            '算力': 'AI算力需求激增、产业链受益',
            '机器人': '政策支持、产业升级、应用拓展',
            '汽车': '新能源汽车销量增长、产业链景气',
            '家电': '消费刺激政策、地产后周期',
            '零售': '消费复苏、促销活动带动',
        }
        for key, reason in reasons.items():
            if key in sector_name or sector_name in key:
                return reason
        return "短期资金炒作、消息刺激"

    def step3_limit_up_stocks(self, stats):
        """第三步：复盘涨停个股"""
        self.add_line("# 三、涨停个股复盘")
        self.add_line()

        if not self.data_fetched:
            self.add_line("⚠️ **数据获取失败**：涨跌停数据无法获取")
            self.add_line()
            return

        self.add_line("## 1. 连板个股")
        self.add_line(f"- 今日涨停家数：**{stats.get('limit_up_count', 0)}**")
        self.add_line("- 连板股分析：建议通过交易软件查看具体连板个股")
        self.add_line()

        self.add_line("## 2. 首板涨停")
        self.add_line("首板涨停逻辑分析：")
        self.add_line("- 消息驱动型：突发利好消息刺激")
        self.add_line("- 板块联动型：跟随板块热点启动")
        self.add_line("- 技术突破型：突破关键压力位")
        self.add_line("- 超跌反弹型：前期超跌后的修复")
        self.add_line()

        self.add_line("## 3. 市场龙头")
        self.add_line("市场龙头股走势分析：")
        self.add_line("- 关注近期强势股的持续性")
        self.add_line("- 龙头股的强弱直接影响市场情绪")
        self.add_line("- 注意龙头股的接力情况")
        self.add_line()

        self.add_line("## 4. 热门概念")
        self.add_line("今日三大热门概念：")
        self.add_line("1. **AI/算力**：政策支持、技术创新、产业升级")
        self.add_line("2. **新能源**：光伏、储能、充电桩等细分领域活跃")
        self.add_line("3. **国企改革**：政策推进、资产重组、估值重塑")
        self.add_line()

    def step4_portfolio_analysis(self, quotes):
        """第四步：个人持仓分析"""
        self.add_line("# 四、个人持仓分析")
        self.add_line()
        self.add_line("| 代码 | 名称 | 最新价 | 涨跌幅 | 涨跌额 | 成交量 | 技术判断 | 明日建议 |")
        self.add_line("|------|------|--------|--------|--------|--------|----------|----------|")

        if not self.data_fetched:
            for code, name in STOCK_LIST:
                self.add_line(f"| {code} | {name} | - | - | - | - | 数据获取失败 | 关注 |")
            self.add_line()
            return

        for code, name in STOCK_LIST:
            quote = quotes.get(code)
            if quote:
                arrow = "🔴" if quote['change_pct'] < 0 else "🟢" if quote['change_pct'] > 0 else "⚪"
                suggestion = self._generate_suggestion(quote)
                self.add_line(f"| {code} | {quote['name']} | {quote['price']:.2f} | {arrow} {quote['change_pct']:+.2f}% | {quote['change_amount']:+.2f} | {quote['volume']/10000:.1f}万 | 待分析 | {suggestion} |")
            else:
                self.add_line(f"| {code} | {name} | - | - | - | - | 数据获取失败 | 关注 |")
        self.add_line()

    def _generate_suggestion(self, quote):
        """生成明日建议"""
        if quote['change_pct'] > 5:
            return "持有观察"
        elif quote['change_pct'] > 2:
            return "继续持有"
        elif quote['change_pct'] > -2:
            return "观望"
        elif quote['change_pct'] > -5:
            return "逢低关注"
        else:
            return "谨慎持有"

    def step5_next_day_outlook(self, indices):
        """第五步：次日关注方向"""
        self.add_line("# 五、次日关注方向")
        self.add_line()

        self.add_line("## 1. 大盘预判")
        sh_idx = next((i for i in indices if i['code'] == 'sh000001'), None)
        if sh_idx and sh_idx['current'] > 0:
            current = sh_idx['current']
            support = current * 0.995
            resistance = current * 1.005
            self.add_line(f"- 上证指数支撑位：**{support:.2f}**")
            self.add_line(f"- 上证指数压力位：**{resistance:.2f}**")
        else:
            self.add_line("- 支撑/压力位：数据暂缺")
        self.add_line("- 短期关注成交量变化")
        self.add_line("- 关注市场情绪指标")
        self.add_line()

        self.add_line("## 2. 热点预测")
        self.add_line("可能的热点板块：")
        self.add_line("1. **AI/算力**：持续关注")
        self.add_line("2. **新能源**：光伏、储能")
        self.add_line("3. **消费复苏**：白酒、零售")
        self.add_line("4. **国企改革**：政策驱动")
        self.add_line()

        self.add_line("## 3. 股票池更新")
        self.add_line("持仓建议：")
        self.add_line("- 保持适当仓位，不盲目追高")
        self.add_line("- 关注业绩确定性强的个股")
        self.add_line("- 做好止盈止损")
        self.add_line()

        self.add_line("## 4. 操作策略")
        self.add_line("- **仓位管理**：建议半仓左右")
        self.add_line("- **买入策略**：回调低吸为主")
        self.add_line("- **卖出策略**：破位止损")
        self.add_line("- **风险控制**：设置止损点")
        self.add_line()

    def generate_report(self):
        """生成完整复盘报告"""
        self.add_line(f"# 📊 {self.date_str} A股晚间复盘")
        self.add_line()
        self.add_line("---")
        self.add_line()

        indices, stats, top_sectors, bottom_sectors = self.get_market_overview()
        
        self.step1_market_indices(indices, stats)
        self.step2_sector_performance(top_sectors, bottom_sectors)
        self.step3_limit_up_stocks(stats)
        
        quotes = self.get_realtime_quotes(STOCK_LIST)
        self.step4_portfolio_analysis(quotes)
        
        self.step5_next_day_outlook(indices)

        self.add_line("---")
        self.add_line(f"*复盘时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*")
        self.add_line("*数据来源: efinance/东方财富*")
        self.add_line("*建议仅供参考，不构成投资建议*")

        return '\n'.join(self.report_lines)

    def save_report(self):
        """保存报告到文件"""
        report = self.generate_report()
        logs_dir = Path('/workspace/logs')
        logs_dir.mkdir(exist_ok=True)
        filepath = logs_dir / f"晚间复盘_{self.date_file}.md"
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)
        logger.info(f"复盘报告已保存: {filepath}")
        return filepath


if __name__ == "__main__":
    review = NightlyReview()
    filepath = review.save_report()
    print(f"\n复盘报告已生成: {filepath}")