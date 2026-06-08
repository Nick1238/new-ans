# Учебный журнал: Vagrant, Ansible и деплой Django

Этот файл фиксирует текущее состояние учебного проекта, рассмотренные темы, результаты экспериментов и следующие изменения.

## Прогресс обучения

| № | Тема | Статус | Артефакты | Следующий шаг |
| --- | --- | --- | --- | --- |
| 1 | Архитектура Ansible и `hosts` | Рассмотрено минимально | Две VM, группы `local`, `secondary`, `lab`, `ansible/learning/hosts-overview.yml` | `group_vars`, `host_vars`, patterns |
| 2 | Элементы playbook | Рассмотрено минимально | `ansible/learning/playbook-elements.yml` | Применить handlers и tags в основных playbook |
| 3 | TLS-сертификаты: файлы и Let's Encrypt | Рассмотрено минимально | `tls-files.yml`, `tls-letsencrypt.yml` | Перенести схему на публичное окружение |
| 4 | Аутентификация в nginx | Рассмотрено минимально | `ansible/learning/nginx-auth.yml` | Попробовать внешний auth service |
| 5 | Inventory для нескольких окружений | Запланировано | — | Разделить local/testing/production |
| 6 | Приоритет переменных | Запланировано | — | Сравнить `group_vars`, `host_vars`, `-e` |
| 7 | Handlers и tags | Затронуто минимально | Учебный handler и tags | Упростить restart/reload сервисов |
| 8 | Roles | Применено в рабочем Ansible | `ansible/roles/*`, `ANSIBLE-ROLES.md` | Выделить defaults/meta при переносе в шаблон |
| 9 | Ansible Vault | Запланировано | — | Убрать пароли из открытого YAML |
| 10 | Идемпотентность и check mode | Затронуто минимально | Повторный запуск и `--check --diff` | Проверить основные playbook |

## Текущее состояние системы

### Общая схема

```text
macOS host
  |
  | Vagrant + VirtualBox
  +--> primary Ubuntu 24.04 VM: 192.168.33.10
  |      |
  |      | nginx :80
  |      v
  |    unix socket /var/www/newans/ss/current/newans.sock
  |      |
  |      | gunicorn.service
  |      v
  |    Django application -> PostgreSQL
  |
  +--> secondary Ubuntu 24.04 VM: 192.168.33.11
         |
         +--> учебные Ansible-эксперименты
```

Порт `80` виртуальной машины проброшен на `127.0.0.1:8088` хостовой машины.

### Vagrant

Файл: `Vagrantfile`.

Текущее назначение:

- создает VM из box `bento/ubuntu-24.04`;
- сохраняет основную VM под именем `default`;
- создает вторую VM под именем `secondary`;
- основной VM назначает `192.168.33.10`, `4096 MB`, `2 CPU`;
- второй VM назначает `192.168.33.11`, `2048 MB`, `1 CPU`;
- пробрасывает HTTP основной VM на `127.0.0.1:8088`;
- пробрасывает HTTP второй VM на `127.0.0.1:8089`;
- пробрасывает HTTPS второй VM на `127.0.0.1:8449`;
- добавляет локальный `~/.ssh/id_ed25519.pub` пользователю `vagrant` обеих VM.

Vagrant отвечает только за создание VM и первичный SSH-доступ. Подготовка программ и приложения выполняется через Ansible.

Основные команды multi-machine конфигурации:

```bash
vagrant up default
vagrant up secondary
vagrant status
```

Команда `vagrant up` без имени поднимает обе VM.

### Ansible

Основные файлы:

| Файл | Назначение |
| --- | --- |
| `ansible.cfg` | Указывает inventory для запуска из корня проекта |
| `ansible/inventory.ini` | Описывает хосты и параметры SSH-подключения |
| `ansible/group_vars/all/*.yml` | Общие переменные, разделенные по зонам ответственности |
| `ansible/site.yml` | Первичная подготовка сервера |
| `ansible/deploy.yml` | Деплой новой версии Django-приложения |
| `ansible/roles/*` | Роли подготовки сервера и деплоя |
| `ANSIBLE-ROLES.md` | Отдельная документация по рабочей структуре ролей |

