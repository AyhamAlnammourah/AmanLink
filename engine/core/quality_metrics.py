"""Dependency-free binary evaluation metrics, shared by training and scan evaluation."""


def binary_metrics(expected: list[bool], predicted: list[bool]) -> dict:
    tp = sum(a and b for a, b in zip(expected, predicted))
    fp = sum(not a and b for a, b in zip(expected, predicted))
    fn = sum(a and not b for a, b in zip(expected, predicted))
    tn = sum(not a and not b for a, b in zip(expected, predicted))
    ratio = lambda a, b: a / b if b else None
    return {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
            'precision': ratio(tp, tp + fp), 'recall': ratio(tp, tp + fn),
            'f1': ratio(2 * tp, 2 * tp + fp + fn), 'false_positive_rate': ratio(fp, fp + tn)}
