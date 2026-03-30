"""
中国共同基金市场风险调整后绩效研究
基于60个月度数据的实证分析
==========================================
Comprehensive Risk-Adjusted Performance Analysis
Period: Nov 2015 - Oct 2020 (60 months)
"""

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from scipy import stats
from scipy.optimize import minimize
import warnings
warnings.filterwarnings('ignore')
np.random.seed(42)

fm.fontManager.addfont('/usr/share/fonts/truetype/chinese/SimHei.ttf')
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.dpi'] = 150

OUT = '/home/z/my-project/download/'
FILE = '/home/z/my-project/upload/69ca559a6bd5e5d2b3978708_Mutual Funds Portfolio - eileen zhang.xlsx'

# ============================================================
# 1. DATA LOADING
# ============================================================
print("=" * 70)
print("1. 数据加载与预处理")
print("=" * 70)

import openpyxl
wb = openpyxl.load_workbook(FILE, data_only=True)
ws = wb['MF Monthly closing prices']

# Parse structure: category headers and fund rows
categories = {}
current_cat = None
fund_rows = []

for row_idx in range(5, ws.max_row + 1):
    name = ws.cell(row=row_idx, column=2).value
    if name is None:
        continue
    name = str(name).strip()
    # Category headers
    cat_map = {
        'Lg-Cap': 'Large-Cap', 'Sm-Cap': 'Small-Cap',
        'Emerg Mkts': 'Emerging Market', 'Devlp Mkts': 'Developed Market',
        'Real Asset': 'Real Asset', 'Corp Bond': 'Corporate Bond',
        "Gov't Bond": 'Government Bond',
    }
    if name in cat_map:
        current_cat = cat_map[name]
        continue
    # Fund row: read prices from col 3 onwards
    prices = []
    for col in range(3, ws.max_column + 1):
        v = ws.cell(row=row_idx, column=col).value
        if v is not None:
            try:
                prices.append(float(v))
            except (ValueError, TypeError):
                break
    if len(prices) >= 60 and current_cat:
        fund_rows.append({'fund': name, 'category': current_cat, 'prices': prices[:60]})

df_prices = pd.DataFrame(fund_rows)
print(f"  加载 {len(df_prices)} 只基金, {len(df_prices.iloc[0]['prices'])} 个月度价格")

# Build prices matrix
funds = df_prices['fund'].tolist()
cats = df_prices['category'].tolist()
price_matrix = np.array([r['prices'] for r in fund_rows])  # (N, 60)
dates = pd.date_range('2015-11-01', periods=60, freq='MS')

# Monthly returns
returns = np.diff(np.log(price_matrix), axis=1)  # log returns (N, 59)
N, T = returns.shape

# Risk-free rate: 1.5% annual
RF_ANNUAL = 0.015
RF_MONTHLY = RF_ANNUAL / 12

# Market benchmark: equal-weight equity funds
equity_mask = np.array([c in ['Large-Cap', 'Small-Cap', 'Emerging Market', 'Developed Market'] for c in cats])
market_ret = returns[equity_mask].mean(axis=0)
excess_market = market_ret - RF_MONTHLY

print(f"  无风险利率 (年化): {RF_ANNUAL*100:.2f}%")
print(f"  市场基准: {equity_mask.sum()} 只股票型基金等权组合")
print(f"  基准年化收益率: {market_ret.mean()*12*100:.2f}%")

for cat in ['Large-Cap', 'Small-Cap', 'Emerging Market', 'Developed Market', 'Real Asset', 'Corporate Bond', 'Government Bond']:
    n = sum(1 for c in cats if c == cat)
    fnames = [funds[i] for i in range(N) if cats[i] == cat]
    print(f"  {cat}: {n} 只 — {', '.join(fnames)}")

# ============================================================
# 2. DESCRIPTIVE STATISTICS
# ============================================================
print("\n" + "=" * 70)
print("2. 描述性统计")
print("=" * 70)

