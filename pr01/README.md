# ПР-1. Установка Linux и знакомство с терминалом

**ФИО:** указать перед сдачей
**Группа:** указать CS-31-24 или CS-32-24
**Уровень:** A (обязательная часть); дополнительно сохранён ранее выполненный материал C.

Задание: [TASK.md](TASK.md). Проверка выполнена в WSL2 под Ubuntu 26.04 LTS.

## Вариант A — обязательная часть

### 1. Окружение и команды

```text
whoami
bekish

pwd
/home/bekish/os-course/pr01

uname -a
Linux DESKTOP-SGTD8LO 6.6.114.1-microsoft-standard-WSL2 #1 SMP PREEMPT_DYNAMIC Mon Dec 1 20:46:23 UTC 2025 x86_64 GNU/Linux

lsb_release -a
Distributor ID: Ubuntu
Description: Ubuntu 26.04 LTS
Release: 26.04
Codename: resolute
```

Ubuntu уже установлена в WSL2. Каталог создан/проверен командами `mkdir -p ~/os-course/pr01` и `cd ~/os-course/pr01`. Текущий каталог — `/home/bekish/os-course/pr01`.

### 2. Создание и просмотр about.txt

```bash
echo "Операционные системы" > about.txt
echo "Практическая работа №1" >> about.txt
cat about.txt
```

Вывод `cat about.txt`:

```text
Операционные системы
Практическая работа №1
```

Файл также включён в эту папку репозитория.

### 3. Права и столбцы `ls -la`

Фрагмент вывода в WSL:

```text
-rw-r--r-- 1 bekish bekish 83 Dec  5 20:55 about.txt
```

- `-rw-r--r--` — тип и права: обычный файл; владелец читает и пишет, группа и остальные читают.
- `1` — число жёстких ссылок.
- первое `bekish` — владелец файла.
- второе `bekish` — группа-владелец.
- `83` — размер файла в байтах в UTF-8.
- `Dec 5 20:55` — время последнего изменения в момент выполнения команды.
- `about.txt` — имя.

Полный `ls -la` также показал `.` (текущий каталог), `..` (родительский каталог), `README.md`, `logger.py`, `results/` и существовавшие вспомогательные файлы WSL.

### 4. Инструменты

Проверено, что необходимые пакеты уже установлены; повторная установка не требовалась:

| Пакет | Версия | Статус |
|---|---|---|
| git | 2.53.0-1ubuntu1.1 | установлен |
| python3 | 3.14.3-0ubuntu2 | установлен |
| build-essential | 12.12ubuntu2.26.04.2 | установлен |

## Дополнительный вариант C — systemd и автоматизация

Работа выполнена в Ubuntu 26.04 LTS в среде WSL2 на Windows 11. Файл `logger.py` записывает локальное время в `results/time.log` каждые 10 секунд. Unit-файл службы приведён в [`time-logger.service`](time-logger.service). Для установки на этой машине замените пути на фактический каталог, затем выполните:

```bash
sudo cp time-logger.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now time-logger.service
systemctl status time-logger.service --no-pager
journalctl -u time-logger.service --no-pager -n 10
```

Основные параметры unit-файла: `User` задаёт пользователя, `WorkingDirectory` — рабочий каталог, `ExecStart` — запускаемый скрипт, `Restart=on-failure` включает перезапуск после сбоя, `WantedBy=multi-user.target` задаёт цель автозапуска. В прошлой проверке службы состояние было `active (running)`, автозапуск — `enabled`.

Команды анализа загрузки:

```bash
systemd-analyze
systemd-analyze blame
systemd-analyze critical-chain
```

Сохранённый результат `systemd-analyze`:

```text
Startup finished in 2.027s (userspace)
graphical.target reached after 2.026s in userspace.
```

Это время относится к Linux-среде WSL, а не ко всей загрузке Windows. В `systemd-analyze blame` заметное отображаемое время было у `motd-news.service`, `landscape-client.service` и `snapd.seeded.service`; перед отключением любой службы нужно проверить её назначение и зависимости. Аномальное значение `wsl-pro.service` не совпадало с общей длительностью загрузки, поэтому его нельзя считать фактической задержкой системы.

| Критерий | systemd | OpenRC |
|---|---|---|
| Конфигурация | unit-файлы | скрипты служб и конфигурация OpenRC |
| Управление | `systemctl` | `rc-service` |
| Автозапуск | `systemctl enable` | `rc-update add` |
| Журналы | обычно `journalctl` | часто syslog и отдельные журналы |
| Примеры | Ubuntu и другие дистрибутивы | Alpine Linux |

Сравнение OpenRC теоретическое; OpenRC отдельно не устанавливался.

## Вывод

В обязательной части A проверены сведения о системе, создан `about.txt`, разобраны права и столбцы `ls -la`, подтверждено наличие Git, Python и build-essential. Дополнительная часть C описывает службу systemd, её журнал и измерение времени запуска.
