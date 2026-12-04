"""Сравнение ядер SVM на нелинейной задаче."""
from sklearn.datasets import make_moons
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


def main():
    x, y = make_moons(n_samples=1600, noise=0.28, random_state=7)
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, stratify=y, random_state=21
    )
    for kernel in ("linear", "poly", "rbf"):
        model = make_pipeline(StandardScaler(), SVC(kernel=kernel, C=2.0, gamma="scale"))
        model.fit(x_train, y_train)
        svc = model[-1]
        print(f"{kernel:7s} accuracy={accuracy_score(y_test, model.predict(x_test)):.3f}; "
              f"support vectors={svc.n_support_.tolist()}")


if __name__ == "__main__":
    main()
