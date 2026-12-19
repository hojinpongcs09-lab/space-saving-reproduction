#!/usr/bin/env python3
"""Nested summaries: average rounds within a seed, then summarize three seeds."""
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev, median
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root = Path(sys.argv[1])
if Path("results").resolve() in root.resolve().parents or root.resolve() == Path("results").resolve():
    raise ValueError("copy the three historical CSVs into outputs/linux-vm first")
identity = ['scenario','alpha','repeat','seed','method','blocks']
timing = ['update_ms','query_ms','runtime_ms']
rounds = []
for n in (1,2,3):
    with (root/f'round_{n}.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    keyed = {tuple(r[k] for k in identity): r for r in rows}
    if len(rows) != 288 or len(keyed) != 288:
        raise ValueError('expected 288 unique configurations per round')
    if any(int(r['query_count'])!=39 or int(r['aligned_query_count'])!=20 for r in rows):
        raise ValueError('wrong query counts')
    expected = {(s,a,r,m,str(b)) for s in ('static','shift','gradual','overlap')
                for a in ('1.00000000','1.50000000','2.00000000') for r in ('0','1','2')
                for m,b in [('Cumulative-SpaceSaving',0),('Periodic-Reset-SpaceSaving',0)] +
                [(m,b) for m in ('Naive-Block-Merge','Bound-Aware-Block-Merge') for b in (2,4,8)]}
    observed = {(r['scenario'],r['alpha'],r['repeat'],r['method'],r['blocks']) for r in rows}
    if observed != expected:
        raise ValueError('incomplete scenario/alpha/seed/method coverage')
    if any(not math.isfinite(float(r[t])) or float(r[t]) < 0 for r in rows for t in timing):
        raise ValueError('invalid timing')
    rounds.append(keyed)
if not all(set(r)==set(rounds[0]) for r in rounds):
    raise ValueError('rounds not paired')
# Every non-timing output must agree for a repeated seed, including accuracy.
for key, row in rounds[0].items():
    for r in rounds[1:]:
        if any(row[k]!=r[key][k] for k in row if k not in timing):
            raise ValueError(f'non-timing results changed: {key}')
groups = defaultdict(list)
seed_rows = []
for key, r in rounds[0].items():
    record = {k:r[k] for k in identity}
    for metric in timing:
        values = [float(x[key][metric]) for x in rounds]
        record[metric+'_mean'] = mean(values)
        record[metric+'_round_sd'] = stdev(values)
        record[metric+'_round_cv_pct'] = 100*stdev(values)/mean(values) if mean(values) else 0
    seed_rows.append(record)
    groups[(r['scenario'],float(r['alpha']),r['method'],int(r['blocks']))].append(record)
summary = []
for (scenario,alpha,method,b), samples in sorted(groups.items()):
    if len(samples)!=3:
        raise ValueError('expected three seeds in each condition')
    row = dict(scenario=scenario,alpha=alpha,method=method,blocks=b,seeds=3,rounds_per_seed=3)
    for metric in timing:
        vals = [r[metric+'_mean'] for r in samples]
        row[metric+'_mean'] = mean(vals)
        row[metric+'_seed_sd'] = stdev(vals)
        row[metric+'_median_round_cv_pct'] = median(r[metric+'_round_cv_pct'] for r in samples)
    summary.append(row)
def write(name, rows):
    with (root/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n'); w.writeheader(); w.writerows(rows)
write('per_seed_timing.csv',seed_rows)
write('timing_summary.csv',summary)
methods=[('Cumulative-SpaceSaving',0),('Periodic-Reset-SpaceSaving',0)]+[(m,b) for m in ('Naive-Block-Merge','Bound-Aware-Block-Merge') for b in (2,4,8)]
labels=['Cumul.','Reset','Naive\nB=2','Naive\nB=4','Naive\nB=8','Bound\nB=2','Bound\nB=4','Bound\nB=8']
for metric in timing:
    fig, axes=plt.subplots(2,2,figsize=(13,9))
    for ax,scenario in zip(axes.flat,('static','shift','gradual','overlap')):
        subset={(r['method'],r['blocks']):r for r in summary if r['scenario']==scenario and r['alpha']==1.0}
        y=[subset[k][metric+'_mean'] for k in methods]
        errors=[subset[k][metric+'_seed_sd'] for k in methods]
        ax.bar(range(8),y,yerr=errors,capsize=3,color=['#64748b','#f59e0b']+['#10b981']*3+['#3b82f6']*3)
        ax.set_xticks(range(8),labels,fontsize=8)
        ax.set_ylabel('Total per run (ms)'); ax.set_title(scenario)
        ax.set_ylim(bottom=0); ax.grid(axis='y',alpha=.2); ax.set_axisbelow(True)
    fig.suptitle(f'Linux ARM64 VM | alpha=1 | {metric}\nMean +/- sample SD across 3 seed means; each seed averaged over 3 rounds',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.93)); fig.savefig(root/f'{metric}_alpha1.png',dpi=150); plt.close(fig)
lines=['# Linux 虛擬機效能重跑結果','',
       '三輪各 288 筆，共 864 筆。每個情境／alpha／方法先對同種子三輪取平均，再對三個種子算平均與樣本標準差。誤差棒不是九個獨立樣本，也不是信賴區間。',
       '', '三輪所有非時間欄位完全一致。暖機與獨立驗證結果不納入平均。', '',
       '## Shift、alpha=1 的量測', '',
       '| 方法 | B | 更新 ms（平均 ± 種子 SD） | 查詢 ms（平均 ± 種子 SD） | 查詢重跑 CV 中位數 % |',
       '|---|---:|---:|---:|---:|']
for r in summary:
    if r['scenario']=='shift' and r['alpha']==1:
        lines.append(f'| {r["method"]} | {r["blocks"]} | {r["update_ms_mean"]:.4f} ± {r["update_ms_seed_sd"]:.4f} | {r["query_ms_mean"]:.4f} ± {r["query_ms_seed_sd"]:.4f} | {r["query_ms_median_round_cv_pct"]:.2f} |')
for metric in timing:
    lines += ['',f'![{metric}](./{metric}_alpha1.png)']
cv=[float(r['query_ms_round_cv_pct']) for r in seed_rows]
lines += ['',f'所有條件的同種子查詢重跑 CV：中位數 {median(cv):.2f}%，最大 {max(cv):.2f}%。較大的 CV 應回查 per_seed_timing.csv，不能從均值直接推論顯著性。', '',
          '完整三種 alpha、四種情境數值見 [timing_summary.csv](timing_summary.csv)，同種子抖動見 [per_seed_timing.csv](per_seed_timing.csv)。', '',
          '量測限制：Mac 上的 Colima ARM64 Linux VM；非實體 Linux 主機。固定 vCPU affinity 不代表固定實體核心／頻率。原程式逐更新計時、固定方法順序、共享 Naive／Bound 更新路徑，仍有計時成本與快取影響。時間為完整 run 的總和，未包含資料生成與精確基準，不代表端到端吞吐。', '',
          '本次只重跑 M=1600 的 Windowed／Periodic 比較；未重跑 Figure 6 或六種預算 sweep。主機其他負載無法完全隔離，不宣稱裸機效能、普遍最快或顯著優勢。']
(root/'RESULTS_ZH.md').write_text('\n'.join(lines)+'\n')
(root/'raw_checksums.json').write_text(json.dumps({f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(root.glob('round_*.csv'))},indent=2)+'\n')
print('PASS: 864 rows, paired non-timing equality; nested summaries and error-bar charts generated')
