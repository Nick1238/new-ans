# Локальный сервер на Vagrant + Ansible

Этот проект разворачивает локальный стенд в два этапа:

1. `ansible/site.yml` готовит виртуальную машину как сервер.
2. `ansible/deploy.yml` выкладывает в неё текущее Django-приложение.

Ниже описано:

- для чего нужен каждый файл в `ansible/`;
- для чего нужен файл в `nginx/`;
- зачем нужен корневой `ansible.cfg`;
- в каком порядке всё это реально используется.

## Общая схема

Полный цикл выглядит так:

```bash
vagrant up
ansible-playbook ansible/site.yml
ansible-playbook ansible/deploy.yml
```

Смысл команд такой:

- `vagrant up` поднимает Ubuntu VM и создает SSH-доступ;
- `ansible/site.yml` превращает VM в подготовленный сервер;
- `ansible/deploy.yml` копирует код и запускает приложение.

## Какие файлы за что отвечают

### Корень проекта

#### `ansible.cfg`

Главный конфиг Ansible для запуска команд из корня проекта.

Что в нем сейчас:

- `inventory = ansible/inventory.ini`:
  говорит Ansible, где искать inventory по умолчанию;
- `host_key_checking = False`:
  отключает проверку SSH host key, чтобы локальная VM не мешала при пересоздании;
- `retry_files_enabled = False`:
  отключает создание `.retry` файлов.

Практический смысл:

- благодаря этому файлу можно запускать просто `ansible-playbook ansible/site.yml`;
- не нужно каждый раз писать `-i ansible/inventory.ini`.

### Каталог `ansible/`

#### `ansible/inventory.ini`

Inventory с описанием целевого хоста.

Что в нем важно:

- группа `local`;
- хост `192.168.33.10`;
- пользователь `ansible_user=vagrant`;
- приватный ключ из `.vagrant/machines/default/virtualbox/private_key`;
- SSH-параметры, отключающие strict host key checking.

Практический смысл:

- именно этот файл говорит Ansible, куда подключаться;
- он связывает playbook не с абстрактным сервером, а с конкретной Vagrant VM.

#### `ansible/group_vars/all.yml`

Общий набор переменных для всех playbook'ов и всех хостов из inventory.

Что здесь хранится:

- имя проекта: `project`, `project_name`;
- системный пользователь и группа: `project_user`, `project_group`;
- домен и IP: `project_domain`, `project_ip`;
- порт приложения: `app_port`;
- имя systemd-сервиса: `service_name`;
- параметры PostgreSQL: `postgres_db`, `postgres_user`, `postgres_password`;
- пути деплоя: `deploy_root`, `releases_path`, `current_path`, `shared_path`;
- пути для `.env`, логов, загрузок, статики;
- настройки `pyenv` и версия Python;
- список базовых пакетов;
- nginx cache directories.

Практический смысл:

- это центральный слой параметров;
- `site.yml`, `deploy.yml`, `templates/app.service.j2` и `nginx/new-ans.conf.j2` используют именно эти переменные;
- если меняются имя проекта, пути, порт или база, обычно правка начинается отсюда.

#### `ansible/site.yml`

Playbook первичной подготовки сервера.

Что делает:

- обновляет `apt` cache;
- ставит системные пакеты и `nginx`;
- добавляет Docker repository и ставит Docker;
- включает и запускает `docker`, `nginx`, `postgresql`;
- создает PostgreSQL-роль и базу;
- создает системного пользователя проекта;
- настраивает SSH-доступ этому пользователю;
- создает директории деплоя и shared-структуру;
- копирует локальный `.env` в shared-конфиг;
- ставит `pyenv`;
- добавляет инициализацию `pyenv` в `.bashrc`;
- рендерит systemd unit из шаблона `ansible/templates/app.service.j2`;
- рендерит nginx-конфиг из шаблона `nginx/new-ans.conf.j2`;
- включает сайт в `sites-enabled`;
- отключает дефолтный сайт nginx.

Практический смысл:

- это "подготовка сервера";
- без него `deploy.yml` не на что выкладывать, потому что не будет пользователя, каталогов, Python toolchain, nginx и systemd unit.

#### `ansible/deploy.yml`

Playbook выкладки приложения.

