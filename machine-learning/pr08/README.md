# ML ПР-8. Градиентный бустинг — уровень C

Выполнен только уровень C: сравнение XGBoost, LightGBM и CatBoost на Titanic. Полный отчёт с сохранёнными результатами Restart & Run All находится в [`pr08_variant_C.ipynb`](pr08_variant_C.ipynb).

- Разбиение 712/179, `random_state=42`, `test_size=0.2`, `stratify=y`.
- XGBoost 3.4.1: test accuracy 0.7877, F1 0.7077; one-hot.
- LightGBM 4.7.0: 0.8045, F1 0.7244; one-hot.
- CatBoost 1.2.10: 0.8156, F1 0.7317; native categorical handling.
- Подробная таблица времени обучения/inference и размера моделей — в ноутбуке.

Данные сохранены в `data/titanic.csv`. Для запуска из `pr08`:

```bash
python -m pip install -r requirements.txt
jupyter notebook pr08_variant_C.ipynb
```

`gradient_boosting.py` — ранее добавленный дополнительный скрипт на синтетической задаче; он не входит в этот отчёт уровня C.