desc_rows = []
for i in range(N):
    r = returns[i]
    mu = r.mean()
    sigma = r.std(ddof=1)
    ann_ret = mu * 12
    ann_vol = sigma * np.sqrt(12)
    desc_rows.append({
        '基金代码': funds[i], '类别': cats[i],
        '月均收益率(%)': mu * 100,
        '年化收益率(%)': ann_ret * 100,
        '月标准差(%)': sigma * 100,
        '年化标准差(%)': ann_vol * 100,
        '偏度': float(stats.skew(r)),
        '峰度': float(stats.kurtosis(r)),
        '最小值(%)': r.min() * 100,
        '最大值(%)': r.max() * 100,
        '正收益月份': int((r > 0).sum()),
        '负收益月份': int((r <= 0).sum()),
    })

desc_df = pd.DataFrame(desc_rows)
desc_df = desc_df.sort_values('年化收益率(%)', ascending=False)
print(desc_df.to_string(index=False))
desc_df.to_csv(f'{OUT}mf_descriptive_stats.csv', index=False, float_format='%.4f')

# ============================================================
# 3. RISK METRICS
# ============================================================
print("\n" + "=" * 70)
print("3. 风险指标计算")
print("=" * 70)

risk_rows = []
for i in range(N):
    r = returns[i]
    sigma = r.std(ddof=1)
    ann_vol = sigma * np.sqrt(12)
    
    # Downside deviation (monthly)
    excess = r - RF_MONTHLY
    downside = excess[excess < 0]
    dd = np.sqrt(np.mean(downside**2)) if len(downside) > 0 else 0
    ann_dd = dd * np.sqrt(12)
    
    # Max drawdown
    cum = np.exp(np.cumsum(r))
    peak = np.maximum.accumulate(cum)
    drawdown = (cum - peak) / peak
    mdd = drawdown.min()
    
    # VaR & CVaR (95%)
    var95 = np.percentile(r, 5)
    cvar95 = r[r <= var95].mean()
    
    risk_rows.append({
        '基金代码': funds[i], '类别': cats[i],
        '年化波动率(%)': ann_vol * 100,
        '下行偏差(%)': ann_dd * 100,
        '最大回撤(%)': mdd * 100,
        'VaR(95%)(%)': var95 * 100,
        'CVaR(95%)(%)': cvar95 * 100,
    })

risk_df = pd.DataFrame(risk_rows)
print(risk_df.to_string(index=False))
risk_df.to_csv(f'{OUT}mf_risk_metrics.csv', index=False, float_format='%.4f')

# ============================================================
# 4. RISK-ADJUSTED PERFORMANCE
# ============================================================
print("\n" + "=" * 70)
print("4. 风险调整后绩效指标")
print("=" * 70)

perf_rows = []
for i in range(N):
    r = returns[i]
    mu = r.mean()
    sigma = r.std(ddof=1)
    ann_ret = mu * 12
    ann_vol = sigma * np.sqrt(12)
    excess = r - RF_MONTHLY
    
    # CAPM regression
    slope, intercept, r_value, p_value, std_err = stats.linregress(excess_market, excess)
    beta = slope
    alpha_ann = intercept * 12  # annualized alpha
    r_sq = r_value**2
    
    # Sharpe Ratio (annualized)
    sharpe = (mu - RF_MONTHLY) / sigma if sigma > 0 else 0
    
    # Treynor Ratio
    treynor = (ann_ret - RF_ANNUAL) / beta if abs(beta) > 1e-6 else 0
    
    # Sortino Ratio
    downside = excess[excess < 0]
    dd = np.sqrt(np.mean(downside**2)) if len(downside) > 0 else 1e-10
    sortino = (mu - RF_MONTHLY) / dd
    
    # M² (Modigliani-Modigliani)
    m2 = sharpe * (excess_market.std() * np.sqrt(12)) + RF_ANNUAL
    
    # Information Ratio
    tracking = r - market_ret
    ir = tracking.mean() / tracking.std(ddof=1) if tracking.std(ddof=1) > 0 else 0
    
    # Calmar Ratio
    cum = np.exp(np.cumsum(r))
    peak = np.maximum.accumulate(cum)
    mdd = ((cum - peak) / peak).min()
    calmar = (ann_ret - RF_ANNUAL) / abs(mdd) if abs(mdd) > 1e-6 else 0
    
    perf_rows.append({
        '基金代码': funds[i], '类别': cats[i],
        '年化收益率(%)': ann_ret * 100,
        'Beta': beta,
        'Jensen Alpha(%)': alpha_ann * 100,
        'R²': r_sq,
        'Sharpe Ratio': sharpe,
        'Treynor Ratio': treynor,
        'Sortino Ratio': sortino,
        'M²(%)': m2 * 100,
        'Info Ratio': ir,
        'Calmar Ratio': calmar,
    })