`site.yml` подключается как `vagrant`, использует `become: true` и вызывает роли:

- `base`;
- `users`;
- `app_layout`;
- `python_runtime`;
- `postgresql`;
- `gunicorn`;
- `nginx`.

`deploy.yml` подключается как проектный пользователь `newans` и вызывает роль `deploy`, которая:

- создает release;
- копирует исходники;
- устанавливает Python, Poetry и зависимости;
- запускает миграции и сбор статики;
- переключает symlink `current`;
- перезапускает gunicorn и перезагружает nginx;
- удаляет предыдущие releases.

### Пользователи

| Пользователь | Назначение |
| --- | --- |
| `vagrant` | Первичное подключение Ansible к новой VM |
| `r2d2` | Администратор с полным `NOPASSWD sudo` |
| `newans` | Пользователь проекта и пользователь деплоя |
| `postgres` | Системный пользователь PostgreSQL |
| `www-data` | Рабочий пользователь nginx |

### Nginx и gunicorn

Nginx принимает HTTP-запросы на порту `80`.

- `/static/` отдается из текущего release;
- `/uploads/` отдается из shared-директории;
- остальные запросы проксируются в unix-socket gunicorn.

Gunicorn запускается через `gunicorn.service` от пользователя `newans`.

### Текущие ограничения и будущие изменения

- Перенести пароли из `group_vars/all/users.yml` и `group_vars/all/database.yml` в Ansible Vault.
- При переносе в шаблон проекта добавить defaults/meta для ролей.
- Разделить inventory на `local`, `testing`, `production`.
- Добавить handlers для контролируемого restart/reload сервисов.
- Добавить tags для частичного запуска playbook’ов.
- Добавить health-check после деплоя и возможность rollback.
- Перестать удалять все предыдущие releases, хранить несколько последних.
- Добавить `ansible-lint`.
- Проверить отключение SSH-доступа по паролю после учебного этапа.

## Тема 1. Архитектура Ansible и `hosts`

### Базовая модель

Ansible работает по следующей цепочке:

```text
ansible.cfg
  -> inventory
  -> host pattern из hosts:
  -> variables
  -> play
  -> tasks
  -> modules
  -> handlers
```

### Inventory

Inventory описывает управляемые хосты и объединяет их в группы.

Текущий `ansible/inventory.ini`:

```ini
[local]
192.168.33.10 ansible_user=vagrant ansible_python_interpreter=/usr/bin/python3 ansible_ssh_private_key_file=.../private_key

[secondary]
192.168.33.11 ansible_user=vagrant ansible_python_interpreter=/usr/bin/python3 ansible_ssh_private_key_file=.../private_key

[lab:children]
local
secondary
```

Здесь:

- `local` — имя группы;
- `192.168.33.10` — inventory hostname и private IP виртуальной машины;
- `ansible_user=vagrant` — SSH-пользователь по умолчанию;
- `ansible_python_interpreter=/usr/bin/python3` — фиксированный Python для выполнения модулей Ansible;
- `ansible_ssh_private_key_file` — приватный ключ для подключения.
- `secondary` — группа второй учебной VM;
- `lab` — родительская группа, объединяющая `local` и `secondary`.

Структура inventory:

```text
all
└── lab
    ├── local
    │   └── 192.168.33.10
    └── secondary
        └── 192.168.33.11
```

### Что означает `hosts`

`hosts` в playbook — это pattern, выбирающий хосты из inventory.

Примеры:

```yaml
hosts: local
```

Запустить play только для группы `local`.

```yaml
hosts: all
```

Запустить play для всех inventory-хостов.

```yaml
hosts: local:&web
```

Запустить play для хостов, которые одновременно входят в группы `local` и `web`.

```yaml
hosts: all:!production
```

Запустить play для всех хостов, кроме группы `production`.

Теперь patterns выбирают разные наборы:

| Pattern | Выбранные VM |
| --- | --- |
| `hosts: local` | Только `192.168.33.10` |
| `hosts: secondary` | Только `192.168.33.11` |
| `hosts: lab` | Обе VM |
| `hosts: all` | Обе VM |
| `hosts: lab:&secondary` | Только `192.168.33.11` |
| `hosts: lab:!secondary` | Только `192.168.33.10` |

Это важно для текущего проекта: `site.yml` и `deploy.yml` содержат `hosts: local`, поэтому случайно не изменяют учебную secondary VM.

### Play, task и module

Play связывает выбранные хосты с набором задач:

```yaml
- name: Prepare server
  hosts: local
  become: true

  tasks:
    - name: Install nginx
      ansible.builtin.apt:
        name: nginx
        state: present
```

Здесь:

- play — весь блок начиная с `- name: Prepare server`;
- `hosts: local` — целевые хосты;
- `become: true` — выполнять задачи с повышением прав;
- task — задача `Install nginx`;
- module — `ansible.builtin.apt`.

### Переменные хоста и группы

Каталог `ansible/group_vars/all/` автоматически применяется ко всем хостам. Файлы внутри каталога читаются как один набор переменных группы `all`.

В задаче переменные используются через Jinja:

```yaml
path: "/home/{{ project_user }}/.ssh"
```

Полезные встроенные переменные:

| Переменная | Значение |
| --- | --- |
| `inventory_hostname` | Имя текущего хоста из inventory |
| `group_names` | Группы текущего хоста |
| `groups["all"]` | Все inventory-хосты |
| `hostvars` | Переменные всех inventory-хостов |
| `ansible_facts` | Факты, собранные с удаленной машины |

### SSH-пользователь и `remote_user`

В inventory задан пользователь по умолчанию:

```ini
ansible_user=vagrant
```

Поэтому `site.yml` подключается как `vagrant`.

В `deploy.yml` пользователь переопределяется:

```yaml
remote_user: "{{ project_user }}"

vars:
  ansible_user: "{{ project_user }}"
```

Таким образом подготовка новой машины выполняется через `vagrant`, а дальнейший деплой — через пользователя проекта.

### Минимальные эксперименты

Добавлен read-only playbook:

```text
ansible/learning/hosts-overview.yml
```

Он показывает:

- какой хост выбрал pattern `local`;
- какой хост выбрал pattern `secondary`;
- какие хосты выбрала родительская группа `lab`;
- в какие группы входит хост;
- какие хосты содержит группа `all`;
- как наследуются переменные из `group_vars/all/`;
- что pattern `all` выбирает обе VM.

Команды для экспериментов:

```bash
# Показать структуру inventory без подключения к VM
ansible-inventory --graph

# Показать хосты, выбранные playbook'ом
ansible-playbook ansible/learning/hosts-overview.yml --list-hosts

# Запустить безопасный read-only playbook
ansible-playbook ansible/learning/hosts-overview.yml

# Выбрать только группу local
ansible-playbook ansible/learning/hosts-overview.yml --limit local

# Выбрать только secondary внутри play с hosts: lab или hosts: all
ansible-playbook ansible/learning/hosts-overview.yml --limit secondary

# Проверить доступность группы через ad-hoc module
ansible local -m ansible.builtin.ping
ansible secondary -m ansible.builtin.ping
ansible lab -m ansible.builtin.ping
```

Запуск второй VM:

```bash
vagrant up secondary
vagrant status
```

Запуск только основной или только второй VM:

```bash
vagrant up default
vagrant up secondary
```

Остановить только вторую VM:

```bash
vagrant halt secondary
```

Фактический результат эксперимента от `2026-06-05`:

```text
vagrant status
default    running
secondary  running

ansible secondary -m ansible.builtin.ping
192.168.33.11 | SUCCESS => ping: pong

ansible lab -m ansible.builtin.ping
192.168.33.10 | SUCCESS => ping: pong
192.168.33.11 | SUCCESS => ping: pong
```

Проверка patterns:

