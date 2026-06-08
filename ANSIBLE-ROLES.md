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

| Role | Ответственность |
| --- | --- |
| `base` | Установка системных пакетов |
| `users` | Пользователь проекта, `r2d2`, sudoers, SSH keys |
| `app_layout` | `/var/www/<project>/ss`, `releases`, `shared`, `.env`, `current` |
| `python_runtime` | Установка и shell-настройка `pyenv` |
| `postgresql` | Запуск PostgreSQL, роль БД, пароль, база |
| `gunicorn` | Systemd unit для gunicorn |
| `nginx` | Nginx site config, enable site, disable default, reload через handler |
| `deploy` | Release, rsync исходников, зависимости, миграции, статика, switch, restart services, cleanup |

Роли оставлены достаточно крупными. Например, деплой не разбит на 6 отдельных ролей, потому что это усложнило бы повседневный запуск без реальной пользы на текущем этапе.

## Переменные

Переменные больше не лежат одним большим файлом. Вместо `group_vars/all.yml` используется каталог `group_vars/all/`.

| Файл | Что содержит |
| --- | --- |
| `project.yml` | Имя проекта, домен, IP |
| `users.yml` | Пользователи, временные пароли, путь к SSH public key |
| `database.yml` | PostgreSQL DB/user/password |
| `paths.yml` | `deploy_root`, `releases`, `current`, `shared` |
| `runtime.yml` | Python/pyenv |
| `services.yml` | Gunicorn socket/workers/timeout |
| `packages.yml` | Системные пакеты |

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

Теги деплоя нужно использовать аккуратно. Например, `migrations` ожидает, что release уже создан, исходники скопированы и зависимости установлены. Для обычной повседневной работы безопаснее запускать полный `deploy`.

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

- Обсудить с Габром формат переменных, которые будет отдавать wrapper.
- Решить, как будет выглядеть template project для новых backend-проектов.
- Перенести secrets в Vault.
- Разделить inventory на `local`, `staging`, `production`.
- Добавить хранение N последних releases и rollback.
- Добавить health-check после деплоя.
