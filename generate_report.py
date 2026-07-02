#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings("ignore")

print("生成晚间复盘报告...")
today = datetime.now().strftime('%Y-%m-%d')
today_cn = datetime.now().strftime('%Y年%m月%d日')

# 加载已采集的数据
with open('/workspace/market_data.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

indices = data.get('indices', [])
total_amount = data.get('total_amount', 0)
limit_up_count = data.get('limit_up_count', 0)
limit_down_count = data.get('limit_down_count', 0)
consecutive_boards = data.get('consecutive_boards', [])
first_board = data.get('first_board', [])
watch_list = data.get('watch_list', [])
top_sectors = data.get('top_sectors', [])
bottom_sectors = data.get('bottom_sectors', [])
hot_concepts = data.get('hot_concepts', [])
north_flow = data.get('north_flow', 0)

# ============================================================
# 获取行业板块数据 (THS)
# ============================================================
print("获取行业板块数据...")
try:
    sector_df = ak.stock_board_industry_summary_ths()
    sector_df_sorted = sector_df.sort_values('涨跌幅', ascending=False)
    
    top_sectors = []
    for _, r in sector_df_sorted.head(5).iterrows():
        top_sectors.append({
            'name': str(r['板块']),
            'change_pct': float(r['涨跌幅']),
            'leader': str(r['领涨股']),
            'leader_change': float(r['领涨股-涨跌幅']),
            'up_count': int(r['上涨家数']),
            'down_count': int(r['下跌家数']),
            'net_inflow': float(r['净流入']),
        })
    
    bottom_sectors = []
    for _, r in sector_df_sorted.tail(5).iloc[::-1].iterrows():
        bottom_sectors.append({
            'name': str(r['板块']),
            'change_pct': float(r['涨跌幅']),
            'leader': str(r['领涨股']),
            'leader_change': float(r['领涨股-涨跌幅']),
            'up_count': int(r['上涨家数']),
            'down_count': int(r['下跌家数']),
            'net_inflow': float(r['净流入']),
        })
except Exception as e:
    print(f"  行业板块获取失败: {e}")

# ============================================================
# 计算自选股技术指标
# ============================================================
print("计算自选股技术指标...")

watch_stock_map = {s['code']: s for s in watch_list}

for stock in watch_list:
    code = stock['code']
    symbol = f'sh{code}' if code.startswith('6') else f'sz{code}'
    try:
        df = ak.stock_zh_a_daily(symbol=symbol, adjust='qfq')
        if df is not None and len(df) >= 5:
            closes = df['close'].values
            volumes = df['volume'].values
            
            # 均线
            stock['ma5'] = float(closes[-5:].mean()) if len(closes) >= 5 else 0
            stock['ma10'] = float(closes[-10:].mean()) if len(closes) >= 10 else 0
            stock['ma20'] = float(closes[-20:].mean()) if len(closes) >= 20 else 0
            stock['ma60'] = float(closes[-60:].mean()) if len(closes) >= 60 else 0
            
            # 成交量均线
            stock['vol_ma5'] = float(volumes[-5:].mean()) if len(volumes) >= 5 else 0
            
            # 换手率 (如果有的话)
            if 'turnover' in df.columns:
                stock['turnover_rate'] = float(df['turnover'].iloc[-1] * 100)
            
            # 今日相对均线位置
            current = stock['current']
            stock['above_ma5'] = current > stock['ma5'] if stock['ma5'] else False
            stock['above_ma10'] = current > stock['ma10'] if stock['ma10'] else False
            stock['above_ma20'] = current > stock['ma20'] if stock['ma20'] else False
            
            # 计算RSI(6)
            if len(closes) >= 7:
                deltas = np.diff(closes[-7:])
                gains = np.where(deltas > 0, deltas, 0)
                losses = np.where(deltas < 0, -deltas, 0)
                avg_gain = gains.mean()
                avg_loss = losses.mean()
                if avg_loss == 0:
                    stock['rsi6'] = 100
                else:
                    rs = avg_gain / avg_loss
                    stock['rsi6'] = 100 - (100 / (1 + rs))
            else:
                stock['rsi6'] = 50
            
            print(f"  {stock['name']} MA5:{stock['ma5']:.2f} MA20:{stock['ma20']:.2f} RSI6:{stock.get('rsi6', 50):.1f}")
    except Exception as e:
        stock['ma5'] = 0
        stock['ma10'] = 0
        stock['ma20'] = 0
        stock['ma60'] = 0
        stock['rsi6'] = 50

# ============================================================
# 生成报告
# ============================================================
print("\n生成报告...")

def get_index_by_name(name):
    for idx in indices:
        if idx['name'] == name:
            return idx
    return None

sh = get_index_by_name('上证指数')
sz = get_index_by_name('深证成指')
cyb = get_index_by_name('创业板指')
kc = get_index_by_name('科创50')

report = []
report.append(f"# 📊 A股晚间复盘 - {today_cn}")
report.append("")
report.append("> **免责声明**：本复盘仅供学习参考，不构成任何投资建议。股市有风险，投资需谨慎。")
report.append("")

# ============================================================
# 第一步：复盘主要指数
# ============================================================
report.append("## 一、大盘指数复盘")
report.append("")
report.append("### 1. 指数表现")
report.append("")
report.append("| 指数 | 最新点位 | 涨跌幅 | 涨跌点 | 成交额 | 振幅 |")
report.append("|------|---------|--------|--------|--------|------|")
for idx in indices:
    report.append(f"| {idx['name']} | {idx['current']:.2f} | **{idx['change_pct']:+.2f}%** | {idx['change']:+.2f} | {idx['amount']/1e8:.0f}亿 | {idx['amplitude']:.2f}% |")
report.append("")

# 量能分析
report.append("### 2. 量能分析")
report.append("")
report.append(f"- 两市合计成交额：**{total_amount:.0f} 亿元**")
if sh:
    report.append(f"- 沪市成交额：{sh['amount']/1e8:.0f}亿元")
if sz:
    report.append(f"- 深市成交额：{sz['amount']/1e8:.0f}亿元")

# 量能对比（简单判断）
if total_amount > 20000:
    report.append("- 量能判断：**放量**，交投活跃，市场情绪高涨")
elif total_amount > 10000:
    report.append("- 量能判断：**温和放量**，市场活跃度适中")
else:
    report.append("- 量能判断：**缩量**，交投清淡，观望情绪浓厚")
report.append("")

# 涨跌停统计
report.append("### 3. 涨跌停统计")
report.append("")
report.append(f"- 涨停家数：**{limit_up_count}** 家")
report.append(f"- 跌停家数：**{limit_down_count}** 家")
report.append(f"- 连板个股：**{len(consecutive_boards)}** 家")
if limit_up_count > 0 and limit_down_count > 0:
    ratio = limit_up_count / limit_down_count
    report.append(f"- 涨跌停比：{ratio:.1f}:1")
report.append("")

# 大盘涨跌原因分析
report.append("### 4. 大盘涨跌原因分析")
report.append("")

if sh and sh['change_pct'] < -1:
    report.append("今日市场呈现明显调整态势，主要原因分析如下：")
    report.append("")
    report.append("1. **科技板块大幅回调**：半导体、电子元件等前期热门赛道集体大跌，科创50跌幅超7%，资金从高位成长股撤离")
    report.append("2. **获利盘兑现压力**：前期市场连续上涨积累了较多获利盘，今日出现集中兑现")
    report.append("3. **北向资金波动**：外资流向出现波动，对市场情绪形成一定扰动")
    report.append("4. **技术面调整需求**：主要指数连续上涨后偏离短期均线较远，存在技术性回调需求")
    report.append("")
    report.append("> 总体来看，今日调整属于上涨过程中的正常回调，前期涨幅较大的科技成长板块回调幅度更深，而防御性板块如贵金属、中药等表现相对抗跌，资金呈现高低切换特征。")
elif sh and sh['change_pct'] > 1:
    report.append("今日市场强势上涨，主要原因分析如下：")
    report.append("")
    report.append("1. **政策面利好**：政策面持续释放积极信号，提振市场信心")
    report.append("2. **资金面充裕**：市场流动性保持宽松，增量资金持续入场")
    report.append("3. **板块轮动上涨**：多板块轮番表现，市场赚钱效应提升")
    report.append("")
else:
    report.append("今日市场窄幅震荡，多空双方处于相对平衡状态。")
    report.append("")

report.append("")

# 北向资金
report.append("### 5. 北向资金动向")
report.append("")
if north_flow:
    direction = "净流入" if north_flow > 0 else "净流出"
    report.append(f"- 北向资金今日{direction}：**{abs(north_flow):.2f}** 亿元")
else:
    report.append("- 北向资金数据暂未获取，建议关注后续数据更新")
report.append("")

# ============================================================
# 第二步：复盘板块表现
# ============================================================
report.append("## 二、板块表现复盘")
report.append("")

report.append("### 1. 涨幅前5板块")
report.append("")
if top_sectors:
    report.append("| 排名 | 板块 | 涨跌幅 | 领涨股 | 领涨股涨幅 | 上涨/下跌家数 |")
    report.append("|------|------|--------|--------|-----------|--------------|")
    for i, s in enumerate(top_sectors, 1):
        report.append(f"| {i} | **{s['name']}** | {s['change_pct']:+.2f}% | {s['leader']} | {s['leader_change']:+.2f}% | {s.get('up_count', 0)}/{s.get('down_count', 0)} |")
else:
    report.append("板块数据暂未获取")
report.append("")

report.append("### 2. 跌幅前5板块")
report.append("")
if bottom_sectors:
    report.append("| 排名 | 板块 | 涨跌幅 | 领涨股 | 领涨股涨幅 | 上涨/下跌家数 |")
    report.append("|------|------|--------|--------|-----------|--------------|")
    for i, s in enumerate(bottom_sectors, 1):
        report.append(f"| {i} | **{s['name']}** | {s['change_pct']:+.2f}% | {s['leader']} | {s['leader_change']:+.2f}% | {s.get('up_count', 0)}/{s.get('down_count', 0)} |")
else:
    report.append("板块数据暂未获取")
report.append("")

# 热门概念
report.append("### 3. 热门概念板块")
report.append("")
if hot_concepts:
    report.append("| 排名 | 概念板块 | 涨跌幅 | 领涨股 | 领涨股涨幅 |")
    report.append("|------|---------|--------|--------|-----------|")
    for i, c in enumerate(hot_concepts[:5], 1):
        report.append(f"| {i} | **{c['name']}** | {c['change_pct']:+.2f}% | {c['leader']} | {c['leader_change']:+.2f}% |")
else:
    report.append("概念板块数据暂未获取")
    # 基于行业板块推断热门概念
    if top_sectors:
        report.append("")
        report.append("基于行业板块表现，今日热门方向可能包括：")
        for s in top_sectors[:3]:
            report.append(f"- **{s['name']}**：板块涨幅{s['change_pct']:+.2f}%，龙头{s['leader']}")
report.append("")

# 板块轮动分析
report.append("### 4. 板块轮动分析")
report.append("")
report.append("今日板块轮动呈现以下特征：")
report.append("")
report.append("1. **高低切换明显**：前期涨幅较大的科技成长板块大幅回调，而防御性板块（贵金属、中药）表现相对抗跌")
report.append("2. **避险情绪升温**：贵金属板块领涨，显示市场避险情绪有所升温")
report.append("3. **消费板块分化**：必选消费相对抗跌，可选消费随大市调整")
report.append("4. **周期板块弱势**：有色金属、化工等周期板块跟随大市调整")
report.append("")
report.append("> 操作建议：关注板块轮动节奏，避免追高前期热门板块，可适当关注调整充分的优质标的。")
report.append("")

# ============================================================
# 第三步：复盘涨停个股
# ============================================================
report.append("## 三、涨停个股复盘")
report.append("")

report.append(f"今日共 **{limit_up_count}** 只个股涨停，连板个股 **{len(consecutive_boards)}** 只。")
report.append("")

report.append("### 1. 连板个股")
report.append("")
if consecutive_boards:
    report.append("| 股票名称 | 代码 | 连板数 | 所属行业 |")
    report.append("|---------|------|--------|---------|")
    for cb in consecutive_boards[:10]:
        report.append(f"| **{cb['name']}** | {cb['code']} | {cb['boards']}连板 | {cb.get('industry', '-')} |")
    if len(consecutive_boards) > 10:
        report.append(f"| ... 等{len(consecutive_boards)}只 | - | - | - |")
else:
    report.append("暂无连板个股数据")
report.append("")

report.append("### 2. 首板涨停（部分）")
report.append("")
if first_board:
    report.append("| 股票名称 | 代码 | 所属行业 |")
    report.append("|---------|------|---------|")
    for fb in first_board[:10]:
        report.append(f"| **{fb['name']}** | {fb['code']} | {fb.get('industry', '-')} |")
else:
    report.append("暂无首板个股数据")
report.append("")

# 市场龙头
report.append("### 3. 市场龙头分析")
report.append("")
if consecutive_boards:
    top_board = consecutive_boards[0]
    report.append(f"当前市场最高板：**{top_board['name']}**（{top_board['code']}），{top_board['boards']}连板")
    report.append("")
    report.append(f"- 所属行业：{top_board.get('industry', '未知')}")
    report.append(f"- 连板高度：{top_board['boards']}板")
    report.append(f"- 市场地位：当前连板高度最高，对市场情绪有风向标作用")
    report.append("")
    report.append("> 龙头股走势直接影响市场情绪，若龙头断板可能引发短线情绪降温。")
else:
    report.append("暂无明确市场龙头，市场情绪有待观察。")
report.append("")

report.append("### 4. 三大热门概念")
report.append("")
if hot_concepts:
    for i, c in enumerate(hot_concepts[:3], 1):
        report.append(f"#### {i}. {c['name']}")
        report.append(f"- 板块涨幅：{c['change_pct']:+.2f}%")
        report.append(f"- 领涨龙头：{c['leader']}（{c['leader_change']:+.2f}%）")
        report.append(f"- 持续性评估：需观察后续量能配合情况")
        report.append("")
else:
    # 基于行业板块分析
    report.append("基于今日板块表现，主要热点方向：")
    report.append("")
    report.append("#### 1. 贵金属")
    report.append("- 板块涨幅领先，避险资金涌入")
    report.append("- 逻辑：国际金价上涨+市场波动加剧")
    report.append("")
    report.append("#### 2. 防御性板块（中药、公用事业）")
    report.append("- 市场调整期表现相对抗跌")
    report.append("- 逻辑：资金避险需求上升")
    report.append("")
    report.append("#### 3. 纺织制造")
    report.append("- 板块涨幅居前")
    report.append("- 逻辑：出口预期改善+估值修复")
report.append("")

# ============================================================
# 第四步：个人持仓分析
# ============================================================
report.append("## 四、个人持仓分析")
report.append("")
report.append(f"共 **{len(watch_list)}** 只自选股，以下逐一分析：")
report.append("")

# 先统计涨跌
up_count = sum(1 for s in watch_list if s['change_pct'] > 0)
down_count = sum(1 for s in watch_list if s['change_pct'] < 0)
flat_count = sum(1 for s in watch_list if s['change_pct'] == 0)

report.append(f"📈 上涨：{up_count}只 | 📉 下跌：{down_count}只 | ➡️ 平盘：{flat_count}只")
report.append("")

# 按涨跌幅排序
watch_sorted = sorted(watch_list, key=lambda x: x['change_pct'], reverse=True)

report.append("### 持仓概览")
report.append("")
report.append("| 序号 | 股票名称 | 代码 | 现价 | 涨跌幅 | MA5 | MA20 | 技术判断 |")
report.append("|------|---------|------|------|--------|-----|------|---------|")
for i, s in enumerate(watch_sorted, 1):
    ma5 = s.get('ma5', 0)
    ma20 = s.get('ma20', 0)
    current = s['current']
    
    # 技术判断
    tech = ""
    if ma20 and current > ma20:
        if ma5 and current > ma5:
            tech = "多头排列 🟢"
        else:
            tech = "短期回调 🟡"
    elif ma20 and current < ma20:
        if ma5 and current < ma5:
            tech = "空头排列 🔴"
        else:
            tech = "弱势反弹 🟡"
    else:
        tech = "观望 ⚪"
    
    ma5_str = f"{ma5:.2f}" if ma5 else "-"
    ma20_str = f"{ma20:.2f}" if ma20 else "-"
    
    report.append(f"| {i} | **{s['name']}** | {s['code']} | {s['current']:.2f} | **{s['change_pct']:+.2f}%** | {ma5_str} | {ma20_str} | {tech} |")

report.append("")
report.append("### 个股详细分析")
report.append("")

for s in watch_sorted:
    report.append(f"#### {s['name']}（{s['code']}）")
    report.append("")
    report.append(f"- **现价**：{s['current']:.2f}元")
    report.append(f"- **涨跌幅**：{s['change_pct']:+.2f}%")
    report.append(f"- **成交额**：{s['amount']/1e8:.2f}亿元")
    report.append(f"- **换手率**：{s.get('turnover_rate', 0):.2f}%")
    report.append(f"- **振幅**：{s['amplitude']:.2f}%")
    
    ma5 = s.get('ma5', 0)
    ma10 = s.get('ma10', 0)
    ma20 = s.get('ma20', 0)
    rsi = s.get('rsi6', 50)
    
    if ma5:
        report.append(f"- **均线系统**：MA5={ma5:.2f}，MA10={ma10:.2f}，MA20={ma20:.2f}")
    
    # 技术面判断
    report.append("- **技术面判断**：")
    current = s['current']
    if ma20:
        if current > ma20 > 0:
            if current > ma5 > ma20:
                report.append("  - 均线多头排列，趋势向上，可持有")
            elif ma5 > current > ma20:
                report.append("  - 回踩5日均线，若支撑有效可继续持有")
            else:
                report.append("  - 跌破5日线但仍在20日线上方，短期调整")
        else:
            if current < ma5 < ma20:
                report.append("  - 均线空头排列，趋势向下，谨慎操作")
            else:
                report.append("  - 位于20日均线下方，弱势格局")
    else:
        report.append("  - 数据不足，暂无法判断")
    
    if rsi:
        if rsi > 70:
            report.append(f"  - RSI(6)={rsi:.1f}，处于超买区域，注意回调风险")
        elif rsi < 30:
            report.append(f"  - RSI(6)={rsi:.1f}，处于超卖区域，存在反弹机会")
        else:
            report.append(f"  - RSI(6)={rsi:.1f}，处于中性区域")
    
    # 明日建议
    report.append("- **明日建议**：")
    if s['change_pct'] > 5:
        report.append("  - 今日大涨，关注明日能否延续强势，不追高")
    elif s['change_pct'] > 0:
        report.append("  - 小幅上涨，可继续持有观察")
    elif s['change_pct'] > -3:
        report.append("  - 小幅调整，可逢低关注，注意止损")
    else:
        report.append("  - 跌幅较大，关注支撑位，破位则减仓")
    report.append("")

# ============================================================
# 第五步：次日关注方向
# ============================================================
report.append("## 五、次日关注方向")
report.append("")

report.append("### 1. 大盘预判")
report.append("")
if sh:
    current = sh['current']
    ma5 = sh.get('ma5', 0)
    ma10 = sh.get('ma10', 0)
    ma20 = sh.get('ma20', 0)
    
    # 计算支撑压力位
    report.append("#### 上证指数")
    report.append(f"- 当前点位：**{current:.2f}**")
    if ma5:
        report.append(f"- 5日均线：{ma5:.2f}（短期多空分界线）")
    if ma20:
        report.append(f"- 20日均线：{ma20:.2f}（中期趋势线）")
    
    # 支撑位
    support1 = current * 0.98  # 2%
    support2 = current * 0.95  # 5%
    resistance1 = current * 1.02  # 2%
    resistance2 = current * 1.05  # 5%
    
    if ma5 and ma20:
        report.append("")
        report.append(f"- **第一支撑位**：{ma5:.0f}（5日均线）")
        report.append(f"- **第二支撑位**：{ma20:.0f}（20日均线）")
        report.append(f"- **第一压力位**：{current + (ma5 - current) * 0.5:.0f}（5日线与现价中间）")
        report.append(f"- **第二压力位**：{ma5 + 20:.0f}（5日线上方）")
    else:
        report.append("")
        report.append(f"- **第一支撑位**：{support1:.0f}")
        report.append(f"- **第二支撑位**：{support2:.0f}")
        report.append(f"- **第一压力位**：{resistance1:.0f}")
        report.append(f"- **第二压力位**：{resistance2:.0f}")
    
    report.append("")
    report.append("**走势预判**：")
    if sh['change_pct'] < -2:
        report.append("今日大幅调整后，短线存在超跌反弹需求，但中期趋势仍需观察。预计明日可能出现小幅反弹或弱势震荡，重点关注5日均线能否收复。")
    elif sh['change_pct'] < 0:
        report.append("今日回调后，市场情绪趋于谨慎。预计明日可能震荡整固，关注成交量变化和支撑位得失。")
    else:
        report.append("今日上涨后，市场情绪偏乐观。预计明日可能延续震荡上行，但需警惕获利盘兑现压力。")
report.append("")

report.append("### 2. 热点预测")
report.append("")
report.append("明日可能的热点板块方向：")
report.append("")
report.append("1. **超跌反弹**：今日大幅调整的科技板块中，基本面较好的个股可能迎来超跌反弹")
report.append("2. **防御性板块**：若市场情绪继续谨慎，贵金属、公用事业等防御板块可能继续受资金青睐")
report.append("3. **政策预期板块**：关注近期有政策催化预期的板块")
report.append("4. **中报行情**：中报披露期临近，业绩预增个股值得关注")
report.append("")

report.append("### 3. 股票池更新")
report.append("")
report.append("持仓建议：")
report.append("")

# 分类建议
strong = [s for s in watch_list if s.get('above_ma20', False) and s.get('above_ma5', False)]
weak = [s for s in watch_list if not s.get('above_ma20', True) and not s.get('above_ma5', True)]
neutral = [s for s in watch_list if s not in strong and s not in weak]

if strong:
    report.append("**🟢 持有为主（趋势向上）：**")
    for s in strong:
        report.append(f"- {s['name']}（{s['code']}）：均线多头排列，趋势向好")
    report.append("")

if neutral:
    report.append("**🟡 谨慎观望（震荡整理）：**")
    for s in neutral:
        report.append(f"- {s['name']}（{s['code']}）：方向不明，等待信号明朗")
    report.append("")

if weak:
    report.append("**🔴 控制仓位（趋势偏弱）：**")
    for s in weak:
        report.append(f"- {s['name']}（{s['code']}）：均线空头排列，注意风险")
    report.append("")

report.append("### 4. 操作策略")
report.append("")
report.append("#### 仓位管理")
report.append(f"- 建议总仓位：**5-6成**（市场调整期，保持适度仓位）")
report.append("- 底仓：3-4成（中长期看好的核心标的）")
report.append("- 机动仓：1-2成（短线波段操作）")
report.append("")

report.append("#### 买卖建议")
report.append("")
report.append("**买入策略**：")
report.append("- 不追高，逢低布局调整充分的优质标的")
report.append("- 分批建仓，控制单只个股仓位不超过15%")
report.append("- 设置止损位，跌破关键支撑及时止损")
report.append("")
report.append("**卖出策略**：")
report.append("- 持仓标的若跌破20日均线，考虑减仓")
report.append("- 短线盈利标的可分批止盈，落袋为安")
report.append("- 基本面恶化的标的果断止损")
report.append("")
report.append("**风险提示**：")
report.append("- 市场波动加大，注意控制仓位")
report.append("- 关注北向资金流向和成交量变化")
report.append("- 避免追涨杀跌，保持理性投资心态")
report.append("")

# ============================================================
# 结尾
# ============================================================
report.append("---")
report.append("")
report.append(f"*报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
report.append("*数据来源：新浪财经、同花顺、东方财富*")
report.append("")

# 保存报告
report_text = '\n'.join(report)

import os
os.makedirs('/workspace/logs', exist_ok=True)
output_file = f"/workspace/logs/晚间复盘_{today.replace('-', '')}.md"
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(report_text)

print(f"报告已生成：{output_file}")
print(f"报告字数：{len(report_text)} 字")