```text
lab:&secondary -> 192.168.33.11
lab:!secondary -> 192.168.33.10
```

Проверка основных playbook’ов через `--list-hosts`:

```text
ansible/site.yml   -> 192.168.33.10
ansible/deploy.yml -> 192.168.33.10
```

Вторая VM не получает подготовку сервера и деплой приложения, пока в этих playbook’ах указано `hosts: local`.

Важно: каталог `group_vars/all/` доступен обеим VM, потому что обе входят во встроенную группу `all`. Для переменных, которые должны относиться только к основной VM, следующим шагом стоит создать `group_vars/local/` или `group_vars/local.yml`.

Ad-hoc проверка реального SSH-подключения:

```bash
ansible local -m ansible.builtin.ping
```

На момент эксперимента завершилась ошибкой:

```text
Connection timed out during banner exchange
192.168.33.10 | UNREACHABLE
```

Диагностика через `vagrant status` показала:

```text
default saved (virtualbox)
```

То есть VM была сохранена и не принимала SSH-соединения. Для возобновления VM необходимо выполнить `vagrant up`.

Это также показывает важное различие: задачи `debug` выполняются на Ansible controller и могут успешно показать inventory/variables даже без рабочего SSH-соединения. Для проверки реальной управляемости удаленного хоста нужен модуль вроде `ansible.builtin.ping`.

После `vagrant up`:

```text
default running (virtualbox)
192.168.33.10 | SUCCESS
ping: pong
```

Для диагностики SSH-доступности:

```bash
vagrant status
vagrant ssh
ansible local -m ansible.builtin.ping
```

### Что важно понять по итогам темы

- Inventory отвечает на вопрос: «какими машинами управляет Ansible?».
- `hosts` отвечает на вопрос: «на каких из этих машин выполнить конкретный play?».
- Один playbook может содержать несколько plays с разными `hosts`.
- Один хост может состоять сразу в нескольких группах.
- Переменные можно назначать всем хостам, группе или конкретному хосту.
- `--limit` дополнительно сужает набор хостов при запуске.

### Следующие небольшие эксперименты

- Переименовать учебные группы в функциональные `web` и `database`.
- Создать `group_vars/web.yml` и посмотреть приоритет переменных.
- Попробовать `serial`, чтобы выполнять play по хостам партиями.
- Попробовать `tags`, `handlers` и `roles`.

## Тема 2. Элементы playbook overview

### Структура playbook

Playbook — YAML-список из одного или нескольких plays. Каждый play выбирает хосты и описывает, что Ansible должен на них выполнить.

```text
playbook
└── play
    ├── hosts, vars, gather_facts, become
    ├── pre_tasks
    ├── tasks
    │   └── task -> module
    ├── handlers
    └── post_tasks
```

Основные элементы:

| Элемент | Назначение |
| --- | --- |
| `name` | Человекочитаемое имя play или task |
| `hosts` | Inventory pattern с целевыми хостами |
| `gather_facts` | Собрать системные факты хоста перед задачами |
| `vars` | Переменные текущего play |
| `become` | Повысить права выполнения |
| `pre_tasks` | Задачи перед основными `tasks` |
| `tasks` | Основной последовательный список задач |
| module | Действие задачи, например `ansible.builtin.copy` |
| `loop` | Повторить задачу для элементов списка |
| `register` | Сохранить результат задачи в переменную |
| `when` | Выполнить задачу только при истинном условии |
| `changed_when` | Явно определить, считается ли задача изменившей хост |
| `check_mode` | Явно разрешить или запретить выполнение задачи в check mode |
| `block` | Сгруппировать несколько задач |
| `rescue` | Выполнить задачи после ошибки внутри `block` |
| `always` | Выполнить задачи независимо от результата `block` |
| `notify` | Уведомить handler при состоянии `changed` |
| `handlers` | Отложенные задачи, запускаемые после уведомления |
| `post_tasks` | Задачи после основных задач и handlers |
| `tags` | Выбирать или исключать части playbook при запуске |

Обычный порядок выполнения:

```text
gather facts -> pre_tasks -> tasks -> notified handlers -> post_tasks
```

### Учебный playbook

Файл `ansible/learning/playbook-elements.yml` запускается только на группе `secondary` и создает учебные файлы в `/tmp/ansible-playbook-elements`.

Он минимально демонстрирует:

- play, `hosts`, `vars` и собранные `ansible_facts`;
- `pre_tasks`, обычные `tasks`, handler и `post_tasks`;
- модули `file`, `copy`, `command`, `debug` и `assert`;
- цикл `loop`;
- сохранение результата через `register`;
- условия `when`;
- корректировку результата через `changed_when: false`;
- выполнение безопасной read-only команды в check mode через `check_mode: false`;
- группировку и обработку ошибок через `block`, `rescue`, `always`;
- выбор задач через `tags`;
- уведомление handler через `notify`.

### Результаты задач

В recap и выводе задач встречаются основные состояния:

| Состояние | Значение |
| --- | --- |
| `ok` | Задача успешна и ничего не изменила |
| `changed` | Задача успешна и изменила состояние хоста |
| `skipped` | Условие или выбранные tags исключили задачу |
| `failed` | Задача завершилась ошибкой |
| `unreachable` | Ansible не смог подключиться к хосту |
| `rescued` | Ошибка внутри `block` была обработана секцией `rescue` |

### Минимальные эксперименты

```bash
# Проверить YAML и структуру без выполнения
ansible-playbook ansible/learning/playbook-elements.yml --syntax-check
ansible-playbook ansible/learning/playbook-elements.yml --list-tasks
ansible-playbook ansible/learning/playbook-elements.yml --list-tags

# Первый запуск создаст каталог и файлы, затем вызовет handler
ansible-playbook ansible/learning/playbook-elements.yml

# Повторный запуск не изменит файлы и не вызовет handler
ansible-playbook ansible/learning/playbook-elements.yml

# Выполнить только задачи с отдельными tags
ansible-playbook ansible/learning/playbook-elements.yml --tags inspect
ansible-playbook ansible/learning/playbook-elements.yml --tags facts

# Безопасно вызвать ошибку внутри block и увидеть rescue/always
ansible-playbook ansible/learning/playbook-elements.yml --tags flow -e force_lesson_failure=true

# Предварительно показать предполагаемые изменения
ansible-playbook ansible/learning/playbook-elements.yml --check --diff
```

Специальный tag `always` у `pre_tasks` и `post_tasks` означает, что они выполняются даже при запуске с `--tags inspect` или `--tags flow`.

Фактический результат эксперимента от `2026-06-05`:

```text
первый полный запуск:    changed=2, handler выполнен
повторный полный запуск: changed=0, handler не выполнен
управляемая ошибка:      rescued=1, failed=0
check mode:              changed=0
```

### Что важно понять по итогам темы

- Play выбирает хосты, а task вызывает один module.
- Tasks внутри секции выполняются последовательно сверху вниз.
- Результат task можно сохранить через `register` и использовать в следующих задачах.
- `when` управляет выполнением, а `changed_when` — отображением изменения состояния.
- Handler выполняется только после `notify` от задачи со статусом `changed`.
- Tags меняют набор запускаемых задач, но не структуру playbook.
- Повторный запуск идемпотентного playbook обычно должен давать преимущественно `ok`, а не `changed`.

## Тема 3. TLS-сертификаты из файлов и через Let's Encrypt

### Что подключает nginx

Для HTTPS nginx нужны как минимум два файла:

| Файл | Содержание | Доступ |
| --- | --- | --- |
| certificate/fullchain | Публичный сертификат сайта и обычно цепочка промежуточных сертификатов | Можно читать публично |
| private key | Секретный ключ, соответствующий сертификату | Только `root`, обычно mode `0600` |

Минимальная конфигурация nginx:

```nginx
server {
    listen 443 ssl;
    server_name example.com;

    ssl_certificate /etc/nginx/tls/fullchain.pem;
    ssl_certificate_key /etc/nginx/tls/private-key.pem;
}
```

