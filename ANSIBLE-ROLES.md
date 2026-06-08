# Никита: Ansible без ручного захода на сервер

Цель этой части работ: привести текущий Ansible к структуре, которую можно перенести в реальные backend-проекты как базовый шаблон подготовки сервера и деплоя без ручной настройки по SSH.

Текущий scope:

- backend-only;
- без Docker;
- один application server;
- nginx + gunicorn + Django + PostgreSQL;
- первичная настройка сервера через `ansible/site.yml`;
- деплой приложения через `ansible/deploy.yml`;
- ручной заход на сервер для настройки не требуется.

Не входит в текущий scope:

- генератор проекта и пользовательский ввод;
- Docker-вариант;
- frontend pipeline;
- production hardening;
- Ansible Vault;
- rollback releases;
- несколько окружений с отдельными inventory.

## Точки входа

```bash
ansible-playbook ansible/site.yml
ansible-playbook ansible/deploy.yml
```

`site.yml` готовит сервер. `deploy.yml` раскатывает приложение и перезапускает сервисы.

## Структура ролей

```text
ansible/
├── site.yml
├── deploy.yml
├── group_vars/
│   └── all/
│       ├── database.yml
│       ├── packages.yml
│       ├── paths.yml
│       ├── project.yml
│       ├── runtime.yml
│       ├── services.yml
│       └── users.yml
└── roles/
    ├── app_layout/
    ├── base/
    ├── deploy/
    ├── gunicorn/
    ├── nginx/
    ├── postgresql/
    ├── python_runtime/
    └── users/
```

| Role             | Ответственность                                                                              |
| ---------------- | -------------------------------------------------------------------------------------------- |
| `base`           | Установка системных пакетов                                                                  |
| `users`          | Пользователь проекта, `r2d2`, sudoers, SSH keys                                              |
| `app_layout`     | `/var/www/<project>/ss`, `releases`, `shared`, `.env`, `current`                             |
| `python_runtime` | Установка и shell-настройка `pyenv`                                                          |
| `postgresql`     | Запуск PostgreSQL, роль БД, пароль, база                                                     |
| `gunicorn`       | Systemd unit для gunicorn                                                                    |
| `nginx`          | Nginx site config, enable site, disable default, reload через handler                        |
| `deploy`         | Release, rsync исходников, зависимости, миграции, статика, switch, restart services, cleanup |

Роли оставлены достаточно крупными. Например, деплой не разбит на 6 отдельных ролей, потому что это усложнило бы повседневный запуск без реальной пользы на текущем этапе.

## Переменные

Переменные больше не лежат одним большим файлом. Вместо `group_vars/all.yml` используется каталог `group_vars/all/`.

| Файл           | Что содержит                                          |
| -------------- | ----------------------------------------------------- |
| `project.yml`  | Имя проекта, домен, IP                                |
| `users.yml`    | Пользователи, временные пароли, путь к SSH public key |
| `database.yml` | PostgreSQL DB/user/password                           |
| `paths.yml`    | `deploy_root`, `releases`, `current`, `shared`        |
| `runtime.yml`  | Python/pyenv                                          |
| `services.yml` | Gunicorn socket/workers/timeout                       |
| `packages.yml` | Системные пакеты                                      |

Важно: сейчас эти переменные применяются ко всем inventory-хостам, потому что лежат в `group_vars/all/`. Для реальных окружений следующий шаг: вынести окружения в отдельные группы и переменные:

```text
group_vars/
├── all/
├── local/
├── staging/
└── production/
```

## Tags

Теги стоят на конкретных задачах внутри ролей, а не на подключении ролей в `site.yml`. Это важно: теги на роли наследуются всеми задачами роли и делают частичный запуск менее точным.

### Подготовка сервера

Полный список тегов `site.yml`:

| Tag | Что запускает | Когда использовать |
| --- | --- | --- |
| `base` | Базовая роль установки системных пакетов | Когда нужно явно запустить всю базовую подготовку |
| `packages` | Установку системных пакетов из `server_packages` | После изменения `packages.yml` |
| `users` | Создание проектного пользователя, guru-пользователя, sudoers и SSH-доступа | При изменении пользовательской схемы |
| `sudoers` | Только правила `/etc/sudoers.d/<project>` | После изменения sudo-команд |
| `ssh` | SSH-директории и `authorized_keys` пользователей | После изменения SSH public key |
| `app` | Структуру приложения и `.env` | Когда нужно обновить app layout целиком |
| `layout` | Директории `deploy_root`, `releases`, `shared`, `current` | После изменения путей деплоя |
| `env` | Копирование локального `.env` в `shared/config/.env` | После изменения `.env` |
| `runtime` | Runtime-подготовку Python через pyenv | После изменения runtime-подхода |
| `pyenv` | Установку и shell-настройку pyenv | После изменения `python_runtime` роли |
| `database` | PostgreSQL service, role, password и database | При настройке БД |
| `postgres` | То же, что `database`, алиас для PostgreSQL | Когда удобнее запускать по имени сервиса |
| `gunicorn` | Systemd unit gunicorn и enable сервиса | После изменения gunicorn unit |
| `systemd` | Systemd-related задачи gunicorn | После изменения systemd unit или daemon reload |
| `nginx` | Nginx config, enable site, disable default, start nginx | После изменения nginx-роли целиком |
| `nginx_config` | Только site config и symlink-related nginx-задачи | После изменения nginx template без установки пакетов |