Что делает:

- создает директорию нового release;
- копирует код проекта в release через `rsync`;
- исключает `.git`, `.vagrant`, `.venv` и каталог `ansible`;
- пишет `.python-version`;
- делает symlink на shared `.env`, `uploads`, `logs`;
- ставит нужную версию Python через `pyenv`;
- ставит Poetry;
- привязывает Poetry к нужному Python;
- устанавливает зависимости;
- запускает `migrate`;
- запускает `collectstatic`;
- переключает `current` на новый release;
- перезапускает systemd-сервис приложения;
- удаляет старые release-директории.

Практический смысл:

- это уже не настройка сервера, а выкладка кода;
- этот playbook можно гонять повторно после изменений в приложении.

#### `ansible/templates/app.service.j2`

Jinja-шаблон systemd unit файла приложения.

Во что превращается:

- в `/etc/systemd/system/{{ service_name }}.service`.

Что задает:

- описание сервиса;
- зависимость от сети и PostgreSQL;
- пользователя, от которого запускается приложение;
- `WorkingDirectory={{ current_path }}`;
- `DJANGO_SETTINGS_MODULE=config.settings`;
- команду запуска:
  `{{ current_path }}/.venv/bin/python manage.py runserver 0.0.0.0:{{ app_port }}`;
- политику рестарта.

Практический смысл:

- именно этот файл определяет, как systemd запускает Django-приложение;
- он не исполняется сам по себе, а сначала рендерится задачей из `site.yml`.

#### `ansible/ansible.cfg`

Локальный конфиг Ansible для случая, когда запуск идет не из корня проекта, а из каталога `ansible/`.

Что в нем сейчас:

- `inventory = ./inventory.ini`;
- те же настройки `host_key_checking = False` и `retry_files_enabled = False`.

Практический смысл:

- дублирует идею корневого `ansible.cfg`, но с относительным путем, удобным внутри `ansible/`;
- полезен, если ты перейдешь в каталог `ansible` и запустишь, например:
  `ansible-playbook site.yml`.

Важно:

- при обычном запуске из корня используется именно корневой `ansible.cfg`;
- `ansible/ansible.cfg` в стандартном сценарии не обязателен, это запасной удобный вариант для другого `cwd`.

#### `ansible/ssh_config`

Отдельный SSH-конфиг для ручного подключения к Vagrant VM.

Что в нем зафиксировано:

- `Host default`;
- `HostName 127.0.0.1`;
- `Port 2222`;
- `User vagrant`;
- `IdentityFile .../.vagrant/machines/default/virtualbox/private_key`;
- отключение strict host key checking.

Практический смысл:

- этот файл удобен для ручного SSH-подключения;
- например, его можно использовать так:

```bash
ssh -F ansible/ssh_config default
```

Важно:

- в текущей конфигурации playbook'и напрямую его не используют;
- Ansible сейчас подключается по параметрам из `ansible/inventory.ini`, а не через `-F ansible/ssh_config`.

### Каталог `nginx/`

#### `nginx/new-ans.conf.j2`

Jinja-шаблон nginx-конфига для сайта.

Во что превращается:

- в `/etc/nginx/sites-available/{{ project_name }}.conf`.

Что задает:

- upstream на `127.0.0.1:{{ app_port }}`;
- `listen 80`;
- `server_name {{ project_domain }} {{ project_ip }}`;
- отдачу `/static/` напрямую с диска;
- проксирование `/` в Django-приложение;
- нужные proxy headers.

Практический смысл:

- это слой между пользователем и Django;
- nginx принимает HTTP на 80 порту, сам отдает статику и проксирует приложение на внутренний порт `8000`.

## В каком порядке файлы используются

Ниже порядок не "логический", а именно практический: что начинает читаться первым и что от чего зависит.

### Сценарий 1: подготовка сервера

Команда:

```bash
ansible-playbook ansible/site.yml
```

Порядок работы такой:

1. Ansible стартует из корня проекта и первым делом читает корневой `ansible.cfg`.
2. Из `ansible.cfg` Ansible узнает, что inventory находится в `ansible/inventory.ini`.
3. Из `ansible/inventory.ini` Ansible получает адрес VM, SSH-пользователя и ключ.
4. После выбора хоста `local` Ansible автоматически подхватывает `ansible/group_vars/all.yml`.
5. Затем разбирается сам playbook `ansible/site.yml`.
6. Во время выполнения `site.yml` использует переменные из `group_vars/all.yml` для пакетов, путей, пользователя, PostgreSQL, nginx и systemd.
7. На задаче `Deploy app service unit` playbook читает шаблон `ansible/templates/app.service.j2` и рендерит systemd unit.
8. На задаче `Deploy nginx config` playbook читает шаблон `nginx/new-ans.conf.j2` и рендерит nginx-конфиг.
9. После этого `site.yml` включает сайт, отключает дефолтный конфиг nginx и через handlers перезагружает сервисы.

Коротко:

- `ansible.cfg` отвечает за входную точку;
- `inventory.ini` отвечает за подключение;
- `group_vars/all.yml` отвечает за параметры;
- `site.yml` управляет процессом;
- `app.service.j2` и `new-ans.conf.j2` становятся итоговыми серверными конфигами.

### Сценарий 2: деплой приложения

Команда:

```bash
ansible-playbook ansible/deploy.yml
```

Порядок работы такой:

1. Снова читается корневой `ansible.cfg`.
2. Затем читается `ansible/inventory.ini`.
3. Затем автоматически подключается `ansible/group_vars/all.yml`.
4. После этого выполняется `ansible/deploy.yml`.
5. `deploy.yml` использует пути и имена из `group_vars/all.yml`, чтобы создать release-структуру.
6. Код проекта копируется в новый release.
7. `deploy.yml` не рендерит nginx и systemd заново, а использует то, что уже было подготовлено через `site.yml`.
8. В конце playbook обновляет symlink `current` и рестартует сервис, который был создан из `ansible/templates/app.service.j2`.

Ключевая зависимость:

- `deploy.yml` предполагает, что `site.yml` уже отработал раньше.

Иначе не будет:

- пользователя `newans`;
- каталогов `/var/www/...`;
- установленного `pyenv`;
- systemd unit;
- nginx-конфига;
- работающих базовых сервисов.

## Где какой файл нужен на практике

- Меняешь адрес VM или SSH-ключ: правишь `ansible/inventory.ini`.
- Меняешь имя проекта, пути, порт, БД, Python: правишь `ansible/group_vars/all.yml`.
- Меняешь состав серверной подготовки: правишь `ansible/site.yml`.
- Меняешь логику деплоя: правишь `ansible/deploy.yml`.
- Меняешь способ запуска приложения через systemd: правишь `ansible/templates/app.service.j2`.
- Меняешь reverse proxy и статику: правишь `nginx/new-ans.conf.j2`.
- Хочешь удобный запуск `ansible-playbook` из корня: нужен корневой `ansible.cfg`.
- Хочешь запускать `ansible-playbook` из папки `ansible/`: пригодится `ansible/ansible.cfg`.
- Хочешь вручную зайти по SSH в VM: пригодится `ansible/ssh_config`.

## Проверка

После полного цикла:

```bash
vagrant up
ansible-playbook ansible/site.yml
ansible-playbook ansible/deploy.yml
```

Проверки внутри VM:

```bash
vagrant ssh
sudo systemctl status nginx
sudo systemctl status docker
sudo systemctl status newans-app
sudo nginx -t
```

Проверки с хоста:

```bash
curl -I http://127.0.0.1:8088
curl -I http://192.168.33.10
```

Дополнительные проверки через Ansible:

```bash
ansible local -m command -a "systemctl is-active nginx"
ansible local -m command -a "systemctl is-active newans-app"
ansible local -m command -a "systemctl is-active postgresql"
ansible local -b -m command -a "journalctl -u newans-app -n 100 --no-pager"
ansible local -b -m command -a "nginx -t"
```

## Повторный запуск

Если менялся только код приложения:

```bash
ansible-playbook ansible/deploy.yml
```

Если менялась инфраструктурная конфигурация:

```bash
ansible-playbook ansible/site.yml
```

Если нужен полностью пересобранный стенд:

```bash
vagrant destroy -f
vagrant up
ansible-playbook ansible/site.yml
ansible-playbook ansible/deploy.yml
```
