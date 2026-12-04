"""Сравнение Random Forest и Gradient Boosting с ранней остановкой."""
from sklearn.datasets import make_classification
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split


def main():
    x, y = make_classification(
        n_samples=2400, n_features=24, n_informative=8, n_redundant=6,
        class_sep=0.9, flip_y=0.04, random_state=17
    )
    x_trainval, x_test, y_trainval, y_test = train_test_split(
        x, y, test_size=0.2, stratify=y, random_state=41
    )
    x_train, x_val, y_train, y_val = train_test_split(
        x_trainval, y_trainval, test_size=0.25, stratify=y_trainval, random_state=42
    )
    candidate = GradientBoostingClassifier(
        n_estimators=300, learning_rate=0.05, max_depth=2,
        subsample=0.8, random_state=42
    ).fit(x_train, y_train)
    scores = [accuracy_score(y_val, pred) for pred in candidate.staged_predict(x_val)]
    best_n = max(range(len(scores)), key=scores.__getitem__) + 1
    print(f"Validation-best boosting iterations: {best_n}; accuracy={scores[best_n-1]:.3f}")

    boosted = GradientBoostingClassifier(
        n_estimators=best_n, learning_rate=0.05, max_depth=2,
        subsample=0.8, random_state=42
    ).fit(x_trainval, y_trainval)
    forest = RandomForestClassifier(
        n_estimators=400, min_samples_leaf=2, n_jobs=-1, random_state=42
    ).fit(x_trainval, y_trainval)
    for name, model in (("Gradient boosting", boosted), ("Random forest", forest)):
        probabilities = model.predict_proba(x_test)[:, 1]
        print(f"{name:20s} accuracy={accuracy_score(y_test, model.predict(x_test)):.3f} "
              f"ROC AUC={roc_auc_score(y_test, probabilities):.3f}")


if __name__ == "__main__":
    main()
