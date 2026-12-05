import sys
from collections import defaultdict


def load_transactions(path):
    transactions = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items = frozenset(x.strip() for x in line.split(",") if x.strip())
                transactions.append(items)
    return transactions


def apriori(transactions, min_support_count):
    item_count = defaultdict(int)
    for txn in transactions:
        for item in txn:
            item_count[frozenset([item])] += 1

    current = {itemset: cnt for itemset, cnt in item_count.items()
               if cnt >= min_support_count}
    frequent = dict(current)
    k = 2

    while current:
        previous = list(current.keys())
        candidates = set()
        for i in range(len(previous)):
            for j in range(i + 1, len(previous)):
                union = previous[i] | previous[j]
                if len(union) == k:
                    if all((union - {x}) in current for x in union):
                        candidates.add(union)

        candidate_count = defaultdict(int)
        for txn in transactions:
            for candidate in candidates:
                if candidate <= txn:
                    candidate_count[candidate] += 1

        current = {c: cnt for c, cnt in candidate_count.items()
                   if cnt >= min_support_count}
        if not current:
            break
        frequent.update(current)
        k += 1

    return frequent


def main():
    input_path = sys.argv[1] if len(sys.argv) > 1 else "transactions.txt"
    min_support_count = int(sys.argv[2]) if len(sys.argv) > 2 else 4

    transactions = load_transactions(input_path)
    frequent = apriori(transactions, min_support_count)

    ordered = sorted(frequent.items(),
                     key=lambda kv: (len(kv[0]), sorted(kv[0])))
    for itemset, support in ordered:
        print("(" + ",".join(sorted(itemset)) + ",support=" + str(support) + ")")


if __name__ == "__main__":
    main()