Private key нельзя коммитить в Git. Для рабочего окружения его передают через защищенное хранилище, CI secrets или зашифрованный Ansible Vault.

### Сценарий 1: сертификат предоставлен файлами

Учебный playbook `ansible/learning/tls-files.yml`:

- по умолчанию создает временный self-signed сертификат на Ansible controller;
- копирует сертификат и private key на `secondary`;
- выставляет ключу mode `0600`;
- кладет HTTPS-конфигурацию nginx;
- сначала проверяет `nginx -t`, затем reload nginx;
- перенаправляет HTTP на HTTPS.

Self-signed сертификат нужен только для локального эксперимента. Браузер не доверяет ему, потому что он не подписан доверенным центром сертификации.

После изменения forwarded ports применить конфигурацию Vagrant и выполнить playbook:

```bash
vagrant reload secondary
ansible-playbook ansible/learning/tls-files.yml

curl -k https://127.0.0.1:8449/
curl -k https://192.168.33.11/
```

Опция `curl -k` отключает проверку доверия только для self-signed учебного сертификата. Для рабочего сертификата её использовать нельзя.

Чтобы скопировать реальные предоставленные файлы вместо генерации учебных:

```bash
ansible-playbook ansible/learning/tls-files.yml \
  -e tls_generate_example=false \
  -e tls_certificate_source=/secure/path/fullchain.pem \
  -e tls_private_key_source=/secure/path/private-key.pem
```

В этом варианте Ansible controller должен иметь доступ к исходным файлам, а private key не должен находиться внутри Git-репозитория.

### Сценарий 2: сертификат через Let's Encrypt

Let's Encrypt проверяет контроль над доменом через ACME challenge:

- `HTTP-01` размещает проверочный файл на HTTP-сервере и выполняется через публичный порт `80`;
- `DNS-01` создает TXT-запись `_acme-challenge.<domain>` и подходит в том числе для wildcard-сертификатов;
- для автоматизации `DNS-01` DNS-провайдер должен предоставлять API.

Локальная VM `192.168.33.11` и имя `new-ans-secondary.local` не доступны проверяющим серверам Let's Encrypt. Поэтому реальный сертификат Let's Encrypt для текущего локального стенда получить нельзя.

Учебный шаблон `ansible/learning/tls-letsencrypt.yml` предназначен для отдельного публичного inventory-хоста. Он:

- проверяет наличие домена и email;
- устанавливает `certbot` и nginx plugin;
- запрашивает сертификат через `certbot --nginx`;
- включает HTTPS redirect;
- запускает `certbot.timer` для автоматического renewal;
- опционально запускает `certbot renew --dry-run`.

Этот минимальный вариант использует `certbot --nginx`, поэтому Certbot самостоятельно изменяет nginx-конфигурацию. Если тот же файл полностью управляется Ansible template, следующий запуск Ansible может перезаписать изменения Certbot. В production нужно выбрать один подход:

- разрешить Certbot управлять TLS-частью nginx-конфига;
- использовать `certbot certonly`, а пути к выданным сертификатам полностью описывать в Ansible template.

Пример запуска для публичной inventory-группы `letsencrypt`:

```bash
ansible-playbook ansible/learning/tls-letsencrypt.yml \
  -e letsencrypt_domain=example.com \
  -e letsencrypt_email=ops@example.com
```

Проверка renewal:

```bash
ansible-playbook ansible/learning/tls-letsencrypt.yml \
  -e letsencrypt_domain=example.com \
  -e letsencrypt_email=ops@example.com \
  -e letsencrypt_test_renewal=true
```

Перед запуском необходимы:

- публичная DNS-запись домена указывает на сервер;
- входящий TCP-порт `80` доступен из интернета для HTTP-01;
- nginx уже корректно отвечает для этого домена;
- в inventory существует группа `letsencrypt` или передан `-e letsencrypt_hosts=<group>`.

Фактический результат файлового эксперимента от `2026-06-05`:

```text
https://127.0.0.1:8449/ -> HTTP 200
http://192.168.33.11/    -> HTTP 301, Location: https://192.168.33.11/
certificate mode         -> 0644 root:root
private key mode         -> 0600 root:root
повторный запуск         -> changed=0
```

Let’s Encrypt playbook прошел `--syntax-check`, но запрос сертификата намеренно не выполнялся: текущая VM не является публичным сервером.

### Проверки и диагностика

```bash
# Проверить конфигурацию nginx
ansible secondary -b -m ansible.builtin.command -a "nginx -t"

# Посмотреть сертификат, который отдает сервер
openssl s_client -connect 192.168.33.11:443 -servername new-ans-secondary.local

# Проверить учебный сертификат на Ansible controller
openssl x509 -in /tmp/ansible-learning-tls/certificate.pem -noout -subject -issuer -dates

# Проверить установленный сертификат на secondary через Ansible
ansible secondary -b -m ansible.builtin.command \
  -a "openssl x509 -in /etc/nginx/tls/learning-certificate.pem -noout -subject -issuer -dates"

# Проверить сертификат Let's Encrypt непосредственно на публичном сервере
sudo openssl x509 -in /etc/letsencrypt/live/example.com/fullchain.pem \
  -noout -subject -issuer -dates

# Для публичного сервера проверить renewal Certbot
sudo certbot renew --dry-run
```

Пути `/path/to/fullchain.pem` или `/etc/letsencrypt/live/example.com/fullchain.pem` являются примерами. Для Let's Encrypt `example.com` нужно заменить реальным доменом. В текущем учебном файловом сценарии реальные пути указаны в первых двух командах.

### Что важно понять по итогам темы

- Сертификат можно получить отдельно и безопасно скопировать на сервер либо автоматически выпустить через ACME-клиент.
- Публичный сертификат и private key выполняют разные задачи; утечка private key требует замены сертификата.
- После изменения TLS-файлов или nginx-конфига нужно выполнить `nginx -t` до reload.
- Self-signed сертификат шифрует трафик, но не подтверждает доверенную идентичность сервера.
- Автоматическая выдача сертификата бесполезна без автоматического renewal и контроля его успешности.

Официальные материалы:

- [Let's Encrypt: Challenge Types](https://letsencrypt.org/docs/challenge-types/)
- [Certbot instructions](https://certbot.eff.org/instructions)

## Тема 4. Аутентификация в nginx

### Аутентификация и авторизация

- Аутентификация отвечает на вопрос: «кто выполняет запрос?».
- Авторизация отвечает на вопрос: «разрешено ли этому пользователю обращаться к ресурсу?».

Nginx может сам выполнять простую проверку либо делегировать ее другому сервису.

| Механизм | Как работает | Типичное применение |
| --- | --- | --- |
| HTTP Basic Auth | Проверяет логин и пароль по локальному htpasswd-файлу | Временное закрытие стенда, внутренняя документация |
| `auth_request` | Выполняет внутренний subrequest к auth-сервису и разрешает запрос при ответе `2xx` | SSO, OAuth2 proxy, централизованная авторизация |
| mTLS | Проверяет клиентский сертификат во время TLS handshake | Доступ сервис-сервис, закрытые API |
| Ограничение по IP | Разрешает или запрещает сети через `allow`/`deny` | Дополнительное сетевое ограничение |

### Как работает HTTP Basic Auth

```text
client -> GET /private/ without credentials
nginx  -> 401 Unauthorized + WWW-Authenticate: Basic realm="..."
client -> повторяет запрос с Authorization: Basic base64(user:password)
nginx  -> сравнивает пароль с hash из htpasswd-файла
nginx  -> отдает ресурс или снова отвечает 401
```

Base64 не является шифрованием. Basic Auth необходимо использовать только поверх HTTPS, иначе credentials можно перехватить.

Минимальная конфигурация:

```nginx
location /private/ {
    auth_basic "Restricted area";
    auth_basic_user_file /etc/nginx/auth/learning.htpasswd;
}
```

`auth_basic` можно задать на уровнях `http`, `server`, `location` и `limit_except`. Значение директивы используется как `realm`, который клиент показывает пользователю.

### Практический сценарий

Playbook `ansible/learning/nginx-auth.yml` настраивает Basic Auth на `secondary`:

- устанавливает утилиту `htpasswd`;
- создает защищенный password-файл `/etc/nginx/auth/learning.htpasswd`;
- хранит в нем bcrypt hash, а не открытый пароль;
- ограничивает чтение файла пользователями `root` и группой `www-data`;
- добавляет защищенный URL `/private/`;
- скрывает команды с паролем из вывода Ansible через `no_log`;
- проверяет `nginx -t` перед reload.

Перед первым запуском нужно применить TLS-playbook, потому что Basic Auth должен использоваться через HTTPS:

```bash
ansible-playbook ansible/learning/tls-files.yml
ansible-playbook ansible/learning/nginx-auth.yml
```

Учебные credentials по умолчанию:

```text
username: student
password: learning-temp-password
```

Пароль временный и открыт только для учебного стенда. В рабочем окружении его нужно передавать через Ansible Vault или secret storage, а не хранить в playbook.

### Проверка

```bash
# Публичная страница остается доступной
curl -k -i https://127.0.0.1:8449/

# Без credentials защищенная страница отвечает 401
curl -k -i https://127.0.0.1:8449/private/

# curl запросит пароль интерактивно
curl -k -u student https://127.0.0.1:8449/private/

# Проверить headers без передачи credentials
curl -k -I https://127.0.0.1:8449/private/
```

Ожидаемые признаки Basic Auth:

```text
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Basic realm="Restricted learning area"
```

Для смены credentials:

```bash
ansible-playbook ansible/learning/nginx-auth.yml \
  -e nginx_auth_user=student \
  -e nginx_auth_password=new-temporary-password
```

Playbook сначала проверяет текущие credentials и изменяет htpasswd-файл только при несовпадении. Reload nginx при смене пароля не требуется: nginx читает файл во время обработки запроса.

Фактический результат эксперимента от `2026-06-05`:

```text
GET /                         -> 200 OK
GET /private/                 -> 401 Unauthorized
GET /private/ + wrong password -> 401 Unauthorized
GET /private/ + valid password -> 200 OK
WWW-Authenticate              -> Basic realm="Restricted learning area"
/etc/nginx/auth               -> 0750 root:www-data
learning.htpasswd             -> 0640 root:www-data
повторный запуск playbook     -> changed=0
```

### Внешняя авторизация через `auth_request`

Для полноценного login flow, SSO или OAuth nginx обычно делегирует решение отдельному auth-сервису:

```nginx
location /private/ {
    auth_request /auth;
    proxy_pass http://application;
}

location = /auth {
    internal;
    proxy_pass http://auth-service/verify;
    proxy_pass_request_body off;
    proxy_set_header X-Original-URI $request_uri;
}
```

Если auth subrequest отвечает `2xx`, основной запрос разрешается. Ответ `401` или `403` запрещает доступ. Nginx в этой схеме не хранит пользовательские сессии и не реализует форму входа самостоятельно.

### Что важно понять по итогам темы

- Basic Auth прост, но подходит только для ограниченных сценариев и только поверх HTTPS.
- Password-файл содержит hash пароля, но сам файл все равно нужно защищать правами доступа.
- `401 Unauthorized` означает необходимость аутентификации; `403 Forbidden` означает, что доступ запрещен.
- `auth_request` позволяет вынести сложную аутентификацию и авторизацию в отдельный сервис.
- mTLS аутентифицирует клиента сертификатом до обработки обычного HTTP-запроса.

Официальные материалы:

- [nginx: HTTP Basic Authentication](https://nginx.org/en/docs/http/ngx_http_auth_basic_module.html)
- [nginx: auth_request](https://nginx.org/en/docs/http/ngx_http_auth_request_module.html)
- [nginx: client certificate verification](https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_verify_client)
