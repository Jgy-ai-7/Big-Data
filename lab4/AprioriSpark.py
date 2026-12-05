import sys
from pyspark import SparkContext


def main():
    input_path = sys.argv[1] if len(sys.argv) > 1 else \
        "hdfs://localhost:9000/lab4/transactions.txt"
    min_support_count = int(sys.argv[2]) if len(sys.argv) > 2 else 4

    sc = SparkContext("local[*]", "AprioriSpark")
    lines = sc.textFile(input_path)
    transactions = lines.map(
        lambda line: frozenset(x.strip() for x in line.split(",") if x.strip())
    )

    l1 = (transactions
          .flatMap(lambda txn: [(item, 1) for item in txn])
          .reduceByKey(lambda a, b: a + b)
          .filter(lambda kv: kv[1] >= min_support_count)
          .collect())

    frequent = {frozenset([item]): cnt for item, cnt in l1}
    current = set(frequent.keys())
    k = 2

    while current:
        previous = list(current)
        candidates = set()
        for i in range(len(previous)):
            for j in range(i + 1, len(previous)):
                union = previous[i] | previous[j]
                if len(union) == k:
                    if all((union - {x}) in current for x in union):
                        candidates.add(union)

        if not candidates:
            break

        broadcast_candidates = sc.broadcast(candidates)
        counted = (transactions
                   .flatMap(lambda txn: [(candidate, 1)
                                         for candidate in broadcast_candidates.value
                                         if candidate <= txn])
                   .reduceByKey(lambda a, b: a + b)
                   .filter(lambda kv: kv[1] >= min_support_count)
                   .collect())

        if not counted:
            break

        current = set()
        for itemset, cnt in counted:
            frequent[itemset] = cnt
            current.add(itemset)
        k += 1

    sc.stop()

    ordered = sorted(frequent.items(),
                     key=lambda kv: (len(kv[0]), sorted(kv[0])))
    for itemset, support in ordered:
        print("(" + ",".join(sorted(itemset)) + ",support=" + str(support) + ")")


if __name__ == "__main__":
    main()