perf_df = pd.DataFrame(perf_rows)
perf_df = perf_df.sort_values('Sharpe Ratio', ascending=False)
print("\n--- 按 Sharpe Ratio 排名 ---")
print(perf_df.to_string(index=False))
perf_df.to_csv(f'{OUT}mf_risk_adjusted_performance.csv', index=False, float_format='%.4f')

# ============================================================
# 5. CAPM REGRESSION
# ============================================================
print("\n" + "=" * 70)
print("5. CAPM 回归分析")
print("=" * 70)

capm_rows = []
for i in range(N):
    r = returns[i]
    excess = r - RF_MONTHLY
    slope, intercept, r_value, p_value, std_err = stats.linregress(excess_market, excess)
    
    # Residual-based alpha t-test
    residuals = excess - (intercept + slope * excess_market)
    se_alpha = residuals.std(ddof=2) / np.sqrt(T)
    t_alpha = intercept / se_alpha if se_alpha > 0 else 0
    p_alpha = 2 * (1 - stats.t.cdf(abs(t_alpha), T - 2))
    sig = '***' if p_alpha < 0.001 else '**' if p_alpha < 0.01 else '*' if p_alpha < 0.05 else 'n.s.'
    
    capm_rows.append({
        '基金代码': funds[i], '类别': cats[i],
        'Alpha(年化%)': intercept * 12 * 100,
        'Beta': slope,
        'R²': r_value**2,
        'Alpha显著': sig,
    })

capm_df = pd.DataFrame(capm_rows)
capm_df = capm_df.sort_values('Alpha(年化%)', ascending=False)
print(capm_df.to_string(index=False))
capm_df.to_csv(f'{OUT}mf_capm_regression.csv', index=False, float_format='%.4f')

# ============================================================
# 6. CATEGORY ANALYSIS
# ============================================================
print("\n" + "=" * 70)
print("6. 资产类别层面分析")
print("=" * 70)

cat_names_cn = {
    'Large-Cap': '大盘股', 'Small-Cap': '小盘股',
    'Emerging Market': '新兴市场', 'Developed Market': '发达市场',
    'Real Asset': '不动产', 'Corporate Bond': '企业债', 'Government Bond': '政府债',
}

cat_rows = []
for cat in ['Large-Cap', 'Small-Cap', 'Emerging Market', 'Developed Market', 'Real Asset', 'Corporate Bond', 'Government Bond']:
    mask = np.array([c == cat for c in cats])
    if mask.sum() == 0:
        continue
    cat_ret = returns[mask]
    cat_mean = cat_ret.mean(axis=0)
    mu = cat_mean.mean()
    sigma = cat_mean.std(ddof=1)
    
    excess = cat_mean - RF_MONTHLY
    slope, intercept, r_value, _, _ = stats.linregress(excess_market, excess)
    
    downside = excess[excess < 0]
    dd = np.sqrt(np.mean(downside**2)) if len(downside) > 0 else 1e-10
    
    cum = np.exp(np.cumsum(cat_mean))
    peak = np.maximum.accumulate(cum)
    mdd = ((cum - peak) / peak).min()
    
    cat_rows.append({
        '资产类别': f"{cat} ({cat_names_cn[cat]})",
        '年化收益率(%)': mu * 12 * 100,
        '年化波动率(%)': sigma * np.sqrt(12) * 100,
        'Sharpe Ratio': (mu - RF_MONTHLY) / sigma if sigma > 0 else 0,
        'Sortino Ratio': (mu - RF_MONTHLY) / dd,
        'Beta': slope,
        'Jensen Alpha(%)': intercept * 12 * 100,
        '最大回撤(%)': mdd * 100,
        'R²': r_value**2,
    })

cat_df = pd.DataFrame(cat_rows)
print(cat_df.to_string(index=False))
cat_df.to_csv(f'{OUT}mf_category_analysis.csv', index=False, float_format='%.4f')

# ============================================================
# 7. CORRELATION MATRIX
# ============================================================
print("\n" + "=" * 70)
print("7. 基金收益率相关系数矩阵")
print("=" * 70)

