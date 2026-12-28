#!/bin/bash
export JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64
export HADOOP_HOME=/home/hadoop/hadoop-3.3.6
export SPARK_HOME=/home/hadoop/spark
export HADOOP_CONF_DIR=$HADOOP_HOME/etc/hadoop
export YARN_CONF_DIR=$HADOOP_HOME/etc/hadoop
export PATH=$PATH:$HADOOP_HOME/bin:$HADOOP_HOME/sbin:$SPARK_HOME/bin
cd "$(dirname "$0")"

# 1. 启动 HDFS / YARN
start-dfs.sh
start-yarn.sh
sleep 5

# 2. 上传日志到 HDFS
hdfs dfs -mkdir -p /lab5
hdfs dfs -put -f access.log /lab5/access.log

# 3. Spark on YARN 运行日志分析与推荐作业
spark-submit --master yarn --deploy-mode client \
  --num-executors 1 --executor-cores 1 --executor-memory 1g --driver-memory 1g \
  LogAnalyzer.py hdfs://localhost:9000/lab5/access.log result

# 4. 生成可视化仪表盘并启动本地服务
python3 dashboard.py
cd dashboard
python3 -m http.server 8080