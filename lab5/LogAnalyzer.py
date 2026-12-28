# -*- coding: utf-8 -*-
"""
实验五：基于 Spark 的网站日志分析与页面推荐系统
输入：HDFS 上的网站访问日志 access.log（Apache combined 格式 + uid=）
输出：result/ 目录下的 JSON 结果文件 + 终端摘要
"""
import sys
import os
import re
import json
import math
from datetime import datetime

from pyspark import SparkConf, SparkContext

LOG_PATH = sys.argv[1] if len(sys.argv) > 1 else 'hdfs://localhost:9000/lab5/access.log'
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else 'result'

LINE_RE = re.compile(
    r'^(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) (\S+) [^"]*" (\d{3}) (\d+) "([^"]*)" "([^"]*)" uid=(\S+)\s*$')

HOT_THRESHOLD = None


def classify_browser(ua):
    if 'Edg/' in ua:
        return 'Edge'
    if 'OPR/' in ua:
        return 'Opera'
    if 'Firefox/' in ua:
        return 'Firefox'
    if 'Chrome/' in ua:
        return 'Chrome'
    if 'Safari/' in ua:
        return 'Safari'
    if 'MSIE' in ua or 'Trident' in ua:
        return 'IE'
    return 'Other'


def classify_os(ua):
    if 'Android' in ua:
        return 'Android'
    if 'iPhone' in ua or 'iPad' in ua:
        return 'iOS'
    if 'Windows' in ua:
        return 'Windows'
    if 'Mac OS X' in ua or 'Macintosh' in ua:
        return 'macOS'
    if 'Linux' in ua:
        return 'Linux'
    return 'Other'


def product_category(url):
    if not url.startswith('/product/'):
        return None
    try:
        num = int(url.rsplit('/', 1)[-1])
    except ValueError:
        return '其他'
    if 1001 <= num <= 1010:
        return '手机数码'
    if 1011 <= num <= 1020:
        return '电脑办公'
    if 1021 <= num <= 1030:
        return '家用电器'
    if 1031 <= num <= 1040:
        return '服饰鞋包'
    if 1041 <= num <= 1050:
        return '食品生鲜'
    return '其他'


def parse_line(line):
    m = LINE_RE.match(line)
    if not m:
        return None
    ip, ts, method, url, status, size, ref, ua, uid = m.groups()
    try:
        t = datetime.strptime(ts, '%d/%b/%Y:%H:%M:%S %z').timestamp()
    except Exception:
        return None
    day = ts[:11]          # 15/Dec/2026
    hour = int(ts[12:14])  # 00-23
    return (ip, url, int(status), int(size), ua, uid, hour, day, t)


def enrich(r):
    ip, url, status, size, ua, uid, hour, day, t = r
    return (ip, url, status, size, classify_browser(ua), classify_os(ua), uid, hour, day, t)


def build_model(seq_rdd, tmax, window, half_life, alpha, topk_sim=60):
    """由训练序列构建 Item-CF 相似度模型。
    window=None 表示全体共现（基线）；integer 表示按访问顺序的滑动窗口共现。
    half_life=None 表示不进行时间衰减；否则衰减权重 = 0.5 ** (age_days / half_life)。
    """
    def user_item_w(x):
        _, seq = x
        d = {}
        for t, it in seq:
            w = 1.0 if half_life is None else 0.5 ** ((tmax - t) / 86400.0 / half_life)
            if w > d.get(it, 0.0):
                d[it] = w
        return list(d.items())

    iw = seq_rdd.flatMap(user_item_w).reduceByKey(lambda a, b: a + b).collectAsMap()
    b_iw = sc.broadcast(iw)

    def pair_emit(x):
        _, seq = x
        ded = []
        for t, it in seq:
            if not ded or ded[-1][1] != it:
                ded.append((t, it))
        w = {}
        for t, it in ded:
            ww = 1.0 if half_life is None else 0.5 ** ((tmax - t) / 86400.0 / half_life)
            if ww > w.get(it, 0.0):
                w[it] = ww
        n = len(ded)
        out = []
        for a in range(n):
            end = n if window is None else min(n, a + 1 + window)
            for b in range(a + 1, end):
                i, j = ded[a][1], ded[b][1]
                if i == j:
                    continue
                v = w[i] * w[j]
                out.append(((i, j), v))
                out.append(((j, i), v))
        return out

    cooc = seq_rdd.flatMap(pair_emit).reduceByKey(lambda a, b: a + b).cache()
    n_pairs = cooc.count()

    def to_sim(kv):
        (i, j), c = kv
        w = b_iw.value
        s = c / math.sqrt(w[i] * w[j])
        if alpha:
            s = s / (w[j] ** alpha)
        return (i, (j, s))

    sim = (cooc.map(to_sim)
               .groupByKey()
               .map(lambda kv: (kv[0], sorted(kv[1], key=lambda x: -x[1])[:topk_sim]))
               .collectAsMap())
    return iw, sc.broadcast(sim), {'items': len(iw), 'directed_pairs': n_pairs}