corr = pd.DataFrame(returns.T, columns=funds).corr()
corr.to_csv(f'{OUT}mf_correlation_matrix.csv', float_format='%.4f')

# Average correlation within and between categories
print("\n类别内平均相关系数:")
for cat in ['Large-Cap', 'Small-Cap', 'Emerging Market', 'Developed Market', 'Real Asset', 'Corporate Bond', 'Government Bond']:
    mask = [c == cat for c in cats]
    idx = [i for i, m in enumerate(mask) if m]
    if len(idx) > 1:
        sub = corr.iloc[idx, idx].values
        avg = (sub.sum() - len(idx)) / (len(idx) * (len(idx) - 1))
        print(f"  {cat}: {avg:.4f}")

# ============================================================
# 8. PORTFOLIO OPTIMIZATION
# ============================================================
print("\n" + "=" * 70)
print("8. 均值-方差投资组合优化")
print("=" * 70)

mean_ret = returns.mean(axis=1)
cov_mat = np.cov(returns)

def port_sharpe(w):
    rp = w @ mean_ret
    sp = np.sqrt(w @ cov_mat @ w)
    return -(rp - RF_MONTHLY) / sp if sp > 1e-10 else 0

def port_vol(w):
    return np.sqrt(w @ cov_mat @ w)

# Equal weight
w_eq = np.ones(N) / N
eq_ret = w_eq @ mean_ret * 12
eq_vol = np.sqrt(w_eq @ cov_mat @ w_eq) * np.sqrt(12)
eq_sharpe = (w_eq @ mean_ret - RF_MONTHLY) / np.sqrt(w_eq @ cov_mat @ w_eq)

# Min variance
cons = [{'type': 'eq', 'fun': lambda w: w.sum() - 1}]
bnds = [(0, 1)] * N
w0 = np.ones(N) / N
res_mv = minimize(port_vol, w0, method='SLSQP', bounds=bnds, constraints=cons)
mv_ret = res_mv.x @ mean_ret * 12
mv_vol = res_mv.fun * np.sqrt(12)
mv_sharpe = (res_mv.x @ mean_ret - RF_MONTHLY) / res_mv.fun

# Max Sharpe
res_ms = minimize(port_sharpe, w0, method='SLSQP', bounds=bnds, constraints=cons)
ms_ret = res_ms.x @ mean_ret * 12
ms_vol = np.sqrt(res_ms.x @ cov_mat @ res_ms.x) * np.sqrt(12)
ms_sharpe = (res_ms.x @ mean_ret - RF_MONTHLY) / np.sqrt(res_ms.x @ cov_mat @ res_ms.x)

port_rows = [
    {'投资组合': '等权组合', '年化收益率(%)': eq_ret*100, '年化波动率(%)': eq_vol*100, 'Sharpe Ratio': eq_sharpe},
    {'投资组合': '最小波动率', '年化收益率(%)': mv_ret*100, '年化波动率(%)': mv_vol*100, 'Sharpe Ratio': mv_sharpe},
    {'投资组合': '最大Sharpe', '年化收益率(%)': ms_ret*100, '年化波动率(%)': ms_vol*100, 'Sharpe Ratio': ms_sharpe},
]
port_df = pd.DataFrame(port_rows)
print(port_df.to_string(index=False))
port_df.to_csv(f'{OUT}mf_portfolio_optimization.csv', index=False, float_format='%.4f')

# Save optimal weights
w_df = pd.DataFrame({'基金代码': funds, '类别': cats, '最大Sharpe权重': res_ms.x, '最小波动权重': res_mv.x})
w_df = w_df[w_df['最大Sharpe权重'] > 0.001].sort_values('最大Sharpe权重', ascending=False)
print("\n最大Sharpe组合主要持仓:")
print(w_df.head(15).to_string(index=False))

# ============================================================
# 9. STATISTICAL TESTS
# ============================================================
print("\n" + "=" * 70)
print("9. 统计检验")
print("=" * 70)

