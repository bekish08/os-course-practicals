"""Сравнение логистической регрессии до и после PCA."""
from sklearn.datasets import make_classification
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def main():
    x, y = make_classification(
        n_samples=1800, n_features=40, n_informative=8, n_redundant=20,
        n_repeated=2, class_sep=0.8, random_state=31
    )
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, stratify=y, random_state=42
    )
    baseline = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=42))
    reduced = make_pipeline(
        StandardScaler(), PCA(n_components=0.95, svd_solver="full"),
        LogisticRegression(max_iter=2000, random_state=42)
    )
    baseline.fit(x_train, y_train)
    reduced.fit(x_train, y_train)
    pca = reduced.named_steps["pca"]
    print(f"Original features: {x.shape[1]}; PCA components: {pca.n_components_}")
    print(f"Explained variance retained: {pca.explained_variance_ratio_.sum():.3f}")
    print(f"Baseline test accuracy: {accuracy_score(y_test, baseline.predict(x_test)):.3f}")
    print(f"PCA test accuracy:      {accuracy_score(y_test, reduced.predict(x_test)):.3f}")


if __name__ == "__main__":
    main()
