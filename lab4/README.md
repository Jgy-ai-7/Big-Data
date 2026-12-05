# 实验四 并行化数据挖掘算法设计

## 算法选型

采用 **Apriori 频繁项集挖掘算法**，分别用单机版（纯 Python）和并行版（PySpark）实现，
在同一数据集、同一最小支持度计数（`min_support_count = 4`）下运行，两种实现输出的
频繁项集及支持度完全一致（`diff` 校验为 `DIFF_IDENTICAL`）。

## 数据集

`transactions.txt`：28 条购物篮交易，每行一条交易，商品以英文逗号分隔，无表头。

## 文件说明

| 文件 | 说明 |
| --- | --- |
| `transactions.txt` | 购物篮交易数据集（28 条） |
| `AprioriSingle.py` | 单机版 Apriori（纯 Python，无第三方依赖） |
| `AprioriSpark.py` | 并行版 Apriori（PySpark，`local[*]`，候选集广播 + RDD 并行计数） |

## 运行方式

### 1. 单机版（非并行）

```bash
python3 AprioriSingle.py transactions.txt 4
```

### 2. 并行版（HDFS + Spark 伪分布式）

先启动 HDFS 与 YARN：

```bash
start-dfs.sh
start-yarn.sh
```

上传数据集到 HDFS：

```bash
hdfs dfs -mkdir -p /lab4
hdfs dfs -put -f transactions.txt /lab4/transactions.txt
```

提交 Spark 作业：

```bash
spark-submit AprioriSpark.py hdfs://localhost:9000/lab4/transactions.txt 4
```

## 结果

最小支持度计数为 4 时，共挖掘出 **21 个频繁项集**：13 个一阶项集、7 个二阶项集、
1 个三阶项集。单机版与 Spark 版输出逐行相同。

## 运行环境

- Ubuntu 22.04（Oracle VirtualBox 虚拟机，4 GB 内存）
- Hadoop 3.3.6（HDFS + YARN 伪分布式）
- Spark 3.5.3（PySpark，Scala 2.12.18）
- OpenJDK 1.8.0_514
- Python 3.10.12