```bash
# Только системные пакеты
ansible-playbook ansible/site.yml --tags packages

# Только пользователи и sudoers
ansible-playbook ansible/site.yml --tags users
ansible-playbook ansible/site.yml --tags sudoers
ansible-playbook ansible/site.yml --tags ssh

# Только структура приложения и env
ansible-playbook ansible/site.yml --tags layout
ansible-playbook ansible/site.yml --tags env

# Только runtime
ansible-playbook ansible/site.yml --tags pyenv

# Только PostgreSQL
ansible-playbook ansible/site.yml --tags postgres

# Только gunicorn или nginx
ansible-playbook ansible/site.yml --tags gunicorn
ansible-playbook ansible/site.yml --tags nginx
```

### Деплой

Полный список тегов `deploy.yml`:

| Tag | Что запускает | Когда использовать |
| --- | --- | --- |
| `always` | `Freeze release paths` | Вспомогательный тег Ansible, нужен для tagged-запусков деплоя |
| `deploy` | Весь deploy flow | Обычный безопасный запуск деплоя |
| `release` | Создание release-директории | Редко отдельно; обычно вместе с `deploy` |
| `source` | Создание release-директории и копирование исходников | Когда нужно только обновить исходники в новом release |
| `shared` | Symlink на `.env`, `uploads`, `logs` | После изменения shared layout |
| `runtime` | Установка Python и Poetry | После изменения runtime-инструментов |
| `python` | Установка версии Python через pyenv | После изменения `python_version` |
| `poetry` | Установка Poetry и зависимостей | После изменения dependency flow |
| `dependencies` | `poetry env use` и `poetry install --no-root` | После изменения зависимостей |
| `migrations` | `python manage.py migrate` | Для отдельного запуска миграций в текущем release context |
| `static` | `collectstatic --noinput` | Для отдельной пересборки статики |
| `switch` | Переключение `current` и shared `.venv` symlink | При ручном переключении release |
| `services` | Reload systemd, enable/restart gunicorn, reload nginx | После изменения сервисов или ручного switch |
| `gunicorn` | Reload systemd, enable и restart gunicorn | После изменения gunicorn/runtime |
| `nginx` | Reload nginx service | После изменения nginx config |
| `cleanup` | Удаление предыдущих releases | После успешного деплоя или ручной очистки |

```bash
# Полный деплой
ansible-playbook ansible/deploy.yml --tags deploy

# Отдельные части деплоя
ansible-playbook ansible/deploy.yml --tags source
ansible-playbook ansible/deploy.yml --tags dependencies
ansible-playbook ansible/deploy.yml --tags migrations
ansible-playbook ansible/deploy.yml --tags static
ansible-playbook ansible/deploy.yml --tags switch
ansible-playbook ansible/deploy.yml --tags services
ansible-playbook ansible/deploy.yml --tags cleanup
```

Теги деплоя нужно использовать аккуратно. Например, `migrations` ожидает, что release уже создан, исходники скопированы и зависимости установлены. Тег `always` специально оставлен на задаче фиксации `release_path`, чтобы tagged-запуски вроде `--tags migrations` не падали из-за отсутствующей переменной. Для обычной повседневной работы безопаснее запускать полный `deploy`.

## Проверки

```bash
ansible-playbook ansible/site.yml --syntax-check
ansible-playbook ansible/deploy.yml --syntax-check

ansible-playbook ansible/site.yml --list-tags
ansible-playbook ansible/deploy.yml --list-tags

ansible-playbook ansible/site.yml --list-tasks
ansible-playbook ansible/deploy.yml --list-tasks
```

## Повседневный flow

Первичная настройка новой VM или сервера:

```bash
ansible-playbook ansible/site.yml
```

Деплой после изменения кода:

```bash
ansible-playbook ansible/deploy.yml
```

Если менялся только nginx template:

```bash
ansible-playbook ansible/site.yml --tags nginx
```

Если менялись только sudoers или ключи:

```bash
ansible-playbook ansible/site.yml --tags sudoers,ssh
```

## Интеграция с внешним скриптом

Скрипт-обертка, который будет читать ввод пользователя, должен в итоге подготовить значения переменных и вызвать эти точки входа:

```bash
ansible-playbook ansible/site.yml
ansible-playbook ansible/deploy.yml
```

Минимальные параметры, которые скрипт должен уметь менять:

- `project_name`;
- `project_domain`;
- `project_ip`;
- `project_user`;
- `postgres_db`;
- `postgres_user`;
- `postgres_password`;
- `python_version`;
- SSH public key path.

На текущем этапе не нужно генерировать роли динамически. Достаточно подставлять переменные и запускать стабильные playbook’и.

## Боли и как их не усиливать

- Secrets пока лежат открыто. Для production нужен Ansible Vault или внешний secret storage.
- `group_vars/all/` применяется ко всем хостам. Для нескольких окружений нужно разделить inventory groups.
- `deploy` удаляет старые releases. Для production лучше хранить несколько последних и добавить rollback.
- `postgresql` использует прямые команды `createuser/createdb`. Это простой вариант для старта; позже можно заменить на специализированные модули, если будет нужна строгая идемпотентность.
- `site.yml` не должен запускаться на production без проверки inventory и `--limit`.
- Docker и frontend не добавлены специально, чтобы не смешивать две отдельные архитектуры.

## Что осталось следующим этапом

- Обсудить формат переменных, которые будет отдавать wrapper.
- Решить, как будет выглядеть template project для новых backend-проектов.
- Перенести secrets в Vault.
- Разделить inventory на `local`, `staging`, `production`.
- Добавить хранение N последних releases и rollback.
- Добавить health-check после деплоя.
