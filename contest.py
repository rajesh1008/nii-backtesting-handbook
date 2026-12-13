from fractions import Fraction as F

forecasts = {"A": [10, 12, 8], "B": [11, 13, 10]}
vintages = {"first": [10, 12, 9], "restated": [11, 13, 10]}

def mae(prediction, actual):
    assert len(prediction) == len(actual) > 0
    return F(sum(abs(p - a) for p, a in zip(prediction, actual)), len(actual))

for name, actual in vintages.items():
    errors = {model: mae(pred, actual) for model, pred in forecasts.items()}
    winner = min(errors, key=errors.get)
    assert winner == {"first": "A", "restated": "B"}[name]
    print(f"{name}: A MAE {errors['A']}, B MAE {errors['B']}, winner {winner}")
