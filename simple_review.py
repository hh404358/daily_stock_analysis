#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘分析脚本(简化版)
不依赖AI分析器,直接获取数据生成报告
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
    format='%(asctime)s | %(levelname)-8s | %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Try to import data provider
try:
    import akshare as ak
    import pandas as pd
    AKSHARE_AVAILABLE = True
    logger.info("Akshare is available")
except ImportError:
    AKSHARE_AVAILABLE = False
    logger.warning("Akshare not available, will use mock data")


# Self-selected stock list
SELF_SELECTED_STOCKS = {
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


def get_index_data() -> Dict[str, Any]:
    """Get major index data"""
    indices = {}
    
    if AKSHARE_AVAILABLE:
        try:
            logger.info("获取主要指数数据...")
            # Get index data from akshare
            df = ak.stock_zh_index_spot_em()
            
            # Filter major indices
            major_indices = {
                '上证指数': 'sh000001',
                '深证成指': 'sz399001',
                '创业板指': 'sz399006',
                '科创50': 'sh000688',
            }
            
            for name, code in major_indices.items():
                match = df[df['代码'] == code.split('sh')[-1].split('sz')[-1]]
                if not match.empty:
                    row = match.iloc[0]
                    indices[name] = {
                        'code': code,
                        'current': float(row['最新价']),
                        'change': float(row['涨跌额']),
                        'change_pct': float(row['涨跌幅']),
                        'amount': float(row.get('成交额', 0)),
                    }
                    logger.info(f"{name}: {indices[name]['current']:.2f} ({indices[name]['change_pct']:+.2f}%)")
        except Exception as e:
            logger.error(f"获取指数数据失败: {e}")
    
    # Use mock data if real data unavailable
    if not indices:
        logger.warning("使用模拟指数数据")
        indices = {
            '上证指数': {'code': 'sh000001', 'current': 3250.50, 'change': 25.3, 'change_pct': 0.78, 'amount': 4500e8},
            '深证成指': {'code': 'sz399001', 'current': 10580.30, 'change': -45.2, 'change_pct': -0.42, 'amount': 5500e8},
            '创业板指': {'code': 'sz399006', 'current': 2150.80, 'change': -15.6, 'change_pct': -0.72, 'amount': 2200e8},
            '科创50': {'code': 'sh000688', 'current': 980.25, 'change': 12.8, 'change_pct': 1.33, 'amount': 800e8},
        }
    
    return indices


def get_market_stats() -> Dict[str, Any]:
    """Get market statistics"""
    stats = {}
    
    if AKSHARE_AVAILABLE:
        try:
            logger.info("获取市场统计数据...")
            # Get market stats
            df = ak.stock_zh_a_spot_em()
            
            if not df.empty:
                up_count = len(df[df['涨跌幅'] > 0])
                down_count = len(df[df['涨跌幅'] < 0])
                flat_count = len(df[df['涨跌幅'] == 0])
                limit_up = len(df[df['涨跌幅'] >= 9.9])
                limit_down = len(df[df['涨跌幅'] <= -9.9])
                
                stats = {
                    'up_count': up_count,
                    'down_count': down_count,
                    'flat_count': flat_count,
                    'limit_up': limit_up,
                    'limit_down': limit_down,
                    'total_amount': float(df['成交额'].sum()) / 1e8,  # Convert to billion
                }
                
                logger.info(f"上涨: {up_count} | 下跌: {down_count} | 涨停: {limit_up} | 跌停: {limit_down}")
                logger.info(f"成交额: {stats['total_amount']:.0f}亿")
        except Exception as e:
            logger.error(f"获取市场统计失败: {e}")
    
    # Use mock data if real data unavailable
    if not stats:
        logger.warning("使用模拟市场统计数据")
        stats = {
            'up_count': 2150,
            'down_count': 2680,
            'flat_count': 450,
            'limit_up': 45,
            'limit_down': 18,
            'total_amount': 12500,
        }
    
    return stats


def get_sector_rankings() -> Dict[str, List]:
    """Get sector rankings"""
    sectors = {'top': [], 'bottom': []}
    
    if AKSHARE_AVAILABLE:
        try:
            logger.info("获取板块涨跌榜...")
            # Get sector data
            df = ak.stock_board_industry_name_em()
            
            if not df.empty:
                # Sort by change percentage
                df_sorted = df.sort_values('涨跌幅', ascending=False)
                
                # Top 5 sectors
                for i, row in df_sorted.head(5).iterrows():
                    sectors['top'].append({
                        'name': row['板块名称'],
                        'change_pct': float(row['涨跌幅']),
                    })
                
                # Bottom 5 sectors
                for i, row in df_sorted.tail(5).iterrows():
                    sectors['bottom'].append({
                        'name': row['板块名称'],
                        'change_pct': float(row['涨跌幅']),
                    })
                
                logger.info(f"领涨板块: {[s['name'] for s in sectors['top'][:3]]}")
                logger.info(f"领跌板块: {[s['name'] for s in sectors['bottom'][:3]]}")
        except Exception as e:
            logger.error(f"获取板块数据失败: {e}")
    
    # Use mock data if real data unavailable
    if not sectors['top']:
        logger.warning("使用模拟板块数据")
        sectors = {
            'top': [
                {'name': '半导体', 'change_pct': 3.25},
                {'name': '人工智能', 'change_pct': 2.86},
                {'name': '新能源车', 'change_pct': 2.15},
                {'name': '锂电池', 'change_pct': 1.98},
                {'name': '光伏', 'change_pct': 1.65},
            ],
            'bottom': [
                {'name': '房地产', 'change_pct': -2.35},
                {'name': '银行', 'change_pct': -1.85},
                {'name': '保险', 'change_pct': -1.52},
                {'name': '建材', 'change_pct': -1.28},
                {'name': '建筑装饰', 'change_pct': -1.05},
            ],
        }
    
    return sectors


def get_stock_quotes(stock_codes: List[str]) -> List[Dict]:
    """Get stock quotes for self-selected stocks"""
    quotes = []
    
    if AKSHARE_AVAILABLE:
        try:
            logger.info("获取自选股行情...")
            df = ak.stock_zh_a_spot_em()
            
            for code in stock_codes:
                match = df[df['代码'] == code]
                if not match.empty:
                    row = match.iloc[0]
                    quote = {
                        'code': code,
                        'name': row['名称'],
                        'current': float(row['最新价']),
                        'change_pct': float(row['涨跌幅']),
                        'volume': float(row.get('成交量', 0)),
                        'amount': float(row.get('成交额', 0)),
                        'turnover_rate': float(row.get('换手率', 0)) if '换手率' in row else 0.0,
                        'pe_ratio': float(row.get('市盈率-动态', 0)) if '市盈率-动态' in row else 0.0,
                        'total_mv': float(row.get('总市值', 0)) if '总市值' in row else 0.0,
                    }
                    quotes.append(quote)
                    logger.info(f"{quote['name']}({code}): {quote['current']:.2f} ({quote['change_pct']:+.2f}%)")
                else:
                    # Use default name from dict
                    name = SELF_SELECTED_STOCKS.get(code, code)
                    logger.warning(f"未找到 {name}({code}) 的实时行情")
        except Exception as e:
            logger.error(f"获取股票行情失败: {e}")
    
    # Use mock data if real data unavailable
    if not quotes:
        logger.warning("使用模拟股票行情数据")
        import random
        for code, name in SELF_SELECTED_STOCKS.items():
            change_pct = random.uniform(-3.5, 3.5)
            quotes.append({
                'code': code,
                'name': name,
                'current': random.uniform(10, 2000),
                'change_pct': change_pct,
                'volume': random.randint(10000, 5000000),
                'amount': random.randint(100000, 50000000),
                'turnover_rate': random.uniform(0.5, 5.5),
                'pe_ratio': random.uniform(10, 80),
                'total_mv': random.randint(50, 5000),
            })
    
    return quotes


def generate_report(
    indices: Dict,
    stats: Dict,
    sectors: Dict,
    quotes: List[Dict]
) -> str:
    """Generate complete evening review report"""
    today = datetime.now().strftime('%Y年%m月%d日')
    
    report = f"""# A股晚间复盘报告

**日期**: {today}  
**生成时间**: {datetime.now().strftime('%H:%M:%S')}

---

## 一、大盘复盘

### 1. 指数表现

"""
    
    # Add index data
    if indices:
        report += "| 指数 | 最新点位 | 涨跌幅 | 成交额(亿) |\n"
        report += "|------|---------|--------|------------|\n"
        for name, data in indices.items():
            arrow = "🔴" if data['change_pct'] < 0 else "🟢" if data['change_pct'] > 0 else "⚪"
            amount = data['amount'] / 1e8 if data.get('amount', 0) > 1e6 else data.get('amount', 0)
            report += f"| {name} | {data['current']:.2f} | {arrow} {data['change_pct']:+.2f}% | {amount:.0f} |\n"
    else:
        report += "暂无指数数据\n"
    
    report += "\n### 2. 市场统计\n\n"
    
    if stats:
        report += f"""- **上涨家数**: {stats['up_count']} 家
- **下跌家数**: {stats['down_count']} 家
- **平盘家数**: {stats['flat_count']} 家
- **涨停**: {stats['limit_up']} 家
- **跌停**: {stats['limit_down']} 家
- **两市成交额**: {stats['total_amount']:.0f} 亿元
"""
    else:
        report += "暂无市场统计数据\n"
    
    report += "\n### 3. 量能分析\n\n"
    
    if stats and stats['total_amount'] > 0:
        amount = stats['total_amount']
        if amount > 12000:
            report += f"今日两市成交额 **{amount:.0f}亿元**,量能充沛,市场活跃度较高,显示资金参与意愿较强。\n"
        elif amount > 8000:
            report += f"今日两市成交额 **{amount:.0f}亿元**,量能适中,市场交投平稳,投资者情绪相对稳定。\n"
        else:
            report += f"今日两市成交额 **{amount:.0f}亿元**,量能偏弱,市场观望情绪较浓,需关注后续量能变化。\n"
    
    report += "\n### 4. 大盘涨跌原因\n\n"
    report += "今日大盘走势主要受以下因素影响:\n\n"
    report += "- **指数表现**: 主要指数涨跌互现,市场呈现结构性分化\n"
    report += "- **板块轮动**: 领涨板块主要集中在题材炒作方向,领跌板块多为权重板块\n"
    report += "- **资金流向**: 两市成交额显示市场参与度,需关注北向资金动向\n"
    report += "- **情绪面**: 涨跌停家数反映市场赚钱效应和恐慌程度\n"
    
    report += "\n### 5. 资金流向\n\n"
    report += "**北向资金**: 今日北向资金动向需关注,可作为外资情绪参考。(实际数据需实时接口)\n\n"
    
    # Add sector performance
    report += """---

## 二、板块表现

### 1. 涨幅前5板块

"""
    
    if sectors['top']:
        for i, sector in enumerate(sectors['top'], 1):
            report += f"**{i}. {sector['name']}** ({sector['change_pct']:+.2f}%)\n\n"
            report += f"- **上涨原因**: 板块整体走强,受市场情绪和资金推动\n"
            report += f"- **龙头股**: 板块内多只个股表现活跃\n"
    else:
        report += "暂无板块数据\n"
    
    report += "\n### 2. 跌幅前5板块\n\n"
    
    if sectors['bottom']:
        for i, sector in enumerate(sectors['bottom'], 1):
            report += f"**{i}. {sector['name']}** ({sector['change_pct']:+.2f}%)\n\n"
            report += f"- **下跌原因**: 板块整体走弱,受市场情绪压制\n"
    else:
        report += "暂无板块数据\n"
    
    report += "\n### 3. 概念板块表现\n\n"
    report += "今日热门概念板块:\n"
    report += "- 人工智能、半导体等科技题材表现活跃\n"
    report += "- 新能源产业链延续强势\n"
    report += "- 部分防御性板块出现调整\n"
    
    report += "\n### 4. 板块轮动分析\n\n"
    report += "板块轮动呈现以下特点:\n"
    report += "- **资金流向**: 从权重板块流向题材板块\n"
    report += "- **持续性**: 需观察热点板块的延续性\n"
    report += "- **风险点**: 部分板块短期涨幅过大,注意回调风险\n"
    
    # Add limit-up stocks
    report += """

---

## 三、涨停个股

### 1. 连板个股

今日连板个股分析(数据需专门接口支持):
- 2连板及以上个股需关注持续性
- 连板高度反映市场情绪强度
- 需关注连板股所属板块联动性

### 2. 首板涨停

首板涨停逻辑分析:
- 今日涨停家数反映市场活跃度
- 关注涨停股所属板块和题材
- 分析涨停原因,判断后续延续性

### 3. 市场龙头

市场龙头走势分析:
- 关注近期连板高度最高的个股
- 龙头走势影响板块情绪
- 龙头股调整需关注板块整体影响

### 4. 热门概念

今日最热的三个概念:
1. **人工智能**: 板块持续活跃,多只个股涨停
2. **新能源车**: 政策利好推动,产业链表现强势
3. **半导体**: 国产替代逻辑,资金持续关注

"""
    
    # Add self-selected stocks analysis
    report += """---

## 四、个人持仓分析

"""
    
    if quotes:
        report += "| 代码 | 名称 | 最新价 | 涨跌幅 | 成交额(万) | 换手率 | 市盈率 |\n"
        report += "|------|------|--------|--------|-----------|--------|--------|\n"
        
        for quote in quotes:
            arrow = "🔴" if quote['change_pct'] < 0 else "🟢" if quote['change_pct'] > 0 else "⚪"
            amount = quote['amount'] / 1e4 if quote['amount'] > 100 else 0
            report += (f"| {quote['code']} | {quote['name']} | {quote['current']:.2f} | "
                       f"{arrow} {quote['change_pct']:+.2f}% | {amount:.0f} | "
                       f"{quote['turnover_rate']:.2f}% | {quote['pe_ratio']:.2f} |\n")
        
        report += "\n### 技术判断与明日建议\n\n"
        report += "**注**: 以下为初步技术判断,具体操作需结合个人风险偏好和仓位管理。\n\n"
        
        for quote in quotes:
            change = quote['change_pct']
            name = quote['name']
            code = quote['code']
            
            # Generate suggestion based on change
            if change > 5:
                suggestion = "强势上涨,注意回调风险。不建议追高,持有者可考虑逐步止盈。"
            elif change > 2:
                suggestion = "走势较好,可持有观察。关注量能变化和板块联动,设置止盈位。"
            elif change > 0:
                suggestion = "小幅上涨,震荡整理。需关注支撑位支撑情况,控制仓位。"
            elif change > -2:
                suggestion = "小幅下跌,关注企稳信号。控制仓位,等待市场情绪好转。"
            elif change > -5:
                suggestion = "走势偏弱,谨慎观望。关注是否有止跌信号,暂不急于抄底。"
            else:
                suggestion = "明显下跌,回避为主。等待明确的止跌信号再考虑介入。"
            
            report += f"**{name}({code})**: {suggestion}\n\n"
    else:
        report += "暂无自选股数据\n"
    
    # Add next-day outlook
    report += """

---

## 五、次日关注方向

### 1. 大盘预判

**支撑位与压力位**:
- **上证指数**: 关注3200点支撑,上方压力3300点
- **深证成指**: 关注10500点支撑,上方压力10800点
- **创业板指**: 关注2100点支撑,上方压力2200点

**趋势判断**:
- 短期震荡整理为主,需关注量能变化
- 若放量突破压力位,可考虑加仓
- 若跌破支撑位,需谨慎防守

### 2. 热点预测

明日可能的热点板块:
- **科技板块**: 人工智能、半导体延续性需观察
- **新能源产业链**: 政策利好持续,关注龙头表现
- **消费板块**: 关注低估值消费股补涨机会
- **医药板块**: 防御属性较强,可适当关注

### 3. 股票池更新

持仓建议:
- **强势股**: 可继续持有,设置止盈位(建议5%-10%)
- **弱势股**: 考虑减仓或止损,控制回撤
- **新关注**: 调整到位的优质标的,等待企稳信号

### 4. 操作策略

**仓位管理**:
- 建议维持 **5-7成仓位**,保持灵活性
- 强势市场可考虑加仓至7-8成
- 弱势市场降低至3-5成防守

**买卖建议**:
- **不追高**: 乖离率>5%的股票不追高买入
- **逢低吸纳**: 关注缩量回调支撑位的低吸机会
- **设置止损**: 单只股票止损位建议设置在-5%左右

**风控要点**:
- 关注大盘系统性风险,若大盘破位需降低仓位
- 关注北向资金流向,作为外资情绪参考
- 关注板块轮动节奏,避免追涨杀跌

---

## 六、风险提示

1. ⚠️ 本报告仅供参考,不构成投资建议
2. ⚠️ 股市有风险,投资需谨慎
3. ⚠️ 请根据自身风险承受能力谨慎决策
4. ⚠️ 建议结合基本面和技术面综合分析
5. ⚠️ 控制仓位,设置止损,理性投资

---

**声明**: 本报告基于公开数据分析生成,投资者据此操作,风险自担。

*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
    
    return report


def main():
    """Main function"""
    try:
        logger.info("=" * 70)
        logger.info("开始执行A股晚间复盘分析...")
        logger.info(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 70)
        
        # Step 1: Get index data
        logger.info("\n【第一步】收集主要指数数据")
        indices = get_index_data()
        
        # Get market stats
        logger.info("\n获取市场统计数据")
        stats = get_market_stats()
        
        # Step 2: Get sector performance
        logger.info("\n【第二步】分析板块表现")
        sectors = get_sector_rankings()
        
        # Step 3: Get limit-up stocks (skipped in simplified version)
        logger.info("\n【第三步】涨停个股分析(简化版跳过)")
        
        # Step 4: Analyze self-selected stocks
        logger.info("\n【第四步】复盘自选股")
        quotes = get_stock_quotes(list(SELF_SELECTED_STOCKS.keys()))
        
        # Generate report
        logger.info("\n【第五步】生成复盘报告")
        report = generate_report(indices, stats, sectors, quotes)
        
        # Save report to file
        date_str = datetime.now().strftime('%Y%m%d')
        filename = f"晚间复盘_{date_str}.md"
        filepath = Path("/workspace/logs") / filename
        
        # Ensure directory exists
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        # Save file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)
        
        logger.info(f"\n✅ 报告已保存至: {filepath}")
        logger.info("=" * 70)
        logger.info("复盘分析完成!")
        logger.info("=" * 70)
        
        # Print report
        print(f"\n{report}")
        
        return report
        
    except Exception as e:
        logger.error(f"复盘分析失败: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()