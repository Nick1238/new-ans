# Локальный сервер на Vagrant + Ansible

Сценарий упрощен под текущий этап: без контейнерного рантайма и без отдельных подготовительных проверок. Ansible делает только прямую подготовку сервера и деплой приложения.

Структура Ansible вынесена в роли и описана отдельно: [Ansible roles](ANSIBLE-ROLES.md).

## 1. Поднять VM

```bash
vagrant up default
```

VM доступна по `192.168.33.10`, HTTP проброшен на `127.0.0.1:8088`.

Для учебных экспериментов также описана вторая VM:

```bash
vagrant up secondary
ansible secondary -m ansible.builtin.ping
```

Она доступна по `192.168.33.11` и входит только в inventory-группы `secondary` и `lab`. Основные `site.yml` и `deploy.yml` используют `hosts: local`, поэтому вторую VM не изменяют.

После выполнения учебного TLS-playbook HTTPS второй VM доступен по `https://127.0.0.1:8449`.

Команда `vagrant up` без имени в multi-machine конфигурации поднимает обе VM.

## 2. Подготовить сервер

```bash
ansible-playbook ansible/site.yml
```

`site.yml` делает:

- устанавливает `nginx`, `postgresql` и системные пакеты;
- создает пользователя проекта `newans`;
- создает guru-пользователя `r2d2`;
- добавляет `r2d2` в sudo-группу;
- создает `/etc/sudoers.d/newans`;
- добавляет локальный `~/.ssh/id_ed25519.pub` в `authorized_keys` обоих пользователей;
- создает `/var/www/newans/ss/releases/0`;
- создает `/var/www/newans/ss/shared`;
- создает symlink `/var/www/newans/ss/current -> releases/0`;
- копирует `.env` в `shared/config/.env`;
- ставит `pyenv`;
- создает PostgreSQL роль и базу;
- кладет `gunicorn.service`;
- кладет nginx site config.

Временные пароли лежат в `ansible/group_vars/all/users.yml`:

```yaml
project_user_password: "newans-temp-password"
guru_user_password: "r2d2-temp-password"
```

Основные переменные разделены по файлам в `ansible/group_vars/all/`.

## 3. Деплой приложения

```bash
ansible-playbook ansible/deploy.yml
```

`deploy.yml` подключается уже под пользователем проекта и делает:

- создает новый release;
- копирует исходники;
- создает symlink на `.env`, `uploads`, `logs`;
- ставит Python через `pyenv`;
- ставит Poetry;
- устанавливает зависимости;
- запускает миграции;
- собирает статику;
- переключает `current`;
- обновляет symlink `shared/.venv`;
- запускает или перезапускает Django-приложение через `gunicorn.service`.

## 4. Проверка

```bash
curl -I http://127.0.0.1:8088
ansible local -m command -a "systemctl is-active nginx"
ansible local -m command -a "systemctl is-active postgresql"
ansible local -m command -a "systemctl is-active gunicorn"
```

Логи gunicorn:

```bash
ansible local -b -m command -a "journalctl -u gunicorn.service -n 100 --no-pager"
```

## 5. Повторный запуск

Если менялась подготовка сервера:

```bash
ansible-playbook ansible/site.yml
```

Если менялся код приложения:

```bash
ansible-playbook ansible/deploy.yml
```
