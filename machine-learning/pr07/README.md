# ПР-7. Случайный лес

Сравниваются одиночное дерево и случайный лес на встроенном наборе Breast Cancer Wisconsin. Лес использует bootstrap и случайный поднабор признаков. Скрипт выводит test accuracy, OOB score, impurity-based важность и permutation importance.

```bash
python random_forest.py
```

Сопоставьте OOB score с test score. Проверьте, совпадают ли первые признаки в двух списках важности. Важность не означает причинность; коррелирующие признаки могут делить вклад.
