# ПР-6. Классификация текстов

**ФИО:** указать перед сдачей  
**Группа:** CS-31-24 / CS-32-24  
**Уровни:** A, B и C

## A — базовое сравнение
Заполненный `pr06_template_A.ipynb`: CountVectorizer и TF-IDF + MultinomialNB на учебной выборке RuReviews (3000 отзывов, stratified 80/20, seed 42). На фиксированном тестовом наборе: BoW — 6414 признаков, accuracy 0.912, F1 negative 0.883; TF-IDF — 6414, 0.873 и 0.817. BoW оказался лучше на этом разбиении. Пять ошибок показаны в ноутбуке.

## B — очистка и модели
`notebooks/pr06_text_B.ipynb`: русский Snowball stemming, lower-case, `ё→е`, удаление цифр и пунктуации, TF-IDF (`min_df=2`, `max_df=0.95`) и сравнение MultinomialNB, LogisticRegression, LinearSVC. Стоп-слова не удаляют отрицания `не`, `нет`, `ни`, `нельзя`, `никогда`. Результат на test: LogisticRegression — accuracy 0.925, F1 negative 0.907; LinearSVC — 0.903 / 0.878; MultinomialNB — 0.902 / 0.867. В конце показаны пять ошибок и гипотезы.

## C — отдельный корпус
`notebooks/pr06_text_C.ipynb` использует сбалансированную выборку из `data/reviews_kaspi_ru.csv`: русские Kaspi отзывы из [akanat/russian_reviews_dataset](https://github.com/akanat/russian_reviews_dataset), лицензия MIT. В выборке 7446 документов (3723 на класс): оценки 1–2 отображены в negative, 4–5 — positive; оценка 3 исключена. Это слабая разметка по звёздному рейтингу. Сравниваются LogisticRegression и LinearSVC. На тестовом срезе F1 negative составил 0.916 для LogisticRegression и 0.918 для LinearSVC (accuracy 0.913 и 0.917 соответственно). Полный исходный корпус содержит 112049 русских и 6756 казахских отзывов.

## Запуск
Из каталога `pr06` установите `pip install -r requirements.txt`, затем откройте ноутбуки в Jupyter и выполните Restart & Run All. Пути к данным заданы относительно папки `notebooks` для B/C и корня для A. Все векторизаторы находятся внутри Pipeline, поэтому словарь строится только по тренировочной выборке.

Перед сдачей заполните ФИО и оставьте свою группу.