def recommend_and_eval(eval_rdd, tmax, iw, b_sim, hist_hl, beta, topk=5):
    """对每个评测用户生成 Top-K 推荐并计算 HitRate@K 与 MRR@K。"""
    def one(x):
        uid, hist, test = x
        w = {}
        for t, it in hist:
            ww = 1.0 if hist_hl is None else 0.5 ** ((tmax - t) / 86400.0 / hist_hl)
            if ww > w.get(it, 0.0):
                w[it] = ww
        score = {}
        smap = b_sim.value
        for i, wi in w.items():
            for j, s in smap.get(i, []):
                if j in w:
                    continue
                score[j] = score.get(j, 0.0) + wi * s
        if beta:
            for j in score:
                score[j] = score[j] / (iw[j] ** beta)
        ranked = sorted(score.items(), key=lambda kv: -kv[1])[:topk]
        hit, rr = 0, 0.0
        for idx, (j, _) in enumerate(ranked):
            if j in test:
                hit = 1
                rr = 1.0 / (idx + 1)
                break
        recent = [it for _, it in hist][-5:][::-1]
        return (uid, recent, [j for j, _ in ranked], [round(s, 5) for _, s in ranked], hit, rr)

    res = eval_rdd.map(one).collect()
    n = len(res)
    hr = sum(r[4] for r in res) / n
    mrr = sum(r[5] for r in res) / n
    return res, hr, mrr


def split_user(x):
    uid, evs = x
    seq = sorted(evs, key=lambda z: z[0])
    n = len(seq)
    k = int(n * 0.8)
    train = seq[:k]
    seen = set(it for _, it in train)
    test = set(it for _, it in seq[k:] if it not in seen)
    return (uid, train, test)