# Alpha significance
alphas = np.array([capm_df[capm_df['基金代码']==f]['Alpha(年化%)'].values[0]/100/12 for f in funds])
t_alpha = (alphas.mean()) / (alphas.std(ddof=1) / np.sqrt(N))
p_alpha = 2 * (1 - stats.t.cdf(abs(t_alpha), N - 1))
print(f"  全样本 Alpha 均值检验: t={t_alpha:.4f}, p={p_alpha:.4f} {'***' if p_alpha<0.001 else '**' if p_alpha<0.01 else '*' if p_alpha<0.05 else 'n.s.'}")

# ANOVA across categories
groups = [returns[np.array([c == cat for c in cats])].flatten() for cat in ['Large-Cap', 'Small-Cap', 'Emerging Market', 'Developed Market', 'Real Asset', 'Corporate Bond', 'Government Bond']]
f_stat, p_anova = stats.f_oneway(*groups)
print(f"  类别间月收益率 ANOVA: F={f_stat:.4f}, p={p_anova:.4f} {'***' if p_anova<0.001 else '**' if p_anova<0.01 else '*' if p_anova<0.05 else 'n.s.'}")

# Kruskal-Wallis
h_stat, p_kw = stats.kruskal(*groups)
print(f"  类别间月收益率 Kruskal-Wallis: H={h_stat:.4f}, p={p_kw:.4f}")

# Sharpe ratio significance (Jobson-Korkie-Memorandum)
sharpe_rows = []
for i in range(N):
    r = returns[i]
    mu = r.mean()
    sigma = r.std(ddof=1)
    sr = (mu - RF_MONTHLY) / sigma if sigma > 0 else 0
    # Standard error of Sharpe (Lo, 2002)
    se_sr = np.sqrt((1 + 0.5 * sr**2 - sr * np.sqrt(3) * stats.skew(r) + (sr**2/4) * (stats.kurtosis(r) + 2)) / T)
    t_sr = sr / se_sr if se_sr > 0 else 0
    p_sr = 2 * (1 - stats.norm.cdf(abs(t_sr)))
    sig = '***' if p_sr < 0.001 else '**' if p_sr < 0.01 else '*' if p_sr < 0.05 else 'n.s.'
    sharpe_rows.append({
        '基金代码': funds[i], 'Sharpe Ratio': sr,
        't统计量': t_sr, 'p值': p_sr, '显著': sig,
    })

sharpe_sig_df = pd.DataFrame(sharpe_rows)
sharpe_sig_df = sharpe_sig_df.sort_values('Sharpe Ratio', ascending=False)
print("\n  Sharpe Ratio 显著性检验:")
print(sharpe_sig_df.to_string(index=False))
sharpe_sig_df.to_csv(f'{OUT}mf_sharpe_significance.csv', index=False, float_format='%.4f')

# ============================================================
# 10. COMPREHENSIVE RANKING
# ============================================================
print("\n" + "=" * 70)
print("10. 综合排名")
print("=" * 70)

rank_df = perf_df[['基金代码', '类别', '年化收益率(%)', 'Sharpe Ratio', 'Sortino Ratio', 'Jensen Alpha(%)', 'M²(%)', 'Info Ratio']].copy()
for col in ['年化收益率(%)', 'Sharpe Ratio', 'Sortino Ratio', 'Jensen Alpha(%)', 'M²(%)', 'Info Ratio']:
    rank_df[f'{col}_排名'] = rank_df[col].rank(ascending=False).astype(int)
rank_cols = [c for c in rank_df.columns if '排名' in c]
rank_df['综合排名'] = rank_df[rank_cols].mean(axis=1)
rank_df = rank_df.sort_values('综合排名')
print(rank_df[['基金代码', '类别', 'Sharpe Ratio', 'Jensen Alpha(%)', '综合排名']].head(15).to_string(index=False))
rank_df.to_csv(f'{OUT}mf_comprehensive_ranking.csv', index=False, float_format='%.4f')

# ============================================================
# 11. FIGURES
# ============================================================
print("\n" + "=" * 70)
print("11. 生成图表")
print("=" * 70)

CAT_COLORS = {
    'Large-Cap': '#2563EB', 'Small-Cap': '#DC2626',
    'Emerging Market': '#F59E0B', 'Developed Market': '#059669',
    'Real Asset': '#8B5CF6', 'Corporate Bond': '#EC4899',
    'Government Bond': '#6B7280',
}

