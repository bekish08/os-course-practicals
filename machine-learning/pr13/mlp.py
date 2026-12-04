"""MLP для табличных данных с простыми базовыми сравнениями."""
from sklearn.datasets import load_breast_cancer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def report(name, model, x_test, y_test):
    pred = model.predict(x_test)
    print(f"{name:18s} accuracy={accuracy_score(y_test, pred):.3f} "
          f"precision={precision_score(y_test, pred):.3f} "
          f"recall={recall_score(y_test, pred):.3f} f1={f1_score(y_test, pred):.3f}")


def main():
    data = load_breast_cancer()
    x_train, x_test, y_train, y_test = train_test_split(
        data.data, data.target, test_size=0.25, stratify=data.target, random_state=42
    )
    baseline = DummyClassifier(strategy="most_frequent").fit(x_train, y_train)
    forest = RandomForestClassifier(n_estimators=300, min_samples_leaf=2,
                                    n_jobs=-1, random_state=42).fit(x_train, y_train)
    mlp = make_pipeline(
        StandardScaler(),
        MLPClassifier(hidden_layer_sizes=(32, 16), activation="relu", solver="adam",
                      alpha=0.01, early_stopping=True, max_iter=1000,
                      random_state=42, n_iter_no_change=30)
    ).fit(x_train, y_train)
    report("Dummy baseline", baseline, x_test, y_test)
    report("Random forest", forest, x_test, y_test)
    report("MLP", mlp, x_test, y_test)
    print(f"MLP epochs: {mlp[-1].n_iter_}")


if __name__ == "__main__":
    main()
