# -*- coding: utf-8 -*-
"""读取 result/*.json，生成 WebLog Insight 可视化仪表盘（3 个页面）。"""
import os
import json
import shutil

BASE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(BASE, 'result')
OUT = os.path.join(BASE, 'dashboard')

with open(os.path.join(RES, 'summary.json'), encoding='utf-8') as f:
    summary = json.load(f)
with open(os.path.join(RES, 'recommend.json'), encoding='utf-8') as f:
    rec = json.load(f)

os.makedirs(OUT, exist_ok=True)
src_js = os.path.join(BASE, 'echarts.min.js')
if os.path.exists(src_js):
    shutil.copyfile(src_js, os.path.join(OUT, 'echarts.min.js'))

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Noto Sans CJK SC","WenQuanYi Micro Hei","Microsoft YaHei",sans-serif;background:#f2f5fc;color:#1b2559;overflow-x:hidden}
.topbar{height:58px;background:linear-gradient(90deg,#0e1c47,#1b3a8a 55%,#2a5fd0);color:#fff;display:flex;align-items:center;padding:0 22px;gap:12px}
.brand{font-size:19px;font-weight:800;letter-spacing:.4px}
.sub{font-size:12px;opacity:.78;margin-left:2px}
.nav{margin-left:auto;display:flex;gap:8px}
.nav a{color:#dbe4ff;text-decoration:none;font-size:13.5px;padding:7px 16px;border-radius:18px}
.nav a.active{background:#fff;color:#1b3a8f;font-weight:700}
.wrap{padding:13px 18px 12px}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}
.kpi{background:#fff;border-radius:12px;padding:10px 16px;box-shadow:0 2px 10px rgba(27,37,89,.08);border-left:4px solid #3b6cff;height:78px}
.kpi .label{font-size:12px;color:#7683a6}
.kpi .val{font-size:25px;font-weight:800;margin-top:1px;color:#12245e;line-height:1.25}
.kpi .val small{font-size:12px;font-weight:600;color:#7683a6;margin-left:3px}
.kpi .foot{font-size:11px;color:#8c97b5;margin-top:1px}
.card{background:#fff;border-radius:12px;box-shadow:0 2px 10px rgba(27,37,89,.08);padding:10px 14px 8px}
.card h3{font-size:14px;font-weight:700;color:#1b2559;margin:0 0 2px 2px;padding-left:8px;border-left:4px solid #3b6cff;line-height:1.25}
.chart{width:100%}
.grid2{display:grid;grid-template-columns:1.55fr 1fr;gap:12px;margin-top:12px}
.grid2b{display:grid;grid-template-columns:1.5fr 1fr;gap:12px;margin-top:12px}
.grid2c{display:grid;grid-template-columns:1fr 1.32fr;gap:12px;margin-top:12px}
.tbl{width:100%;border-collapse:collapse;font-size:11.5px;margin-top:6px}
.tbl th{background:#f2f5fd;color:#3b4a75;font-weight:700;padding:8px 8px;text-align:left;border-bottom:1px solid #dfe6f7}
.tbl td{padding:9px 8px;border-bottom:1px solid #eef2fb;color:#26335c;white-space:nowrap}
.tbl td.mono{font-family:"DejaVu Sans Mono",monospace;font-size:11px}
.badge{display:inline-block;padding:1px 8px;border-radius:9px;font-size:10.5px;font-weight:700}
.badge.hit{background:#e3f8f1;color:#0d8a68}
.badge.miss{background:#fdeceb;color:#c0392b}
.optbar{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:12px}
.optcard{background:#fff;border-radius:12px;box-shadow:0 2px 10px rgba(27,37,89,.08);padding:10px 16px;border-top:3px solid #22c3aa}
.optcard b{font-size:13px;color:#12245e}
.optcard span{display:block;font-size:11.5px;color:#6b789b;margin-top:3px;line-height:1.5}
"""


def page(title, active, body_html, data_js):
    nav = [('overview.html', '流量总览'), ('audience.html', '用户与页面'), ('recommend.html', '智能推荐')]
    links = ''.join(
        '<a class="%s" href="%s">%s</a>' % ('active' if f == active else '', f, t) for f, t in nav)
    return """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>%s</title>
<style>%s</style><script src="echarts.min.js"></script></head><body>
<div class="topbar"><div class="brand">WebLog Insight</div><div class="sub">网站日志分析与页面推荐系统</div>
<div class="nav">%s</div></div>
%s
<script>
const DATA = %s;
const FONT = 'Noto Sans CJK SC, WenQuanYi Micro Hei, Microsoft YaHei, sans-serif';
const PALETTE = ['#3b6cff','#22c3aa','#ffb648','#f26b7a','#8b6cf6','#38bdf8','#a3e635','#fb7185','#f97316','#14b8a6'];
function init(id, opt){ var el = document.getElementById(id); if(!el) return; opt.textStyle = opt.textStyle || {fontFamily:FONT}; echarts.init(el).setOption(opt); }
%s
</script></body></html>""" % (title, CSS, links, body_html, data_js, '</script><script>'.join([]))


def kpi(label, val, unit, foot, color='#3b6cff'):
    u = '<small>%s</small>' % unit if unit else ''
    return ('<div class="kpi" style="border-left-color:%s"><div class="label">%s</div>'
            '<div class="val">%s%s</div><div class="foot">%s</div></div>') % (color, label, val, u, foot)


summary_js = json.dumps(summary, ensure_ascii=False)
rec_js = json.dumps(rec, ensure_ascii=False)

# ======================= 1. overview =======================
k = summary['kpi']
kpis = ''.join([
    kpi('总访问量 PV', '{:,}'.format(k['pv']), '次', '日志行数 %s，无效 %s' % (
        '{:,}'.format(summary['meta']['total_lines']), summary['meta']['invalid_lines'])),
    kpi('独立访客 IP (UV)', '{:,}'.format(k['uv']), '个', '按访问 IP 去重统计', '#22c3aa'),
    kpi('总流量', '%.1f' % k['total_mb'], 'MB', '响应字节数累计', '#8b6cf6'),
    kpi('平均页面大小', '%.1f' % k['avg_kb'], 'KB', '总流量 / 总访问量', '#ffb648'),
    kpi('错误请求率', '%.2f' % k['error_rate'], '%', '4xx/5xx 共 %d 次' % k['error_count'], '#f26b7a'),
])

overview_body = """
<div class="wrap">
 <div class="kpis">%s</div>
 <div class="grid2">
  <div class="card"><h3>24 小时访问量分布（PV）</h3><div id="c_hour" class="chart" style="height:258px"></div></div>
  <div class="card"><h3>HTTP 状态码分布</h3><div id="c_status" class="chart" style="height:258px"></div></div>
 </div>
 <div class="grid2b">
  <div class="card"><h3>每日访问量与流量趋势</h3><div id="c_daily" class="chart" style="height:205px"></div></div>
  <div class="card"><h3>商品分类访问占比</h3><div id="c_cat" class="chart" style="height:205px"></div></div>
 </div>
</div>
""" % kpis

overview_js = r"""
(function(){
 const hours = Array.from({length:24}, (_,i)=> i + '时');
 const avg = DATA.hourly.reduce((a,b)=>a+b,0)/24;
 init('c_hour', {
  tooltip:{trigger:'axis'},
  grid:{left:44,right:18,top:40,bottom:26},
  xAxis:{type:'category',data:hours,axisTick:{show:false},axisLine:{lineStyle:{color:'#c9d3ee'}},axisLabel:{interval:1,color:'#7a86a8',fontSize:10.5}},
  yAxis:{type:'value',splitLine:{lineStyle:{color:'#eef2fb'}},axisLabel:{color:'#7a86a8',fontSize:10.5}},
  series:[{type:'line',data:DATA.hourly,smooth:true,symbol:'circle',symbolSize:5,
   lineStyle:{width:3,color:'#3b6cff'},itemStyle:{color:'#3b6cff'},
   areaStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'rgba(59,108,255,.34)'},{offset:1,color:'rgba(59,108,255,.02)'}])},
   markPoint:{symbol:'pin',symbolSize:44,data:[{type:'max',name:'峰值'}],itemStyle:{color:'#ff8a3d'},label:{fontSize:10,color:'#fff',fontWeight:700}},
   markLine:{silent:true,symbol:'none',lineStyle:{type:'dashed',color:'#9aa8cb'},label:{formatter:'日均 '+Math.round(avg),fontSize:10.5,color:'#6b789b',position:'insideStartTop'},data:[{yAxis:avg}]}
  }]
 });
 const stColor = {'200':'#22c3aa','301':'#38bdf8','304':'#5b8ff9','403':'#ffb648','404':'#f97316','500':'#f26b7a'};
 const st = DATA.status.map(x=>({name:x.code, value:x.count, itemStyle:{color: stColor[x.code] || '#9aa8cb'}}));
 init('c_status', {
  tooltip:{trigger:'item',formatter:'{b}: {c} ({d}%)'},
  legend:{orient:'vertical',right:10,top:'middle',itemWidth:10,itemHeight:10,itemGap:10,
   formatter:function(name){ var it=DATA.status.find(x=>x.code===name); return name+'  '+it.count+'  ('+(it.count*100/DATA.kpi.pv).toFixed(1)+'%)'; },
   textStyle:{fontSize:11.5,color:'#4a5680'}},
  series:[{type:'pie',radius:['50%','74%'],center:['31%','52%'],itemStyle:{borderColor:'#fff',borderWidth:2,borderRadius:4},
   label:{show:false},labelLine:{show:false},
   data:st}]
 });
 init('c_daily', {
  tooltip:{trigger:'axis'},
  legend:{top:0,right:8,itemWidth:12,itemHeight:8,textStyle:{fontSize:11,color:'#4a5680'}},
  grid:{left:48,right:48,top:32,bottom:24},
  xAxis:{type:'category',data:DATA.daily.map(d=>d.date),axisTick:{show:false},axisLine:{lineStyle:{color:'#c9d3ee'}},axisLabel:{color:'#7a86a8',fontSize:11}},
  yAxis:[{type:'value',name:'PV',nameTextStyle:{color:'#7a86a8',fontSize:10},splitLine:{lineStyle:{color:'#eef2fb'}},axisLabel:{color:'#7a86a8',fontSize:10}},
         {type:'value',name:'MB',nameTextStyle:{color:'#7a86a8',fontSize:10},splitLine:{show:false},axisLabel:{color:'#7a86a8',fontSize:10}}],
  series:[
   {name:'访问量 PV',type:'bar',barWidth:24,data:DATA.daily.map(d=>d.pv),
    itemStyle:{borderRadius:[6,6,0,0],color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'#5b8ff9'},{offset:1,color:'#a9c8ff'}])},
    label:{show:false}},
   {name:'流量 MB',type:'line',yAxisIndex:1,smooth:true,data:DATA.daily.map(d=>d.mb),
    lineStyle:{width:3,color:'#ff8a3d'},itemStyle:{color:'#ff8a3d'},symbolSize:6}
  ]
 });
 init('c_cat', {
  tooltip:{trigger:'item',formatter:'{b}: {c} ({d}%)'},
  legend:{orient:'vertical',right:8,top:'middle',itemWidth:10,itemHeight:10,itemGap:9,
   formatter:function(name){ var tot=DATA.category.reduce((a,b)=>a+b.value,0); var it=DATA.category.find(x=>x.name===name); return name+'  '+(it.value*100/tot).toFixed(1)+'%'; },
   textStyle:{fontSize:11.5,color:'#4a5680'}},
  color:PALETTE,
  series:[{type:'pie',radius:['48%','72%'],center:['30%','52%'],itemStyle:{borderColor:'#fff',borderWidth:2,borderRadius:4},
   label:{show:false},labelLine:{show:false},
   data:DATA.category}]
 });
})();
"""

overview = page('WebLog Insight · 流量总览', 'overview.html', overview_body, summary_js)
overview = overview.replace('</body>', '<script>' + overview_js + '</script></body>')

# ======================= 2. audience =======================
audience_body = """
<div class="wrap">
 <div class="grid2" style="margin-top:0;grid-template-columns:1fr 1fr">
  <div class="card"><h3>浏览器分布（按 User-Agent 解析）</h3><div id="c_browser" class="chart" style="height:250px"></div></div>
  <div class="card"><h3>操作系统分布（按 User-Agent 解析）</h3><div id="c_os" class="chart" style="height:250px"></div></div>
 </div>
 <div class="grid2b" style="grid-template-columns:1.15fr 1fr">
  <div class="card"><h3>访问量 Top 10 页面</h3><div id="c_url" class="chart" style="height:318px"></div></div>
  <div class="card"><h3>访问量 Top 10 客户端 IP</h3><div id="c_ip" class="chart" style="height:318px"></div></div>
 </div>
</div>
"""

audience_js = r"""
(function(){
 init('c_browser', {
  tooltip:{trigger:'item',formatter:'{b}: {c} ({d}%)'},
  legend:{orient:'vertical',right:18,top:'middle',itemWidth:10,itemHeight:10,itemGap:9,textStyle:{fontSize:12,color:'#4a5680'}},
  color:PALETTE,
  series:[{type:'pie',radius:['50%','74%'],center:['31%','52%'],itemStyle:{borderColor:'#fff',borderWidth:2,borderRadius:4},
   label:{formatter:'{b}\n{d}%',fontSize:11,color:'#4a5680',lineHeight:14},labelLine:{length:8,length2:6},
   data:DATA.browser}]
 });
 init('c_os', {
  tooltip:{trigger:'item',formatter:'{b}: {c} ({d}%)'},
  legend:{orient:'vertical',right:18,top:'middle',itemWidth:10,itemHeight:10,itemGap:9,textStyle:{fontSize:12,color:'#4a5680'}},
  color:['#3b6cff','#22c3aa','#ffb648','#f26b7a','#8b6cf6','#38bdf8'],
  series:[{type:'pie',radius:['50%','74%'],center:['31%','52%'],itemStyle:{borderColor:'#fff',borderWidth:2,borderRadius:4},
   label:{formatter:'{b}\n{d}%',fontSize:11,color:'#4a5680',lineHeight:14},labelLine:{length:8,length2:6},
   data:DATA.os}]
 });
 const u = DATA.top_url;
 init('c_url', {
  tooltip:{trigger:'axis',axisPointer:{type:'shadow'}},
  grid:{left:148,right:64,top:8,bottom:18},
  xAxis:{type:'value',splitLine:{lineStyle:{color:'#eef2fb'}},axisLabel:{color:'#7a86a8',fontSize:10}},
  yAxis:{type:'category',inverse:true,data:u.map(x=>x.url),axisTick:{show:false},axisLine:{show:false},axisLabel:{color:'#2c3a66',fontSize:11.5}},
  series:[{type:'bar',barWidth:14,data:u.map(x=>x.pv),
   itemStyle:{borderRadius:[0,7,7,0],color:new echarts.graphic.LinearGradient(1,0,0,0,[{offset:0,color:'#3b6cff'},{offset:1,color:'#8bb5ff'}])},
   label:{show:true,position:'right',fontSize:11,color:'#4a5680'}}]
 });
 const ip = DATA.top_ip;
 init('c_ip', {
  tooltip:{trigger:'axis',axisPointer:{type:'shadow'}},
  grid:{left:118,right:56,top:8,bottom:18},
  xAxis:{type:'value',splitLine:{lineStyle:{color:'#eef2fb'}},axisLabel:{color:'#7a86a8',fontSize:10}},
  yAxis:{type:'category',inverse:true,data:ip.map(x=>x.ip),axisTick:{show:false},axisLine:{show:false},axisLabel:{color:'#2c3a66',fontSize:11.5}},
  series:[{type:'bar',barWidth:14,data:ip.map(x=>x.pv),
   itemStyle:{borderRadius:[0,7,7,0],color:new echarts.graphic.LinearGradient(1,0,0,0,[{offset:0,color:'#22c3aa'},{offset:1,color:'#7ee6cd'}])},
   label:{show:true,position:'right',fontSize:11,color:'#4a5680'}}]
 });
})();
"""

audience = page('WebLog Insight · 用户与页面', 'audience.html', audience_body, summary_js)
audience = audience.replace('</body>', '<script>' + audience_js + '</script></body>')

# ======================= 3. recommend =======================
b = rec['baseline']
o = rec['optimized']
g = rec['gain']
rv = rec['params']

samples_rows = ''
for s in rec['samples']:
    recs = ', '.join(x.rsplit('/', 1)[-1] for x in s['recs'])
    samples_rows += ('<tr><td><b>%s</b></td><td class="mono">%s</td><td class="mono">%s</td>'
                     '<td><span class="badge %s">%s</span></td></tr>') % (
        s['uid'], s['recent'][0] if s['recent'] else '-', recs,
        'hit' if s['hit'] else 'miss', '命中' if s['hit'] else '未命中')

rec_body = """
<div class="wrap">
 <div class="kpis">%s</div>
 <div class="grid2c">
  <div class="card"><h3>离线评测指标对比（Top-5）</h3><div id="c_cmp" class="chart" style="height:286px"></div></div>
  <div class="card"><h3>推荐示例（优化版 · 命中样本）</h3>
   <table class="tbl"><thead><tr><th>用户</th><th>最近访问</th><th>Top-5 推荐商品编号</th><th>测试结果</th></tr></thead>
   <tbody>%s</tbody></table>
  </div>
 </div>
 <div class="optbar">
  <div class="optcard"><b>① 序列滑窗共现（窗口 = %d）</b><span>只统计访问序列中相邻 %d 个页面内的共现关系，过滤远距离的偶然共现，使相似度更贴合“下一步访问”。</span></div>
  <div class="optcard" style="border-top-color:#3b6cff"><b>② 双重时间衰减（半衰期 %.0f 天 / %.0f 天）</b><span>共现权重与用户历史权重均按 0.5^(age/半衰期) 衰减，突出近期兴趣漂移，降低过时行为的影响。</span></div>
  <div class="optcard" style="border-top-color:#ffb648"><b>③ 热门度惩罚（β = %.1f）</b><span>最终得分除以物品热度 itemWeight^β，抑制“爆款商品”对推荐列表的垄断，提升长尾与个性化覆盖率。</span></div>
 </div>
 <div class="card" style="margin-top:12px;padding:10px 16px 10px">
  <h3>离线评测方法</h3>
  <div style="font-size:12px;color:#4a5680;line-height:1.7;padding:5px 4px 0">按时间顺序将每个用户的商品页访问序列切分为前 80%% 训练、后 20%% 测试；排除训练期已访问商品后，用训练历史为每个评测用户生成 Top-5 推荐。若推荐列表命中任一测试商品记为一次命中（HitRate@5），并按首次命中的位置取倒数（MRR@5）。共 %d 名有效用户参与评测；基线为全体共现 + 等权历史，优化版采用滑窗共现 + 双重时间衰减 + 热门度惩罚。</div>
 </div>
</div>
""" % (
    ''.join([
        kpi('评测用户数', str(rec['eval_users']), '人', '按时间 80% 训练 / 20% 测试', '#8b6cf6'),
        kpi('基线 HitRate@5', '%.2f' % (b['hr5'] * 100), '%', '全体共现 + 等权历史', '#7a86a8'),
        kpi('优化 HitRate@5', '%.2f' % (o['hr5'] * 100), '%', '提升 +%.2f pp（相对 +%.1f%%）' % (g['hr5_pp'], g['hr5_rel']), '#22c3aa'),
        kpi('基线 MRR@5', '%.4f' % b['mrr5'], '', '命中位置越靠前越高', '#7a86a8'),
        kpi('优化 MRR@5', '%.4f' % o['mrr5'], '', '提升 +%.4f（相对 +%.1f%%）' % (g['mrr5'], g['mrr5_rel']), '#22c3aa'),
    ]),
    samples_rows, rv['window'], rv['window'], rv['pair_half_life'], rv['hist_half_life'], rv['beta'], rec['eval_users'])

rec_js2 = r"""
(function(){
 init('c_cmp', {
  tooltip:{trigger:'axis',axisPointer:{type:'shadow'}},
  legend:{top:0,right:10,itemWidth:12,itemHeight:8,textStyle:{fontSize:11.5,color:'#4a5680'}},
  grid:{left:52,right:22,top:34,bottom:26},
  xAxis:{type:'category',data:['HitRate@5 (%)','MRR@5 (×100)'],axisTick:{show:false},axisLine:{lineStyle:{color:'#c9d3ee'}},axisLabel:{color:'#3c4a75',fontSize:12}},
  yAxis:{type:'value',splitLine:{lineStyle:{color:'#eef2fb'}},axisLabel:{color:'#7a86a8',fontSize:10.5}},
  series:[
   {name:'基线 ItemCF',type:'bar',barWidth:34,data:[+(DATA.baseline.hr5*100).toFixed(2), +(DATA.baseline.mrr5*100).toFixed(2)],
    itemStyle:{borderRadius:[6,6,0,0],color:'#a9b6d8'},label:{show:true,position:'top',fontSize:11,color:'#5a678c',fontWeight:600}},
   {name:'优化 ItemCF',type:'bar',barWidth:34,data:[+(DATA.optimized.hr5*100).toFixed(2), +(DATA.optimized.mrr5*100).toFixed(2)],
    itemStyle:{borderRadius:[6,6,0,0],color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'#1fc9a8'},{offset:1,color:'#8ce9d3'}])},
    label:{show:true,position:'top',fontSize:11,color:'#0d8a68',fontWeight:700}}
  ]
 });
})();
"""

recpage = page('WebLog Insight · 智能推荐', 'recommend.html', rec_body, rec_js)
recpage = recpage.replace('</body>', '<script>' + rec_js2 + '</script></body>')

for name, content in [('overview.html', overview), ('audience.html', audience), ('recommend.html', recpage)]:
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f:
        f.write(content)
    print('generated', os.path.join(OUT, name), len(content))

with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8') as f:
    f.write('<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=overview.html">')
print('DASHBOARD_DONE')