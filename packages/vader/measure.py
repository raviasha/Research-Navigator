from math import sqrt


def label(x, cut):
    return 1 if x >= cut else (-1 if x <= -cut else 0)


def corr(x, y):
    assert len(x) == len(y)
    a = sum(x) / len(x)
    b = sum(y) / len(y)
    return round(
        sum((u - a) * (v - b) for u, v in zip(x, y))
        / sqrt(sum((u - a) ** 2 for u in x) * sum((v - b) ** 2 for v in y)),
        6,
    )


def metrics(y, p):
    assert len(y) == len(p) > 0
    cm = [[0] * 3 for _ in range(3)]
    for i, j in zip(y, p):
        cm[i + 1][j + 1] += 1
    n = len(y)
    acc = sum(cm[i][i] for i in range(3)) / n
    counts = [sum(r) for r in cm]
    f = [2 * cm[i][i] / max(1, counts[i] + sum(r[i] for r in cm)) for i in range(3)]
    return {
        "n": n,
        "matrix": cm,
        "macro": round(sum(f) / 3, 6),
        "micro": round(acc, 6),
        "weighted": round(sum(x * y for x, y in zip(f, counts)) / n, 6),
        "by_class": [round(a, 6) for a in f],
    }
