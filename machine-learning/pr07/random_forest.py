"""Сравнение дерева и случайного леса, OOB-оценка и две важности."""
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier


def show_importance(title, values, names, limit=8):
    print(f"\n{title}")
    for idx in values.argsort()[::-1][:limit]:
        print(f"  {names[idx]:30s} {values[idx]:.4f}")


def main():
    data = load_breast_cancer()
    x_train, x_test, y_train, y_test = train_test_split(
        data.data, data.target, test_size=0.25, stratify=data.target, random_state=42
    )
    tree = DecisionTreeClassifier(random_state=42, min_samples_leaf=2)
    forest = RandomForestClassifier(
        n_estimators=400, max_features="sqrt", min_samples_leaf=2,
        bootstrap=True, oob_score=True, n_jobs=-1, random_state=42
    )
    tree.fit(x_train, y_train)
    forest.fit(x_train, y_train)
    print(f"Decision tree test accuracy: {accuracy_score(y_test, tree.predict(x_test)):.3f}")
    print(f"Random forest OOB score:     {forest.oob_score_:.3f}")
    print(f"Random forest test accuracy:{accuracy_score(y_test, forest.predict(x_test)):.3f}")
    show_importance("Impurity-based importance", forest.feature_importances_, data.feature_names)
    perm = permutation_importance(
        forest, x_test, y_test, n_repeats=15, random_state=42, n_jobs=-1, scoring="accuracy"
    )
    show_importance("Permutation importance (test set)", perm.importances_mean, data.feature_names)


if __name__ == "__main__":
    main()