# --- Fig 1: Risk-Return Scatter ---
fig, ax = plt.subplots(figsize=(12, 8))
for cat, color in CAT_COLORS.items():
    mask = [c == cat for c in cats]
    vols = [risk_df.iloc[i]['年化波动率(%)'] for i in range(N) if mask[i]]
    rets = [desc_df[desc_df['基金代码']==funds[i]]['年化收益率(%)'].values[0] for i in range(N) if mask[i]]
    fnames = [funds[i] for i in range(N) if mask[i]]
    ax.scatter(vols, rets, c=color, s=80, label=cat, alpha=0.8, edgecolors='white', linewidth=0.5)
    for v, r, fn in zip(vols, rets, fnames):
        ax.annotate(fn, (v, r), fontsize=7, alpha=0.7, xytext=(3, 3), textcoords='offset points')
ax.set_xlabel('年化波动率 (%)', fontsize=12)
ax.set_ylabel('年化收益率 (%)', fontsize=12)
ax.set_title('风险-收益散点图 (60个月度数据)', fontsize=14, fontweight='bold')
ax.legend(fontsize=9, loc='best')
ax.axhline(y=RF_ANNUAL*100, color='gray', linestyle='--', alpha=0.5, label='无风险利率')
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(f'{OUT}mf_fig1_risk_return.png', bbox_inches='tight')
plt.close()
print("  Saved: mf_fig1_risk_return.png")

# --- Fig 2: Sharpe Ratio by Category (boxplot) ---
fig, ax = plt.subplots(figsize=(12, 7))
cat_order = ['Large-Cap', 'Small-Cap', 'Emerging Market', 'Developed Market', 'Real Asset', 'Corporate Bond', 'Government Bond']
data_by_cat = [perf_df[perf_df['类别']==c]['Sharpe Ratio'].values for c in cat_order]
bp = ax.boxplot(data_by_cat, labels=[cat_names_cn[c] for c in cat_order], patch_artist=True,
                medianprops=dict(color='black', linewidth=2))
for patch, cat in zip(bp['boxes'], cat_order):
    patch.set_facecolor(CAT_COLORS[cat])
    patch.set_alpha(0.6)
ax.axhline(y=0, color='red', linestyle='--', alpha=0.5)
ax.set_ylabel('Sharpe Ratio', fontsize=12)
ax.set_title('各类别基金 Sharpe Ratio 分布', fontsize=14, fontweight='bold')
ax.grid(True, alpha=0.3, axis='y')
plt.tight_layout()
plt.savefig(f'{OUT}mf_fig2_sharpe_comparison.png', bbox_inches='tight')
plt.close()
print("  Saved: mf_fig2_sharpe_comparison.png")

# --- Fig 3: Cumulative Returns ---
fig, ax = plt.subplots(figsize=(14, 8))
for cat in cat_order:
    mask = [c == cat for c in cats]
    cat_cum = np.exp(np.cumsum(returns[mask].mean(axis=0)))
    ax.plot(dates[1:], cat_cum, color=CAT_COLORS[cat], linewidth=2, label=cat_names_cn[cat])
# Market benchmark
mkt_cum = np.exp(np.cumsum(market_ret))
ax.plot(dates[1:], mkt_cum, color='black', linewidth=2.5, linestyle='--', label='市场基准')
ax.set_xlabel('日期', fontsize=12)
ax.set_ylabel('累计收益 (初始=1)', fontsize=12)
ax.set_title('各类别累计收益对比', fontsize=14, fontweight='bold')
ax.legend(fontsize=9, loc='best')
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(f'{OUT}mf_fig3_cumulative_returns.png', bbox_inches='tight')
plt.close()
print("  Saved: mf_fig3_cumulative_returns.png")

# --- Fig 4: Efficient Frontier ---
fig, ax = plt.subplots(figsize=(12, 8))
# Random portfolios
np.random.seed(42)
n_port = 5000
port_rets, port_vols = [], []
for _ in range(n_port):
    w = np.random.dirichlet(np.ones(N))
    pr = w @ mean_ret * 12
    pv = np.sqrt(w @ cov_mat @ w) * np.sqrt(12)
    port_rets.append(pr)
    port_vols.append(pv)