if __name__ == '__main__':
    t0 = datetime.now()
    conf = SparkConf().setAppName('WebLogAnalysisSystem')
    conf.set('spark.ui.showConsoleProgress', 'false')
    sc = SparkContext(conf=conf)
    sc.setLogLevel('WARN')
    print('=' * 64)
    print(' 网站日志分析系统 WebLog Insight  (Spark %s)' % sc.version)
    print(' 输入: %s' % LOG_PATH)
    print('=' * 64)

    raw = sc.textFile(LOG_PATH)
    total_lines = raw.count()
    records = raw.map(parse_line).filter(lambda r: r is not None).map(enrich).cache()
    valid = records.count()

    # ---------------- 一、流量概览 ----------------
    total_bytes = records.map(lambda r: r[3]).sum()
    uv = records.map(lambda r: r[0]).distinct().count()
    err_cnt = records.filter(lambda r: r[2] >= 400).count()
    kpi = {
        'pv': valid,
        'uv': uv,
        'total_bytes': total_bytes,
        'total_mb': round(total_bytes / 1048576.0, 2),
        'avg_kb': round(total_bytes / valid / 1024.0, 2),
        'error_count': err_cnt,
        'error_rate': round(err_cnt * 100.0 / valid, 2),
    }

    # ---------------- 二、时间分布 ----------------
    hourly_map = records.map(lambda r: (r[7], 1)).reduceByKey(lambda a, b: a + b).collectAsMap()
    hourly = [int(hourly_map.get(h, 0)) for h in range(24)]
    peak_hour = max(range(24), key=lambda h: hourly[h])
    kpi['peak_hour'] = peak_hour
    kpi['peak_pv'] = hourly[peak_hour]

    def day_key(d):
        return datetime.strptime(d, '%d/%b/%Y')

    daily_raw = (records.map(lambda r: (r[8], (1, r[3])))
                        .reduceByKey(lambda a, b: (a[0] + b[0], a[1] + b[1]))
                        .collect())
    daily_raw.sort(key=lambda kv: day_key(kv[0]))
    daily = [{'date': d[3:6] + '-' + d[0:2], 'pv': v[0], 'mb': round(v[1] / 1048576.0, 2)}
             for d, v in daily_raw]

    # ---------------- 三、用户与终端 ----------------
    browser = sorted(records.map(lambda r: r[4]).countByValue().items(), key=lambda kv: -kv[1])
    os_dist = sorted(records.map(lambda r: r[5]).countByValue().items(), key=lambda kv: -kv[1])
    status_dist = sorted(records.map(lambda r: r[2]).countByValue().items())

    top_ip = (records.map(lambda r: (r[0], (1, r[3])))
                     .reduceByKey(lambda a, b: (a[0] + b[0], a[1] + b[1]))
                     .collect())
    top_ip.sort(key=lambda kv: (-kv[1][0], kv[0]))
    top_ip = [{'ip': ip, 'pv': v[0], 'mb': round(v[1] / 1048576.0, 2)} for ip, v in top_ip[:10]]

    top_url = sorted(records.map(lambda r: (r[1], 1)).reduceByKey(lambda a, b: a + b).collect(),
                     key=lambda kv: (-kv[1], kv[0]))[:10]
    top_url = [{'url': u, 'pv': c} for u, c in top_url]

    cat_cnt = records.map(lambda r: product_category(r[1])).filter(lambda c: c is not None).countByValue()
    category = [{'name': k, 'value': v} for k, v in sorted(cat_cnt.items(), key=lambda kv: -kv[1])]

    # ---------------- 四、页面推荐 (Item-CF) ----------------
    prod = records.filter(lambda r: r[1].startswith('/product/')).map(lambda r: (r[6], (r[9], r[1])))
    tmax = records.map(lambda r: r[9]).max()
    splits = prod.groupByKey().map(split_user).cache()
    train_rdd = splits.map(lambda x: (x[0], x[1])).cache()
    eval_rdd = splits.filter(lambda x: len(set(it for _, it in x[1])) >= 2 and len(x[2]) > 0).cache()
    eval_users = eval_rdd.count()

    # 基线：所有共现等权 + 全历史等权，无热门惩罚
    iw_base, sim_base, mstat_base = build_model(train_rdd, tmax, None, None, 0.0)
    _, hr_base, mrr_base = recommend_and_eval(eval_rdd, tmax, iw_base, sim_base, None, 0.0)

    # 优化：滑窗共现 + 双重时间衰减 + 热门度惩罚
    WINDOW = 3
    PAIR_HL = 2.0
    HIST_HL = 1.0
    BETA = 0.2
    iw_opt, sim_opt, mstat_opt = build_model(train_rdd, tmax, WINDOW, PAIR_HL, 0.0)
    opt_res, hr_opt, mrr_opt = recommend_and_eval(eval_rdd, tmax, iw_opt, sim_opt, HIST_HL, BETA)

    opt_res.sort(key=lambda r: r[0])
    hits = [r for r in opt_res if r[4] == 1]
    samples = []
    for r in hits[:6]:
        samples.append({
            'uid': r[0], 'recent': r[1], 'recs': r[2], 'scores': r[3],
            'hit': bool(r[4]), 'rank': (1.0 / r[5]) if r[5] else 0,
        })

    # ---------------- 五、写出结果 ----------------
    os.makedirs(OUT_DIR, exist_ok=True)

    def dump(name, obj):
        with open(os.path.join(OUT_DIR, name), 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)

    dump('summary.json', {
        'meta': {'log_path': LOG_PATH, 'total_lines': total_lines, 'valid_lines': valid,
                 'invalid_lines': total_lines - valid, 'spark_version': sc.version,
                 'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')},
        'kpi': kpi,
        'hourly': hourly,
        'daily': daily,
        'browser': [{'name': k, 'value': v} for k, v in browser],
        'os': [{'name': k, 'value': v} for k, v in os_dist],
        'status': [{'code': str(k), 'count': v} for k, v in status_dist],
        'top_ip': top_ip,
        'top_url': top_url,
        'category': category,
    })
    dump('recommend.json', {
        'eval_users': eval_users,
        'params': {'window': WINDOW, 'pair_half_life': PAIR_HL, 'hist_half_life': HIST_HL,
                   'beta': BETA, 'topk': 5, 'split': 'each user 80% train / 20% test (time order)'},
        'baseline': {'hr5': round(hr_base, 4), 'mrr5': round(mrr_base, 4), **mstat_base},
        'optimized': {'hr5': round(hr_opt, 4), 'mrr5': round(mrr_opt, 4), **mstat_opt},
        'gain': {'hr5_pp': round((hr_opt - hr_base) * 100, 2),
                 'mrr5': round(mrr_opt - mrr_base, 4),
                 'hr5_rel': round((hr_opt - hr_base) * 100.0 / hr_base, 1),
                 'mrr5_rel': round((mrr_opt - mrr_base) * 100.0 / mrr_base, 1)},
        'samples': samples,
    })

    # ---------------- 六、终端摘要 ----------------
    print('-' * 64)
    print('[1] 数据清洗      : 总行数 %d, 有效 %d, 无效 %d' % (total_lines, valid, total_lines - valid))
    print('[2] 流量概览      : PV=%d  UV=%d  总流量=%.2f MB  平均页面=%.2f KB' % (
        kpi['pv'], kpi['uv'], kpi['total_mb'], kpi['avg_kb']))
    print('                    错误请求=%d  错误率=%.2f%%' % (err_cnt, kpi['error_rate']))
    print('[3] 访问高峰时段  : %02d:00-%02d:00  峰值PV=%d' % (peak_hour, peak_hour + 1, hourly[peak_hour]))
    print('    24小时分布    : ' + ' '.join(str(x) for x in hourly))
    print('    每日访问量    : ' + ', '.join('%s=%d' % (d['date'], d['pv']) for d in daily))
    print('[4] 浏览器分布    : ' + ', '.join('%s=%d' % (k, v) for k, v in browser))
    print('[5] 操作系统分布  : ' + ', '.join('%s=%d' % (k, v) for k, v in os_dist))
    print('[6] 状态码分布    : ' + ', '.join('%s=%d' % (k, v) for k, v in status_dist))
    print('[7] 访问量 Top5 页面: ' + ', '.join('%s=%d' % (x['url'], x['pv']) for x in top_url[:5]))
    print('    访问量 Top5 IP  : ' + ', '.join('%s=%d' % (x['ip'], x['pv']) for x in top_ip[:5]))
    print('-' * 64)
    print('[8] 页面推荐 (Item-CF, Top-5)   评测用户数 = %d' % eval_users)
    print('    基线版  (全体共现 + 等权历史)        HitRate@5 = %.4f  MRR@5 = %.4f' % (hr_base, mrr_base))
    print('    优化版  (滑窗共现 + 时间衰减 + 热门惩罚) HitRate@5 = %.4f  MRR@5 = %.4f' % (hr_opt, mrr_opt))
    print('    提升    : HitRate@5 +%.2fpp (相对 +%.1f%%), MRR@5 +%.4f (相对 +%.1f%%)' % (
        (hr_opt - hr_base) * 100, (hr_opt - hr_base) * 100.0 / hr_base,
        mrr_opt - mrr_base, (mrr_opt - mrr_base) * 100.0 / mrr_base))
    print('    参数    : 序列窗口=%d, 共现半衰期=%.1f天, 历史半衰期=%.1f天, 热门惩罚beta=%.1f' % (
        WINDOW, PAIR_HL, HIST_HL, BETA))
    if samples:
        s0 = samples[0]
        print('    示例用户 %s: 最近访问 %s' % (s0['uid'], ', '.join(s0['recent'][:3])))
        print('              推荐 Top-5: %s' % ', '.join(s0['recs']))
    print('-' * 64)
    print('结果文件: %s/summary.json, %s/recommend.json' % (OUT_DIR, OUT_DIR))
    print('耗时: %.1f 秒' % (datetime.now() - t0).total_seconds())
    print('ANALYZE_DONE')
    sc.stop()