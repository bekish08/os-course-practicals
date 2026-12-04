"""Подбор числа кластеров и содержательное описание сегментов."""
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import davies_bouldin_score, silhouette_score
from sklearn.preprocessing import StandardScaler


def main():
    rng = np.random.default_rng(12)
    centers = np.array([[25, 3, 1], [90, 8, 5], [55, 2, 0], [140, 5, 2]], dtype=float)
    spreads = np.array([[9, 1.0, .6], [18, 1.4, 1.2], [12, .7, .5], [22, 1.0, .8]])
    blocks = [rng.normal(center, spread, size=(180, 3)) for center, spread in zip(centers, spreads)]
    x = np.clip(np.vstack(blocks), a_min=[0, 0, 0], a_max=None)
    names = ["monthly_spend", "visits_per_month", "returns_per_year"]
    scaler = StandardScaler()
    z = scaler.fit_transform(x)

    print("k | silhouette | Davies-Bouldin")
    candidates = []
    for k in range(2, 7):
        model = KMeans(n_clusters=k, n_init=20, random_state=42).fit(z)
        sil = silhouette_score(z, model.labels_)
        db = davies_bouldin_score(z, model.labels_)
        print(f"{k} | {sil:.3f} | {db:.3f}")
        candidates.append((sil, k))

    best_k = max(candidates)[1]
    model = KMeans(n_clusters=best_k, n_init=20, random_state=42).fit(z)
    print(f"\nProfile means for selected k={best_k} (original feature units):")
    for cluster in range(best_k):
        mean = x[model.labels_ == cluster].mean(axis=0)
        profile = ", ".join(f"{name}={value:.1f}" for name, value in zip(names, mean))
        print(f"Cluster {cluster}: {profile}")


if __name__ == "__main__":
    main()
