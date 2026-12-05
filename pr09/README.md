# ПР-9. Распределение памяти — отчёт

**ФИО:** указать перед сдачей
**Группа:** указать CS-31-24 или CS-32-24
**Уровень:** C

Задание — в `TASK.md`. Реализация и измерения выполнены в WSL2 Ubuntu, GCC 15.2.0, Valgrind 3.26.0. Аллокатор резервирует один `mmap`-регион на сценарий (8 MiB для мелких блоков, 24 MiB для смешанных, 96 MiB для крупных). Область работает с `max_align_t` выравниванием. Реализованы `my_malloc`, `my_free`, `my_realloc`, разбиение, слияние соседних свободных блоков и переключаемые `first`/`best` стратегии.

## Сборка и запуск

```bash
make clean all
./allocator_bench --allocator my --strategy first --scenario small
./allocator_bench --allocator my --strategy best --scenario mixed
./allocator_bench --allocator libc --scenario large
bash benchmark.sh first
bash benchmark.sh best
make valgrind
make uaf-demo
make leak-demo
```

`small` выполняет 12 000 мелких выделений, включая рост и уменьшение через realloc с проверкой сохранности данных. `mixed` выделяет 8 000 блоков разных размеров и освобождает каждый второй до повторных выделений. `large` выделяет и затрагивает 64 блока размером 1–1,875 MiB. Время — wall-clock времени сценария; RSS — `getrusage(RUSAGE_SELF).ru_maxrss`. Запуски `my` и glibc идут в отдельных процессах. Результаты зависят от нагрузки и машины.

## Текстовый результат (first-fit)

```text
scenario=small allocator=my strategy=first elapsed_ms=299.917 peak_rss_kb=3968 external_frag_pct=0.01 internal_frag_pct=5.492 internal_slack_bytes=89669
scenario=small allocator=libc strategy=first elapsed_ms=0.939 peak_rss_kb=3456 external_frag_pct=0.52 internal_frag_pct=5.518 internal_slack_bytes=90085
scenario=mixed allocator=my strategy=first elapsed_ms=285.612 peak_rss_kb=17792 external_frag_pct=49.24 internal_frag_pct=0.242 internal_slack_bytes=29992
scenario=mixed allocator=libc strategy=first elapsed_ms=8.627 peak_rss_kb=17536 external_frag_pct=99.70 internal_frag_pct=0.242 internal_slack_bytes=30024
scenario=large allocator=my strategy=first elapsed_ms=66.741 peak_rss_kb=95488 external_frag_pct=0.00 internal_frag_pct=0.000 internal_slack_bytes=0
scenario=large allocator=libc strategy=first elapsed_ms=39.415 peak_rss_kb=95744 external_frag_pct=0.00 internal_frag_pct=0.270 internal_slack_bytes=260608
```

В таблице фрагментация: внешняя / внутренняя, проценты. Для собственного аллокатора внешняя фрагментация вычисляется точно как `1 - largest_free / total_free`; для glibc это приближение по `mallinfo2` (`keepcost / fordblks`), так как публичный API не выдаёт точный наибольший свободный чанк. Внутренний остаток — `malloc_usable_size - requested` для glibc и `capacity - requested` для my_malloc. Снимок mixed-сценария сделан после освобождения каждого второго блока.

| Сценарий | Время, my / glibc, мс | Пиковый RSS, my / glibc, KiB | Внешняя фрагментация, my / glibc, % | Внутренняя фрагментация, my / glibc, % |
|---|---:|---:|---:|---:|
| Много мелких | 299.917 / 0.939 | 3968 / 3456 | 0.01 / ≈0.52 | 5.492 / 5.518 |
| Чередование alloc/free | 285.612 / 8.627 | 17792 / 17536 | 49.24 / ≈99.70 | 0.242 / 0.242 |
| Крупные блоки | 66.741 / 39.415 | 95488 / 95744 | 0.00 / ≈0.00 | 0.000 / 0.270 |

Повторный замер best-fit для mixed: `scenario=mixed allocator=my strategy=best elapsed_ms=637.856 peak_rss_kb=17792 external_frag_pct=49.24 internal_frag_pct=0.242`; для glibc: `elapsed_ms=7.679 peak_rss_kb=17536 external_frag_pct=99.70 internal_frag_pct=0.242`.

## Стратегии размещения

`first_fit` выбирает первый подходящий блок по адресу. Он выигрывает по времени поиска, когда подходящий блок встречается рано; реализация здесь простая и быстрая. `best_fit` выбирает наименьший подходящий блок и может сохранить крупные свободные области при разнообразных размерах запросов, но требует обхода списка свободных кандидатов и замедляет выделение. В измерении mixed-сценария first-fit занял 285.612 ms, best-fit — 637.856 ms; на этих операциях уменьшения фрагментации best-fit не дал. Результат зависит от шаблона запросов.

## Диагностика и Valgrind

Встроенный детектор считает активные блоки и байты при завершении, отклоняет invalid/double free и заполняет освобождённый блок шаблоном `0xDD`; при повторном использовании проверяет сохранность шаблона, чтобы обнаружить вероятную запись после free. `make uaf-demo` выводит `1 possible use-after-free writes`; `make leak-demo` сообщает `1 live allocations, 123 requested bytes`. В отдельном демонстрационном запуске Memcheck при этой внутренней утечке всё равно пишет `All heap blocks were freed`: без регистрации mempool он видит только всю mmap-область, а не наш подблок. Это небольшой диагностический механизм, а не защита памяти: запись обнаруживается при следующем использовании блока, а не в момент нарушения.

`make valgrind` завершился с `ERROR SUMMARY: 0 errors` и `All heap blocks were freed`. Контрольная строка утечек аллокатора: `leak_detector: no live allocations`. Memcheck отслеживает системные malloc/free и mmap как регион целиком, но без Valgrind mempool API не видит внутренние блоки собственного аллокатора. Поэтому отчёт о внутренних утечках здесь даёт наш список блоков; Valgrind хорошо дополняет его проверками стандартной кучи и ошибок доступа.

## Контрольные вопросы

1. **Почему worst-fit придуман, если он оставляет больше отходов, чем best-fit?** Он выбирает крупнейший блок, чтобы после разбиения оставался достаточно крупный пригодный остаток, а не множество очень маленьких «дыр». Это может помочь, если будущие запросы тоже крупные; лучшей стратегии для всех последовательностей нет.
2. **Какую фрагментацию порождает buddy system и почему?** Внутреннюю: запрос округляется до блока степени двойки. Разность между запрошенным размером и округлённым блоком остаётся неиспользуемой внутри выделения. Взамен соседние buddy-блоки одного размера можно быстро объединять.
