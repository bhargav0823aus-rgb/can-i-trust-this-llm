"""The measurements, written out in full. Predictions of None mean the model gave no usable answer."""
import math

import numpy as np


def accuracy(truth, predicted):
    return float(np.mean([t == p for t, p in zip(truth, predicted)]))


def macro_f1(truth, predicted):
    """F1 for each label, then the plain average, so rare labels count as much as common ones."""
    scores = []
    for label in sorted(set(truth)):
        tp = sum(t == label == p for t, p in zip(truth, predicted))
        wrong = sum((t == label) != (p == label) for t, p in zip(truth, predicted))
        scores.append(2 * tp / (2 * tp + wrong) if tp else 0.0)
    return float(np.mean(scores))


def interval(metric, truth, predicted, rounds=1000, seed=0):
    """95% interval, from scoring many random re-draws of the test items."""
    rng, n = np.random.default_rng(seed), len(truth)
    scores = [metric([truth[i] for i in pick], [predicted[i] for i in pick]) for pick in rng.integers(0, n, (rounds, n))]
    return [float(x) for x in np.percentile(scores, (2.5, 97.5))]


def mcnemar(truth, a, b):
    """Chance of a gap this big between two models if they were equally good (exact test).

    Only the items where exactly one of them is right carry any information.
    """
    only_a = sum(t == x != y for t, x, y in zip(truth, a, b))
    only_b = sum(t == y != x for t, x, y in zip(truth, a, b))
    n, k = only_a + only_b, min(only_a, only_b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def calibration_error(truth, predicted, confidence, bins=10):
    """Average gap between how sure the model says it is and how often it is right."""
    right = np.array([t == p for t, p in zip(truth, predicted)], float)
    conf = np.array(confidence, float)
    which = np.minimum((conf * bins).astype(int), bins - 1)
    return float(sum(abs(right[which == b].mean() - conf[which == b].mean()) * (which == b).mean() for b in set(which)))


def kappa(a, b):
    """Agreement between two raters, corrected for the agreement expected by chance."""
    observed = np.mean([x == y for x, y in zip(a, b)])
    chance = sum(np.mean([x == v for x in a]) * np.mean([y == v for y in b]) for v in set(a) | set(b))
    return float((observed - chance) / (1 - chance)) if chance < 1 else 1.0


def all_agree(runs):
    """Share of items that get the same answer in every run."""
    return float(np.mean([len(set(answers)) == 1 for answers in zip(*runs)]))