ax.scatter(port_vols, port_rets, c='lightblue', s=3, alpha=0.3)
# Key portfolios
ax.scatter([eq_vol*100], [eq_ret*100], c='blue', s=150, marker='D', label=f'等权 (SR={eq_sharpe:.3f})', zorder=5)
ax.scatter([mv_vol*100], [mv_ret*100], c='green', s=150, marker='s', label=f'最小波动 (SR={mv_sharpe:.3f})', zorder=5)
ax.scatter([ms_vol*100], [ms_ret*100], c='red', s=150, marker='*', label=f'最大Sharpe (SR={ms_sharpe:.3f})', zorder=5)
# Individual funds
for i in range(N):
    v = risk_df.iloc[i]['年化波动率(%)']
    r = desc_df[desc_df['基金代码']==funds[i]]['年化收益率(%)'].values[0]
    ax.scatter([v], [r], c=CAT_COLORS[cats[i]], s=40, alpha=0.6, edgecolors='white', linewidth=0.3)
ax.set_xlabel('年化波动率 (%)', fontsize=12)
ax.set_ylabel('年化收益率 (%)', fontsize=12)
ax.set_title('有效前沿与投资组合优化', fontsize=14, fontweight='bold')
ax.legend(fontsize=10)
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(f'{OUT}mf_fig4_efficient_frontier.png', bbox_inches='tight')
plt.close()
print("  Saved: mf_fig4_efficient_frontier.png")

# --- Fig 5: Jensen Alpha by Category (boxplot) ---
fig, ax = plt.subplots(figsize=(12, 7))
data_alpha = [capm_df[capm_df['类别']==c]['Alpha(年化%)'].values for c in cat_order]
bp2 = ax.boxplot(data_alpha, labels=[cat_names_cn[c] for c in cat_order], patch_artist=True,
                 medianprops=dict(color='black', linewidth=2))
for patch, cat in zip(bp2['boxes'], cat_order):
    patch.set_facecolor(CAT_COLORS[cat])
    patch.set_alpha(0.6)
ax.axhline(y=0, color='red', linestyle='--', alpha=0.5)
ax.set_ylabel('Jensen Alpha (年化%)', fontsize=12)
ax.set_title('各类别 Jensen Alpha 分布', fontsize=14, fontweight='bold')
ax.grid(True, alpha=0.3, axis='y')
plt.tight_layout()
plt.savefig(f'{OUT}mf_fig5_jensen_alpha_boxplot.png', bbox_inches='tight')
plt.close()
print("  Saved: mf_fig5_jensen_alpha_boxplot.png")

# --- Fig 6: Correlation Heatmap (category level) ---
fig, ax = plt.subplots(figsize=(10, 8))
cat_avg_ret = {}
for cat in cat_order:
    mask = [c == cat for c in cats]
    cat_avg_ret[cat] = returns[mask].mean(axis=0)
cat_corr = pd.DataFrame(cat_avg_ret).corr()
cat_corr.columns = [cat_names_cn[c] for c in cat_order]
cat_corr.index = [cat_names_cn[c] for c in cat_order]
im = ax.imshow(cat_corr.values, cmap='RdYlBu_r', vmin=-1, vmax=1, aspect='auto')
ax.set_xticks(range(len(cat_order)))
ax.set_yticks(range(len(cat_order)))
ax.set_xticklabels(cat_corr.columns, rotation=45, ha='right', fontsize=10)
ax.set_yticklabels(cat_corr.index, fontsize=10)
for i in range(len(cat_order)):
    for j in range(len(cat_order)):
        ax.text(j, i, f'{cat_corr.values[i,j]:.2f}', ha='center', va='center', fontsize=10,
                color='white' if abs(cat_corr.values[i,j]) > 0.6 else 'black')
