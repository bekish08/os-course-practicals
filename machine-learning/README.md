# Практические работы по машинному обучению — ПР-2, ПР-4, ПР-6, ПР-7–ПР-11, ПР-13

ПР-2 — EDA Titanic, уровни A/B/C; ПР-4 — линейная регрессия Auto MPG, уровни A/B/C; ПР-6 — классификация русских текстов, уровни A/B/C; ПР-8 — сравнение XGBoost, LightGBM и CatBoost на Titanic, уровень C. Материалы ПР-7, ПР-9–ПР-11 и ПР-13 выполнены по присланным конспектам лекций 9–15. ПР-12 (валидация и подбор гиперпараметров) пропущена по просьбе автора. ML-работы хранятся здесь отдельно, чтобы не смешивать их с одноимёнными заданиями по операционным системам.

## Требования

Python 3.10+ и пакеты из `requirements.txt`:

```bash
python -m pip install -r requirements.txt
```

Запуск каждой работы из этой папки:

```bash
jupyter notebook pr02/pr02_template_A.ipynb
jupyter notebook pr02/notebooks/pr02_eda_B.ipynb
jupyter notebook pr02/notebooks/pr02_eda_C.ipynb
jupyter notebook pr04/pr04_template_A.ipynb
jupyter notebook pr04/notebooks/pr04_regression_B.ipynb
jupyter notebook pr04/notebooks/pr04_regression_C.ipynb
jupyter notebook pr06/pr06_template_A.ipynb
jupyter notebook pr06/notebooks/pr06_text_B.ipynb
jupyter notebook pr06/notebooks/pr06_text_C.ipynb
jupyter notebook pr08/pr08_variant_C.ipynb
python pr07/random_forest.py
python pr08/gradient_boosting.py
python pr09/svm_kernels.py
python pr10/clustering.py
python pr11/pca.py
python pr13/mlp.py
```

Данные для ПР-2, ПР-4 и ПР-8 лежат в папках соответствующих работ; скачивать их отдельно не нужно. В ПР-8 и ПР-13 тестовая выборка используется только для итоговой оценки. В ПР-10 содержательная интерпретация кластеров обязательна: внутренняя метрика сама по себе не подтверждает практическую полезность сегментации.
