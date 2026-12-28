# 实验五 数据分析系统的设计与实现

基于 Hadoop（HDFS + YARN）与 Spark 的网站日志分析与页面推荐系统 **WebLog Insight**：对模拟的网站访问日志进行清洗、统计分析与 Item-CF 页面推荐，并用 ECharts 图表化展示结果。

## 系统功能

1. **日志解析与清洗**：解析 Apache combined 格式日志（附加 `uid=` 用户标识），提取 IP、时间、URL、状态码、响应字节数、User-Agent 等字段，并解析浏览器与操作系统。
2. **流量概览**：总 PV、独立 IP（UV）、总流量、平均页面大小、错误请求率、HTTP 状态码分布。
3. **时间分析**：24 小时访问量分布与访问高峰期、每日访问量与流量趋势。
4. **用户与页面分析**：浏览器分布、操作系统分布、访问量 Top 10 页面、Top 10 客户端 IP。
5. **页面推荐（高级要求）**：基于物品协同过滤（Item-CF）的下一页推荐，并做离线评测（HitRate@5 / MRR@5）。
   - 基线版：全体共现 + 等权历史；
   - 优化版：序列滑窗共现（窗口 = 3）+ 双重时间衰减（共现半衰期 2 天、历史半衰期 1 天）+ 热门度惩罚（β = 0.2）。
6. **可视化界面**：`dashboard/` 下 3 个 ECharts 页面（流量总览 / 用户与页面 / 智能推荐）。

## 文件说明

| 文件 | 说明 |
| --- | --- |
| `gen_logs.py` | 生成模拟访问日志 `access.log`（30,000 条，7 天，800 用户） |
| `access.log` | 网站访问日志数据集（Apache combined + uid） |
| `LogAnalyzer.py` | PySpark 主程序：日志统计 + Item-CF 推荐及评测，结果写入 `result/*.json` |
| `dashboard.py` | 读取 `result/*.json` 生成 `dashboard/overview.html`、`audience.html`、`recommend.html` |
| `echarts.min.js` | ECharts 5.5.1 前端绘图库（本地引入，离线可用） |
| `run.sh` | 一键脚本：启动 HDFS/YARN → 上传日志 → spark-submit → 生成仪表盘 → 启动 Web 服务 |

## 运行方式

```bash
# 1. 生成数据集（已有 access.log 时可跳过）
python3 gen_logs.py

# 2. 一键运行（Hadoop 3.3.6 + Spark 3.5.3，Spark on YARN）
bash run.sh
# 浏览器访问 http://localhost:8080/overview.html
```

或分步执行：

```bash
start-dfs.sh && start-yarn.sh
hdfs dfs -mkdir -p /lab5 && hdfs dfs -put -f access.log /lab5/access.log
spark-submit --master yarn --deploy-mode client \
  --num-executors 1 --executor-cores 1 --executor-memory 1g --driver-memory 1g \
  LogAnalyzer.py hdfs://localhost:9000/lab5/access.log result
python3 dashboard.py
python3 -m http.server 8080 --directory dashboard
```

## 实验结果（Spark on YARN）

- 日志 30,000 行，有效 30,000 行；PV = 30,000，独立 IP = 800，总流量 645.42 MB，平均页面 22.03 KB，错误请求 1,162 次（3.87%）。
- 访问高峰时段 10:00–11:00（峰值 PV 2,315）；20:00 前后为次高峰。
- 浏览器 Top3：Chrome 17,184（57.3%）、Safari 4,569、Edge 3,769；操作系统 Top3：Windows 18,255、Android 6,375、iOS 3,451。
- 页面 Top3：`/home` 4,150、`/search` 2,348、`/cart` 1,459。
- 推荐评测（732 名评测用户，Top-5）：
  - 基线 Item-CF：HitRate@5 = 0.6530，MRR@5 = 0.3849
  - 优化 Item-CF：HitRate@5 = 0.6749，MRR@5 = 0.4130
  - 提升：HitRate@5 +2.19pp（相对 +3.3%），MRR@5 +0.0282（相对 +7.3%）

## 运行环境

- Ubuntu 22.04（Oracle VirtualBox 虚拟机，4 GB 内存）
- Hadoop 3.3.6（HDFS + YARN 伪分布式）
- Spark 3.5.3（PySpark，Scala 2.12.18，Spark on YARN）
- OpenJDK 1.8.0_514
- Python 3.10.12，ECharts 5.5.1