plt.colorbar(im, ax=ax, shrink=0.8)
ax.set_title('资产类别间收益率相关系数', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(f'{OUT}mf_fig6_correlation_heatmap.png', bbox_inches='tight')
plt.close()
print("  Saved: mf_fig6_correlation_heatmap.png")

# --- Fig 7: Rolling Sharpe Ratio (12-month window) ---
fig, ax = plt.subplots(figsize=(14, 7))
for cat in cat_order:
    mask = [c == cat for c in cats]
    cat_ret = returns[mask].mean(axis=0)
    rolling_sharpe = []
    for t in range(11, T):
        window = cat_ret[t-11:t+1]
        mu_w = window.mean()
        sig_w = window.std(ddof=1)
        rs = (mu_w - RF_MONTHLY) / sig_w if sig_w > 0 else 0
        rolling_sharpe.append(rs)
    ax.plot(dates[12:], rolling_sharpe, color=CAT_COLORS[cat], linewidth=1.8, label=cat_names_cn[cat])
ax.axhline(y=0, color='black', linestyle='--', alpha=0.5)
ax.set_xlabel('日期', fontsize=12)
ax.set_ylabel('12个月滚动 Sharpe Ratio', fontsize=12)
ax.set_title('各类别滚动 Sharpe Ratio (12个月窗口)', fontsize=14, fontweight='bold')
ax.legend(fontsize=9, loc='best')
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(f'{OUT}mf_fig7_rolling_sharpe.png', bbox_inches='tight')
plt.close()
print("  Saved: mf_fig7_rolling_sharpe.png")

# --- Fig 8: Drawdown Analysis ---
fig, ax = plt.subplots(figsize=(14, 7))
for cat in cat_order:
    mask = [c == cat for c in cats]
    cat_ret = returns[mask].mean(axis=0)
    cum = np.exp(np.cumsum(cat_ret))
    peak = np.maximum.accumulate(cum)
    dd = (cum - peak) / peak * 100
    ax.fill_between(dates[1:], dd, 0, color=CAT_COLORS[cat], alpha=0.3, label=cat_names_cn[cat])
    ax.plot(dates[1:], dd, color=CAT_COLORS[cat], linewidth=1)
ax.set_xlabel('日期', fontsize=12)
ax.set_ylabel('回撤 (%)', fontsize=12)
ax.set_title('各类别回撤分析', fontsize=14, fontweight='bold')
ax.legend(fontsize=9, loc='lower left')
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(f'{OUT}mf_fig8_drawdown.png', bbox_inches='tight')
plt.close()
print("  Saved: mf_fig8_drawdown.png")

# ============================================================
# SUMMARY
# ============================================================
print("\n" + "=" * 70)
print("分析完成！输出文件:")
print("=" * 70)
files = [
    'mf_descriptive_stats.csv', 'mf_risk_metrics.csv',
    'mf_risk_adjusted_performance.csv', 'mf_capm_regression.csv',
    'mf_category_analysis.csv', 'mf_correlation_matrix.csv',
    'mf_portfolio_optimization.csv', 'mf_sharpe_significance.csv',
    'mf_comprehensive_ranking.csv',
    'mf_fig1_risk_return.png', 'mf_fig2_sharpe_comparison.png',
    'mf_fig3_cumulative_returns.png', 'mf_fig4_efficient_frontier.png',
    'mf_fig5_jensen_alpha_boxplot.png', 'mf_fig6_correlation_heatmap.png',
    'mf_fig7_rolling_sharpe.png', 'mf_fig8_drawdown.png',
]
for f in files:
    print(f"  {f}")

best_sharpe = perf_df.iloc[0]
worst_sharpe = perf_df.iloc[-1]
best_alpha = capm_df.iloc[0]
sig_pos = capm_df[(capm_df['Alpha(年化%)'] > 0) & (capm_df['Alpha显著'] != 'n.s.')]
sig_neg = capm_df[(capm_df['Alpha(年化%)'] < 0) & (capm_df['Alpha显著'] != 'n.s.')]

print(f"\n核心发现:")
print(f"  最高 Sharpe: {best_sharpe['基金代码']} ({best_sharpe['Sharpe Ratio']:.4f}), {best_sharpe['类别']}")
print(f"  最低 Sharpe: {worst_sharpe['基金代码']} ({worst_sharpe['Sharpe Ratio']:.4f}), {worst_sharpe['类别']}")
print(f"  最高 Jensen Alpha: {best_alpha['基金代码']} ({best_alpha['Alpha(年化%)']:.2f}%), {best_alpha['类别']}")
print(f"  显著正 Alpha 基金: {len(sig_pos)} 只")
print(f"  显著负 Alpha 基金: {len(sig_neg)} 只")
print(f"  最大Sharpe组合: 年化收益={ms_ret*100:.2f}%, 波动率={ms_vol*100:.2f}%, SR={ms_sharpe:.4f}")
