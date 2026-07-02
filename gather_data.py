#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests
import json
from datetime import datetime
import warnings
import time
import random

warnings.filterwarnings("ignore")

print("=" * 60)
print("A股晚间复盘数据采集 - Sina数据源")
print("=" * 60)

today = datetime.now().strftime('%Y%m%d')
print(f"日期: {today}")

HEADERS = {
    'Referer': 'https://finance.sina.com.cn',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

results = {}

# ============================================================
# 第一步：主要指数
# ============================================================
print("\n[1/7] 采集主要指数...")

def get_sina_quotes(symbols):
    """从新浪获取实时行情"""
    url = f'https://hq.sinajs.cn/list={symbols}'
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.encoding = 'gbk'
    lines = resp.text.strip().split('\n')
    quotes = {}
    for line in lines:
        if '=' not in line:
            continue
        parts = line.split('=')
        code = parts[0].replace('var hq_str_', '').strip()
        data = parts[1].strip().strip(';').strip('"')
        fields = data.split(',')
        if len(fields) >= 32 and fields[0]:
            quotes[code] = {
                'name': fields[0],
                'open': float(fields[1]) if fields[1] else 0,
                'prev_close': float(fields[2]) if fields[2] else 0,
                'current': float(fields[3]) if fields[3] else 0,
                'high': float(fields[4]) if fields[4] else 0,
                'low': float(fields[5]) if fields[5] else 0,
                'volume': float(fields[8]) if fields[8] else 0,
                'amount': float(fields[9]) if fields[9] else 0,
                'date': fields[30] if len(fields) > 30 else '',
                'time': fields[31] if len(fields) > 31 else '',
            }
            q = quotes[code]
            q['change'] = q['current'] - q['prev_close']
            q['change_pct'] = (q['change'] / q['prev_close'] * 100) if q['prev_close'] else 0
            q['amplitude'] = ((q['high'] - q['low']) / q['prev_close'] * 100) if q['prev_close'] else 0
    return quotes

index_symbols = 'sh000001,sz399001,sz399006,sh000688'
index_quotes = get_sina_quotes(index_symbols)

index_name_map = {
    'sh000001': '上证指数',
    'sz399001': '深证成指',
    'sz399006': '创业板指',
    'sh000688': '科创50',
}

indices_data = []
for code, name in index_name_map.items():
    if code in index_quotes:
        q = index_quotes[code]
        indices_data.append({
            'code': code,
            'name': name,
            'current': q['current'],
            'change': q['change'],
            'change_pct': q['change_pct'],
            'open': q['open'],
            'high': q['high'],
            'low': q['low'],
            'prev_close': q['prev_close'],
            'volume': q['volume'],
            'amount': q['amount'],
            'amplitude': q['amplitude'],
        })
        print(f"  {name}: {q['current']:.2f} ({q['change_pct']:+.2f}%) 成交额:{q['amount']/1e8:.0f}亿")

results['indices'] = indices_data

# 两市成交额
sh_amount = index_quotes.get('sh000001', {}).get('amount', 0)
sz_amount = index_quotes.get('sz399001', {}).get('amount', 0)
total_amount = (sh_amount + sz_amount) / 1e8
results['total_amount'] = total_amount
print(f"  两市合计成交额: {total_amount:.0f} 亿元")

time.sleep(0.5)

# ============================================================
# 第二步：涨跌停统计 (从之前采集的json获取)
# ============================================================
print("\n[2/7] 采集涨跌停数据...")
import akshare as ak

try:
    limit_up_df = ak.stock_zt_pool_em(date=today)
    limit_up_count = len(limit_up_df)
    print(f"  涨停家数: {limit_up_count}")
    
    # 连板股
    if '连板数' in limit_up_df.columns:
        consecutive = limit_up_df[limit_up_df['连板数'] >= 2].sort_values('连板数', ascending=False)
        consecutive_list = []
        for _, r in consecutive.iterrows():
            consecutive_list.append({
                'code': str(r['代码']),
                'name': str(r['名称']),
                'boards': int(r['连板数']),
                'reason': str(r.get('涨停统计', '')),
                'industry': str(r.get('所属行业', '')),
            })
        results['consecutive_boards'] = consecutive_list
        print(f"  连板股数: {len(consecutive_list)}")
        for cb in consecutive_list[:5]:
            print(f"    {cb['name']}({cb['code']}): {cb['boards']}连板")
    else:
        results['consecutive_boards'] = []
    
    # 首板
    if '连板数' in limit_up_df.columns:
        first_board_df = limit_up_df[limit_up_df['连板数'] == 1]
    else:
        first_board_df = limit_up_df
    first_board_list = []
    for _, r in first_board_df.head(15).iterrows():
        first_board_list.append({
            'code': str(r['代码']),
            'name': str(r['名称']),
            'industry': str(r.get('所属行业', '')),
            'reason': str(r.get('涨停统计', '')),
        })
    results['first_board'] = first_board_list
    results['limit_up_count'] = limit_up_count
except Exception as e:
    print(f"  涨停数据失败: {e}")
    results['limit_up_count'] = 0
    results['consecutive_boards'] = []
    results['first_board'] = []

try:
    limit_down_df = ak.stock_zt_pool_dtgc_em(date=today)
    limit_down_count = len(limit_down_df)
    results['limit_down_count'] = limit_down_count
    print(f"  跌停家数: {limit_down_count}")
except Exception as e:
    print(f"  跌停数据失败: {e}")
    results['limit_down_count'] = 0

time.sleep(0.5)

# ============================================================
# 第三步：板块排行 (尝试从akshare的其他接口获取)
# ============================================================
print("\n[3/7] 采集板块排行数据...")

# 尝试使用行业板块
try:
    # 试试东方财富的板块接口（可能被封），改用其他方式
    sector_df = ak.stock_board_industry_name_em()
    sector_df_sorted = sector_df.sort_values('涨跌幅', ascending=False)
    
    top5 = []
    for _, r in sector_df_sorted.head(5).iterrows():
        top5.append({
            'name': str(r['板块名称']),
            'change_pct': float(r['涨跌幅']),
            'leader': str(r.get('领涨股票', '')),
            'leader_change': float(r.get('领涨股票-涨跌幅', 0)),
        })
    results['top_sectors'] = top5
    
    bottom5 = []
    for _, r in sector_df_sorted.tail(5).iloc[::-1].iterrows():
        bottom5.append({
            'name': str(r['板块名称']),
            'change_pct': float(r['涨跌幅']),
            'leader': str(r.get('领涨股票', '')),
            'leader_change': float(r.get('领涨股票-涨跌幅', 0)),
        })
    results['bottom_sectors'] = bottom5
    
    print(f"  领涨板块: {[s['name'] for s in top5]}")
    print(f"  领跌板块: {[s['name'] for s in bottom5]}")
except Exception as e:
    print(f"  行业板块采集失败: {e}")
    # 尝试用同花顺板块
    try:
        sector_df = ak.stock_board_industry_summary_ths()
        print(f"  [THS] 行业板块: {len(sector_df)}")
    except:
        pass
    results['top_sectors'] = []
    results['bottom_sectors'] = []

time.sleep(0.5)

# ============================================================
# 第四步：概念板块
# ============================================================
print("\n[4/7] 采集概念板块数据...")
try:
    concept_df = ak.stock_board_concept_name_em()
    concept_df_sorted = concept_df.sort_values('涨跌幅', ascending=False)
    
    hot_concepts = []
    for _, r in concept_df_sorted.head(10).iterrows():
        hot_concepts.append({
            'name': str(r['板块名称']),
            'change_pct': float(r['涨跌幅']),
            'leader': str(r.get('领涨股票', '')),
            'leader_change': float(r.get('领涨股票-涨跌幅', 0)),
        })
    results['hot_concepts'] = hot_concepts
    print(f"  热门概念: {[c['name'] for c in hot_concepts[:5]]}")
except Exception as e:
    print(f"  概念板块采集失败: {e}")
    results['hot_concepts'] = []

time.sleep(0.5)

# ============================================================
# 第五步：自选股数据
# ============================================================
print("\n[5/7] 采集自选股数据...")

watch_list = [
    ('sh600519', '贵州茅台'),
    ('sz300750', '宁德时代'),
    ('sz002594', '比亚迪'),
    ('sz000601', '力帆科技'),
    ('sh600666', '瑞芯微'),
    ('sh601857', '中国石油'),
    ('sh601015', '陕西黑猫'),
    ('sh600815', '厦工股份'),
    ('sz002490', '山东墨龙'),
    ('sh600095', '哈高科'),
    ('sz002840', '华统股份'),
    ('sz000735', '罗牛山'),
    ('sz300059', '东方财富'),
    ('sh600313', '农发种业'),
    ('sh600900', '长江电力'),
    ('sh601868', '能建股份'),
    ('sz002015', '霞客环保'),
]

watch_symbols = ','.join([w[0] for w in watch_list])
watch_quotes = get_sina_quotes(watch_symbols)

# 获取个股详细数据（成交量、换手率等）
# Sina格式补充
watch_data = []
for code, name in watch_list:
    if code in watch_quotes:
        q = watch_quotes[code]
        stock_info = {
            'code': code.replace('sh', '').replace('sz', ''),
            'name': name,
            'current': q['current'],
            'change_pct': q['change_pct'],
            'change': q['change'],
            'open': q['open'],
            'high': q['high'],
            'low': q['low'],
            'prev_close': q['prev_close'],
            'volume': q['volume'],
            'amount': q['amount'],
            'amplitude': q['amplitude'],
        }
        watch_data.append(stock_info)
        print(f"  {name}({code}): {q['current']:.2f} ({q['change_pct']:+.2f}%)")

results['watch_list'] = watch_data

time.sleep(0.5)

# ============================================================
# 第六步：补充技术面数据 (获取K线数据计算均线)
# ============================================================
print("\n[6/7] 采集K线数据计算技术指标...")

def get_daily_kline(symbol, days=60):
    """获取日线数据"""
    try:
        df = ak.stock_zh_index_daily(symbol=symbol) if '000001' in symbol or '399' in symbol else None
        if df is None:
            # 个股
            code = symbol.replace('sh', '').replace('sz', '')
            df = ak.stock_zh_a_hist(symbol=code, period="daily", adjust="qfq")
        if df is not None and not df.empty:
            return df.tail(days)
    except:
        pass
    return None

# 计算指数的均线
for idx in results['indices']:
    symbol = idx['code']
    try:
        df = ak.stock_zh_index_daily(symbol=symbol)
        if df is not None and len(df) >= 20:
            closes = df['close'].values
            idx['ma5'] = float(closes[-5:].mean())
            idx['ma10'] = float(closes[-10:].mean())
            idx['ma20'] = float(closes[-20:].mean())
            idx['ma60'] = float(closes[-60:].mean()) if len(closes) >= 60 else 0
            print(f"  {idx['name']} MA5:{idx['ma5']:.2f} MA10:{idx['ma10']:.2f} MA20:{idx['ma20']:.2f}")
    except Exception as e:
        pass

time.sleep(0.5)

# ============================================================
# 第七步：北向资金
# ============================================================
print("\n[7/7] 采集北向资金数据...")
try:
    # 尝试获取北向资金
    df = ak.stock_hsgt_north_net_flow_in_em(symbol="北上")
    if df is not None and not df.empty:
        latest = df.iloc[-1]
        north_flow = float(latest.get('当日净流入', latest.get('净流入', 0))) / 1e8
        results['north_flow'] = north_flow
        print(f"  北向资金净流入: {north_flow:.2f}亿")
    else:
        results['north_flow'] = 0
except Exception as e:
    print(f"  北向资金采集失败: {e}")
    results['north_flow'] = 0

# ============================================================
# 保存结果
# ============================================================
output_file = '/workspace/market_data.json'
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2, default=str)

print(f"\n数据采集完成，已保存到 {output_file}")
print("=" * 60)
