## **Подготовка сервера**

### **1) Подключение к серверу**

Подключитесь к серверу под `root`:

`ssh root@72.56.248.80`


---

### **2) Установка системных зависимостей**

#### **Nginx**

```javascript
sudo apt update
sudo apt install -y nginx
sudo systemctl enable nginx
```

#### **Certbot (для SSL)**

```bash
sudo apt install -y certbot python3-certbot-nginx
```

#### **Docker и Docker Compose**

```bash
sudo apt-get update && sudo apt-get install -y apt-transport-https ca-certificates curl software-properties-common
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo apt-key add -
sudo apt-key fingerprint 0EBFCD88 | grep docker@docker.com || exit 1
sudo add-apt-repository "deb [arch=amd64] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable"
sudo apt-get update
sudo apt-get install -y docker-ce
```


---

**Простой вариант установки Docker**

```bash
curl -fsSL https://get.docker.com/ | sh
```


**Перезагрузка после установки**

```bash
sudo systemctl restart docker
```


**Проверка после установки**

```bash
sudo docker run --rm hello-world
```

### **3) Создание системного пользователя проекта**

Создайте отдельного пользователя для проекта (пример: `familydom`):

```bash
sudo useradd -m project_name
sudo usermod -s /bin/bash/ project_name
```


---

### **4) Выдача прав на Docker**

Добавьте пользователя проекта в группу `docker`:


```bash
sudo groupadd docker
sudo usermod -aG docker project_name
newgrp docker
```


> *Примечание: если группа* `*docker*` *уже существует, команда* `*groupadd*` *вернет предупреждение — это нормально.*


---

### **5) Настройка Nginx**

#### **Создание директорий для кэша**

```bash
sudo mkdir -p /var/cache/nginx/api
sudo mkdir -p /var/cache/nginx/frontend
```

#### **Добавление конфигурации сайта**


```javascript
sudo nano /etc/nginx/sites-available/project_name
sudo ln -s /etc/nginx/sites-available/project_name /etc/nginx/sites-enabled/
sudo nginx -t
sudo rm /etc/nginx/sites-enabled/default
sudo systemctl restart nginx
```


В конфиге `project_name` укажите нужные домены и upstream-ы проекта.


[Базовый конфиг nginx](https://wiki.snp.agency/doc/bazovyj-konfig-nginx-06u18FeK2Z)


---

### **6) Подготовка директории проекта**

```bash
sudo mkdir -p /var/www/project_name
sudo chown -R project_name:project_name /var/www/project_name
sudo chmod -R 755 /var/www/project_name
```


---

### **7) Настройка SSH-ключа для пользователя проекта**


```bash
sudo mkdir -p /home/project_name/.ssh
sudo nano /home/project_name/.ssh/authorized_keys
```


Добавьте публичный ключ в **authorized_keys**, затем задайте корректные права:


```bash
sudo chown -R project_name:project_name /home/project_name/.ssh
sudo chmod 700 /home/project_name/.ssh
sudo chmod 600 /home/project_name/.ssh/authorized_keys
```


---

### **8) Выпуск SSL-сертификатов для 4 сервисов (Certbot + Nginx)**

В проекте используются отдельные домены/поддомены:

* `Frontend` — основной домен: `familydom.ru` (+ `www.familydom.ru`)
* `Strapi` — `admin.familydom.ru`
* `Imageproxy` — `imgproxy.familydom.ru`
* `Meilisearch` — `search.familydom.ru`

#### **Перед выпуском сертификатов убедитесь, что:**

* для всех доменов настроены DNS A-записи на IP сервера;
* открыты порты `80` и `443`;
* в Nginx есть server block’и с корректными `server_name`.

#### **Выпуск сертификатов сразу для всех доменов:**

```bash
sudo certbot --nginx -d familydom.ru -d www.familydom.ru -d admin.familydom.ru -d imgproxy.familydom.ru -d search.familydom.ru
```

**Email для выпуска:** tech@snp.agency

#### **После выпуска:**

```javascript
sudo nginx -t
sudo systemctl reload nginx
sudo certbot certificates
```


---

### **Ручное включение HTTP/2 в Nginx (дополнительно)**

**Certbot** выпускает сертификаты и прописывает SSL-пути, но HTTP/2 при необходимости нужно проверить/добавить вручную в HTTPS `server` блок.

Для каждого домена в секции `listen 443` добавьте HTTP/2:


```javascript
listen 443 ssl http2; # managed by Certbot
ssl_certificate /etc/letsencrypt/live/<domain>/fullchain.pem; # managed by Certbot
ssl_certificate_key /etc/letsencrypt/live/<domain>/privkey.pem; # managed by Certbot
include /etc/letsencrypt/options-ssl-nginx.conf; # managed by Certbot
ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem; # managed by Certbot
```


Где `<domain>` — соответствующий домен (`familydom.ru`, `admin.familydom.ru`, `imgproxy.familydom.ru`, `search.familydom.ru`).

#### **Проверка после изменения:**

```javascript
sudo nginx -t
sudo systemctl reload nginx
curl -I --http2 https://familydom.ru
```


---

### **Важно по безопасности**

* Не храните приватные ключи и чувствительные данные в документации и репозитории.
* Если ключ уже был опубликован (как в исходном тексте), его лучше отозвать и сгенерировать новый.
* Для production желательно отключить прямой вход под `root` и использовать `sudo` через отдельного пользователя.

## **Что есть в** `**ansible**`

* `ansible/inventory.ini` — список production-хостов.
* `ansible/playbooks/prod-routine.yml` — основной playbook “рутину”:
  * пакеты (`nginx`, `certbot`, `docker`, `docker-compose`, base),
  * пользователь проекта,
  * docker-группа и права,
  * директории (`/var/www/...`, `/var/cache/nginx/...`, `~/.ssh`),
  * установка nginx-конфига из файла проекта,
  * проверка/restart nginx,
  * установка SSH-ключа пользователя из файла.
* `ansible/templates/nginx.conf` — nginx-конфиг, который копируется на сервер.
* `ansible/keys/familydom.pub.example` — пример формата публичного ключа.


## **1) Подготовить inventory**

Отредактируй `ansible/inventory.ini` под свои сервера.
Пример:

```javascript
[production]prod-1 ansible_host=72.56.248.80 ansible_user=root
```


## **2) Подготовить SSH-ключ для пользователя проекта**

Playbook ожидает файл:

* `ansible/keys/<project_user>.pub`

Если запускаешь с `project_user=familydom`, нужен файл:

* `ansible/keys/familydom.pub`

Быстрый способ:


1. скопировать шаблон `familydom.pub.example` в `familydom.pub`;
2. вставить реальный **публичный** ключ (не приватный).


## **3) Проверить nginx-конфиг**

Отредактируй при необходимости:

* `ansible/templates/nginx.conf`

Именно этот файл кладется на сервер как site-конфиг.


## **4) Запуск playbook**

Из корня проекта:

```javascript
ansible-playbook -i ansible/inventory.ini ansible/playbooks/prod-routine.yml -e "project_user=familydom project_group=familydom"
```

`project_user` и `project_group` обязательны (ты это уже включил в валидацию playbook).


## **5) Что делает запуск (по шагам)**


1. Проверяет наличие локальных файлов:
   * `ansible/templates/nginx.conf`
   * `ansible/keys/<project_user>.pub`
2. Считывает и валидирует публичный SSH-ключ.
3. Ставит системные зависимости.
4. Настраивает Docker-репозиторий и ставит Docker/Compose.
5. Создает пользователя проекта и добавляет его в группу `docker`.
6. Создает директории кэша nginx.
7. Копирует nginx-конфиг, включает сайт, выключает `default`, делает `nginx -t`, перезапускает nginx.
8. Создает `/var/www/<project_user>` с правами.
9. Настраивает `~/.ssh/authorized_keys` и права на него.

В вашем прод-компосе переносятся 3 именованных volume:

* `${PROJECT_SLUG}_strapi-data` (PostgreSQL data)
* `${PROJECT_SLUG}_strapi-uploads` (загрузки Strapi)
* `${PROJECT_SLUG}_meilisearch-data` (индекс Meilisearch)


## **Важный принцип**

Для консистентного переноса БД и индекса делайте миграцию в окне обслуживания: остановить контейнеры на текущем сервере, снять архивы volume, перенести, восстановить, запустить целевом сервере.


## **1) Подготовка (на обоих серверах)**


1. Убедитесь, что `PROJECT_SLUG` одинаковый (или заранее решите, как маппить имена volume).
2. На целевом сервере должен быть тот же `docker-compose.production.yml`.
3. Проверка volume на source:

`docker volume ls | grep -E "strapi-data|strapi-uploads|meilisearch-data"`


---

## **2) Перенос данных PostgreSQL (логический перенос — рекомендуемый)**

Для БД используем **логический дамп**, а не копирование data-volume.


#### **2.1 Снять dump на текущем сервере**

```javascript
docker exec -i <PROJECT_SLUG>_postgres \
  sh -lc 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' \
  > /tmp/<project>-db.dump
```


#### **2.2 Передать dump на целевой сервер**

```javascript
scp /tmp/<project>-db.dump <ssh_user>@<target_host>:/tmp/<project>-db.dump
```


#### **2.3 Подготовить целевую БД**

Остановить backend (чтобы не было записи в БД во время restore):

```javascript
cd /var/www/<ssh_user>
docker compose -f docker-compose.production.yml stop backend
```


**Пересоздать целевую БД:**

```javascript
docker exec -i <PROJECT_SLUG>_postgres \
  sh -lc 'psql -U "$POSTGRES_USER" -d postgres -c "DROP DATABASE IF EXISTS \"$POSTGRES_DB\";"'
docker exec -i "${PROJECT_SLUG}_postgres" \
  sh -lc 'psql -U "$POSTGRES_USER" -d postgres -c "CREATE DATABASE \"$POSTGRES_DB\";"'
```


#### **2.4 Восстановить dump**

```javascript
docker exec -i <PROJECT_SLUG>_postgres \
  sh -lc 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --no-privileges' \
  < /tmp/<project>-db.dump
```


### **3) Перенос остальных volume (файлы и поиск)**

Переносим:

* `${PROJECT_SLUG}_strapi-uploads`
* `${PROJECT_SLUG}_meilisearch-data`


#### **3.1 Остановить целевой серевер перед восстановлением архивов**

Перед распаковкой архивов на target контейнеры должны быть остановлены:

```javascript
cd /var/www/<ssh_user>
docker compose -f docker-compose.production.yml down
```


#### **3.2 Архивирование на текущем сервере**

```javascript
mkdir -p /tmp/volume-backups

docker run --rm -v <PROJECT_SLUG>_strapi-uploads:/from -v /tmp/volume-backups:/to alpine \
  sh -c "cd /from && tar -czf /to/strapi-uploads.tar.gz ."

docker run --rm -v <PROJECT_SLUG>_meilisearch-data:/from -v /tmp/volume-backups:/to alpine \
  sh -c "cd /from && tar -czf /to/meilisearch-data.tar.gz ."
```


#### **3.3 Передача архивов на целевой сервер**

```javascript
scp /tmp/volume-backups/*.tar.gz <ssh_user>@<target_host>:/tmp/volume-backups/
```


#### **4.4 Восстановление на целевом сервере**

```javascript
docker volume create <PROJECT_SLUG>_strapi-uploads
docker volume create <PROJECT_SLUG>_meilisearch-data

docker run --rm -v <PROJECT_SLUG>_strapi-uploads:/to -v /tmp/volume-backups:/from alpine \
  sh -c "cd /to && tar -xzf /from/strapi-uploads.tar.gz"

docker run --rm -v <PROJECT_SLUG>_meilisearch-data:/to -v /tmp/volume-backups:/from alpine \
  sh -c "cd /to && tar -xzf /from/meilisearch-data.tar.gz"
```


### **4) Запуск сервисов на целевом сервере**


После восстановления БД и volume:

```javascript
cd /var/www/<ssh_user>
docker compose -f docker-compose.production.yml up -d
docker compose -f docker-compose.production.yml ps
```


### **5) Финализация и безопасность**

* удалить временные дампы/архивы с source и target (`/tmp/...`);
* при необходимости обновить DNS/Cloudflare;
* зафиксировать время миграции, версию релиза и результат smoke-check.

```bash
# Cache zones configuration
proxy_cache_path /var/cache/nginx/frontend
    levels=1:2 
    keys_zone=frontend_cache:10m 
    max_size=1g 
    inactive=60m 
    use_temp_path=off;

proxy_cache_path /var/cache/nginx/api
    levels=1:2 
    keys_zone=api_cache:10m 
    max_size=500m 
    inactive=10m 
    use_temp_path=off;

# Upstream definitions
upstream frontend {
    server localhost:3000;
    keepalive 32;
}

upstream backend {
    server localhost:1337;
    keepalive 32;
}

upstream imgproxy {
    server localhost:8080;
    keepalive 32;
}

upstream search {
    server localhost:7700;
    keepalive 32;
}

# Map for cache bypass conditions
map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
}

# Map for determining if request should bypass cache
map $request_method $no_cache {
    default 0;
    POST    1;
    PUT     1;
    DELETE  1;
    PATCH   1;
}

# ============================================================================
# Frontend - Production (www.domain.ru -> domain.ru redirect)
# ============================================================================
server {
    server_name www.familydom-production.snpdev.ru;
    server_tokens off;

    # Redirect www to non-www
    return 301 https://familydom-production.snpdev.ru$request_uri;
}

# ============================================================================
# Frontend - Production (domain.ru)
# ============================================================================
server {
    server_name familydom-production.snpdev.ru;
    server_tokens off;
    client_max_body_size 20M;

    location ~* ^/uploads {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Для статических файлов можно добавить кеширование
        proxy_cache_valid 200 1h;
        proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
    }

    # Main location - Next.js application
    location / {
        proxy_pass http://frontend;
        proxy_http_version 1.1;

        # Standard proxy headers
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Url-Scheme $scheme;
        proxy_set_header X-Forwarded-Host $host;

        # WebSocket support for Next.js HMR
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;

        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;

        proxy_redirect off;
    }

    # Next.js static files - long-term caching
    location /_next/static {
        proxy_pass http://frontend;
        proxy_http_version 1.1;
        proxy_set_header Host $http_host;

        proxy_cache frontend_cache;
        proxy_cache_key "$scheme$request_method$host$request_uri";
        proxy_cache_valid 200 60m;
        proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
        proxy_cache_bypass $no_cache;

        add_header Cache-Control "public, max-age=31536000, immutable";
        add_header X-Cache-Status $upstream_cache_status;
    }

    # Next.js image optimization
    location /_next/image {
        proxy_pass http://frontend;
        proxy_http_version 1.1;
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;

        proxy_cache frontend_cache;
        proxy_cache_key "$scheme$request_method$host$request_uri";
        proxy_cache_valid 200 60m;
        proxy_cache_bypass $http_upgrade $no_cache;
        proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;

        proxy_redirect off;
        add_header X-Cache-Status $upstream_cache_status;
    }

    # Static assets caching - CSS, JS, images, fonts, etc.
    location ~* \.(?:css|js|jpg|jpeg|gif|png|ico|cur|gz|svg|svgz|mp4|ogg|ogv|webm|htc|woff|woff2|ttf|eot)$ {
        proxy_pass http://frontend;
        proxy_http_version 1.1;
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Aggressive caching for static assets
        proxy_cache frontend_cache;
        proxy_cache_key "$scheme$request_method$host$request_uri";
        proxy_cache_valid 200 365d;
        proxy_cache_valid 404 1h;
        proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
        proxy_cache_background_update on;
        proxy_cache_bypass $no_cache;

        expires 1y;
        access_log off;
        add_header Cache-Control "public, max-age=31536000, immutable";
        add_header X-Cache-Status $upstream_cache_status;
    }

    # Health check endpoint
    location /health {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }
}

# ============================================================================
# Backend API - Production (admin.domain.ru)
# ============================================================================
server {
    server_name admin.familydom-production.snpdev.ru;
    server_tokens off;
    client_max_body_size 100M;

    # Main API location
    location / {
        proxy_pass http://backend;
        proxy_http_version 1.1;

        # Standard proxy headers
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Server $host;

        # WebSocket support for Strapi admin
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;

        # Extended timeouts for file uploads
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;

        # Disable buffering for real-time updates
        proxy_buffering off;
        proxy_request_buffering off;
    }

    # Media files caching
    location ~ ^/uploads/ {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Server $host;

        # Cache media files
        proxy_cache api_cache;
        proxy_cache_key "$scheme$request_method$host$request_uri";
        proxy_cache_valid 200 30d;
        proxy_cache_valid 404 1h;
        proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
        proxy_cache_background_update on;
        proxy_cache_bypass $no_cache;

        # Extended timeouts for large files
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;

        add_header Cache-Control "public, max-age=2592000";
        add_header X-Cache-Status $upstream_cache_status;
    }

    # Strapi admin panel
    location /admin {
        proxy_pass http://backend/admin;
        proxy_http_version 1.1;
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Server $host;

        # WebSocket support for admin panel
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
    }

    # Health check endpoint
    location /_health {
        proxy_pass http://backend/_health;
        access_log off;
    }
}

# ============================================================================
# Search API - Production (search.domain.ru)
# ============================================================================

server {
    server_name search.familydom-production.snpdev.ru;
    server_tokens off;
    client_max_body_size 50M;

    # Main imgproxy location
    location / {
        proxy_pass http://search;
        proxy_http_version 1.1;

        # Standard proxy headers
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;

        # Caching for processed images
        proxy_cache api_cache;
        proxy_cache_key "$scheme$request_method$host$request_uri";
        proxy_cache_valid 200 7d;
        proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
        proxy_cache_bypass $no_cache;

        add_header X-Cache-Status $upstream_cache_status;
    }

    # Health check endpoint
    location /health {
        proxy_pass http://search/health;
        access_log off;
    }
}


# ============================================================================
# Imgproxy - Production (imgproxy.domain.ru)
# ============================================================================
server {
    server_name imgproxy.familydom-production.snpdev.ru;
    server_tokens off;
    client_max_body_size 50M;

    # Main imgproxy location
    location / {
        proxy_pass http://imgproxy;
        proxy_http_version 1.1;

        # Standard proxy headers
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;

        # Caching for processed images
        proxy_cache api_cache;
        proxy_cache_key "$scheme$request_method$host$request_uri";
        proxy_cache_valid 200 7d;
        proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
        proxy_cache_bypass $no_cache;

        add_header X-Cache-Status $upstream_cache_status;
    }

    # Health check endpoint
    location /health {
        proxy_pass http://imgproxy/health;
        access_log off;
    }
}
```

## **Файлы и этапы деплоя**


### **1) Получение** `**env**` **из GitLab по environment (**`**prepare_env**`**)**

Источник: `.gitlab-ci.yml` (джоба `prepare_env`).

`prepare_env` запускается на стадии `prepare` и формирует набор env-файлов из CI/CD Variables:

* `backend.env`
* `frontend.env`
* `imgproxy.env`
* `postgres.env`
* `meilisearch.env`

Эти файлы публикуются как artifacts (`.env_artifacts_definition`) и передаются в следующие стадии через `dependencies`.

Логика окружения задается шаблоном `.dynamic_environment`:

* ветка `testing` -> `ENV_NAME=testing`
* ветка `release/*` -> `ENV_NAME=production`

Это влияет на GitLab Environment (учет развертываний), а сами значения переменных берутся из соответствующего контекста CI/CD Variables.


---

### **2) Отдельный stage production-деплоя (**`**deploy_production**`**)**

Источник: `.gitlab-ci.yml` (джоба `deploy_production`).

`deploy_production` — ручной (`when: manual`) деплой для веток `release/*`, который выполняет:


1. Поднимает SSH-доступ к серверу (`ssh-agent`, ключ, `known_hosts`).
2. Создает рабочую директорию проекта на сервере: `/var/www/$SSH_USER/`.
3. Копирует `docker-compose.production.yml`.
4. Копирует **сервисные env-файлы** в директорию деплоя:
   * `backend.env` — переменные backend/Strapi (JWT, DB, imgproxy, meili и др.);
   * `frontend.env` — переменные frontend (`NEXT_PUBLIC_*`, SMTP и др.);
   * `imgproxy.env` — конфигурация imgproxy;
   * `postgres.env` — параметры Postgres (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`);
   * `meilisearch.env` — переменные Meilisearch (`MEILI_MASTER_KEY`, `MEILI_ENV`).
5. Формирует и копирует `.env` (через `production.env`) с системными переменными compose:
   * `PROJECT_SLUG`
   * `ENVIRONMENT=production`
   * `CI_REGISTRY_IMAGE`
   * `IMAGE_TAG`
6. Выполняет на сервере запуск и обновление контейнеров:
   * `docker login`
   * `docker compose -f docker-compose.production.yml pull`
   * `docker compose -f docker-compose.production.yml up -d --remove-orphans`
   * `docker compose -f docker-compose.production.yml ps`
   * `docker image prune -f`

**Переменные доступа к серверу (обязательные):**

* `$SSH_USER` — имя пользователя на сервере, от которого выполняется деплой.
* `$SERVER_HOST` — хост (IP/домен) production-сервера.
* `$SSH_PRIVATE_KEY` — приватный SSH-ключ тимлида, добавленный в CI/CD Variables для авторизации по SSH.

**Важно:** в production-конфиге используются и `.env` (для подстановок `${...}` в compose), и отдельные `*.env` (через `env_file` у конкретных сервисов). Поэтому копирование обоих типов файлов обязательно для корректного старта всех контейнеров.


---

### **3) Production Compose файл (**`**docker-compose.production.yml**`**)**

Источник: `@docker-compose.production.yml`.

Файл описывает 5 сервисов:

* `postgres` (`env_file: postgres.env`)
* `backend` (`env_file: backend.env`)
* `frontend` (`env_file: frontend.env`)
* `imgproxy` (`env_file: imgproxy.env`)
* `meilisearch` (`env_file: meilisearch.env`)

Дополнительно:

* именованные volumes:
  * `${PROJECT_SLUG}_strapi-data`
  * `${PROJECT_SLUG}_strapi-uploads`
  * `${PROJECT_SLUG}_meilisearch-data`
* отдельная сеть:
  * `${PROJECT_SLUG}_internal`

`.env` (который копируется как `production.env`) нужен для подстановок `${PROJECT_SLUG}` и других compose-переменных, а сервисные `*.env` — для runtime-конфигурации контейнеров.


### **Общая схема пайплайна**

При пуше в ветку `testing` запускаются стадии:


1. `prepare` — подготовка env-файлов из GitLab CI Variables
2. `build` — сборка и пуш Docker-образов в registry
3. `deploy` — деплой на тестовый сервер через `docker-compose.testing.yml`


### **1) Stage** `**prepare**`**: генерация env-файлов**

Джоба: `prepare_env` в `.gitlab-ci.yml`.

Что делает:

* Формирует файлы:
  * `backend.env`
  * `frontend.env`
  * `imgproxy.env`
  * `postgres.env`
  * `meilisearch.env`
* Значения берутся из переменных GitLab CI/CD.
* Файлы сохраняются как artifacts и передаются в следующие стадии (`build`, `deploy`).

Зачем это нужно:

* единый источник конфигурации через GitLab Variables;
* исключение ручного редактирования env-файлов на сервере при каждом деплое.


### **2) Stage** `**build**`**: сборка и публикация образов**

Джоба: `build_images` в `.gitlab-ci.yml`.

Что делает:

* Логинится в registry.
* Собирает:
  * `backend` образ
  * `frontend` образ
* Тегирует образы:
  * commit-tag (`$CI_COMMIT_SHORT_SHA`)
  * `latest`
* Пушит образы в `registry.git.snpdev.ru`.

  

### **3) Stage** `**deploy**` **для testing: выкладка на тестовый сервер**

Джоба: `deploy_local` в `.gitlab-ci.yml` (только для `testing`).

Что делает:

* Подготавливает рабочую директорию проекта на runner/сервере.
* Копирует `docker-compose.testing.yml`.
* Копирует все env-файлы из artifacts.
* Генерирует `.env` для compose с системными переменными.
* Выполняет:
  * `docker-compose -f docker-compose.testing.yml pull`
  * `docker-compose -f docker-compose.testing.yml up -d --remove-orphans`
  * `docker image prune -af`


## **Автоподстановка доменов в testing**

На этапе `deploy_local` CI автоматически формирует файл `.env` и записывает в него домены:

* `VIRTUAL_HOST_FRONTEND=familydom.snpdev.ru`
* `VIRTUAL_HOST_BACKEND=admin.familydom.snpdev.ru`
* `VIRTUAL_HOST_IMGPROXY=imgproxy.familydom.snpdev.ru`
* `VIRTUAL_HOST_MEILI=search.familydom.snpdev.ru`

Далее `docker-compose.testing.yml` подставляет эти значения в переменные контейнеров (`VIRTUAL_HOST`, `LETSENCRYPT_HOST`).

Reverse-proxy (Nginx в контуре тестового endpoint) читает эти переменные и **автоматически генерирует nginx-конфигурацию** для соответствующих доменов: создает `server_name`, проксирует запросы в нужные контейнеры и настраивает SSL через Let’s Encrypt.

Итог: домены не нужно вручную прописывать в nginx на тестовом стенде при каждом деплое — конфигурация собирается автоматически из значений, которые задает CI.


## **Отдельно про** `**docker-compose.testing.yml**`

Файл `docker-compose.testing.yml` описывает 5 сервисов:

* `postgres`
* `backend`
* `frontend`
* `imgproxy`
* `meilisearch`

Ключевые особенности:

* Для каждого сервиса используется соответствующий `env_file`.
* `backend/frontend/imgproxy/meilisearch` подключены к сети `reverse_proxy` (external).
* Для сервисов выставляются:
  * `VIRTUAL_HOST`
  * `VIRTUAL_PORT`
  * `LETSENCRYPT_HOST`
  * `LETSENCRYPT_EMAIL`
* Это позволяет reverse proxy + companion автоматически маршрутизировать трафик и выпускать/обновлять сертификаты.


## **Cloudflare**

Cloudflare в этом процессе отвечает за DNS-слой:

* домены и поддомены должны быть заранее созданы и направлены на нужный сервер;
* после этого CI/CD использует эти домены автоматически через значения `VIRTUAL_HOST_*`.

Что важно:

* если DNS-записи не созданы или указывают не туда, сервисы будут недоступны по доменам даже при успешном деплое;
* SSL/маршрутизация зависят от корректной связки DNS -> reverse proxy -> контейнеры.

Для создания и привязки доменов в Cloudflare обращайтесь к техлиду или unit-эксперту.


Здесь мы собираем инструкции и рекомендации по работе с серверной инфраструктурой компании и наших клиентов. Этот раздел поможет вам быстро ориентироваться в рутинных задачах, связанных с развертыванием, настройкой и сопровождением серверов.

## 🎯 Зачем это нужно

Серверная часть — основа для запуска и тестирования всех наших приложений: от внутренних тестов до продакшн-развертываний. Мы стремимся к тому, чтобы процесс создания и настройки серверов был:

* **стандартизирован** — всё делается по единому подходу;
* **понятен** — даже джуниор может выполнить задачу по инструкции;
* **надёжно автоматизирован** — за счёт Ansible и других инструментов.

## 📁 Как пользоваться этим разделом

Все статьи в этом разделе организованы по шагам и снабжены минимальными пояснениями. В большинстве случаев вы просто следуете инструкции.

Если статья ссылается на внешний скрипт (например, Ansible), рядом будет:

* ссылка на репозиторий;
* описание, как и откуда его запускать;
* примеры команд.

**Ansible** — это инструмент автоматизации, с помощью которого мы настраиваем серверы и деплоим проекты **одинаково, быстро и без ручных ошибок**.

### 📌 Что он делает у нас:

* Обновляет систему (Ubuntu 24.04)
* Устанавливает нужные пакеты
* Создаёт структуру директорий для проектов
* Настраивает пользователей и SSH-доступ
* Устанавливает Nginx и настраивает его
* Готовит окружение для запуска приложений (в том числе под PM2)
* Используется для деплоя

### 🧩 Как работает:

* У нас есть готовый **playbook** — это набор сценариев в YAML-файлах
* Мы запускаем его одной командой, и Ansible сам всё делает по инструкции

### 🚀 Преимущества:

* Настройка серверов — **намного быстрее**
* **Одинаковый результат** на любом сервере (AWS, Yandex Cloud, клиент)

В этой статье мы не будем расписывать все детали и особенности запуска плейбуков Ansible, если интересно есть отличный материал на офф сайте ([тык](https://docs.ansible.com/ansible/latest/network/getting_started/first_playbook.html))

 Мы расскажем как запускать наши плейбуки, созданные для облегчения процесса настройки серверов.

* В первую очередь необходимо скачать репозиторий ([тык](https://git.snpdev.ru/devops/ansible-playbooks)), актуальные плейбуки всегда находятся в master ветке.
* Далее необходимо запустить файл run.sh
* Все остальные действия проходят в интерактивном режиме, необходимо просто отвечать на вопросы скрипта.

В этом гайде описаны шаги которые позволяют провести базовую настройку сервера. После базовой настройки требуется так же провести специфические настройки в зависимости от планируемой конфигурации.

* Только фронт
* Только бэк
* Фуллстэк 💪

 

**Готовы? Погнали!**

* Для начала нужно подключиться к серверу

`ssh -i your-key.pem ubuntu@your-instance-ip` 

либо другим способом если сервер поднимали не мы, либо мы но на хостинге отличном от AWS EC2.

* Задать имя сервера:
  * Откройте терминал и выполните команду: `sudo hostnamectl set-hostname имя_вашего_сервера`
* Установить пакеты: python3, mc, htop, nginx, rsync:
  * Выполните команду: `sudo apt update`
  * Затем выполните команду: `sudo apt install python3 mc htop nginx rsync`
* Добавить SSH-ключи пользователей на сервер:
  * Добавьте ключи разработчиков проекта в домашнюю директорию проектного пользователя:

  `sudo su - имя_пользов  ssh   nano ~/.ssh/authorized_keys` 

* Вставьте содержимое ключей и сохраните файл.
  * Добавьте ключи тех, кому нужен root-доступ к системе, в домашнюю директорию пользователя "r2d2":

`sudo su - r2d2 mkdir ~/.ssh   nano ~/.ssh/authorized_keys` 

* Вставьте содержимое ключей и сохраните файл.

 

Для того чтобы сервер мог принимать соединения с наших Gitlab контейнеров нужно добавить RSA ключ в файл /.ssh/authorized_keys соответствующего пользователя:

> ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQDAKofmaHpJrZKj9GhzFHHgn72VhCVxehaGatdD5Bo2xFF8MpQHqTxn7q7ihJHh4QQi033NqbwJSUwM9hKvXxCAJGzLPCzrmeXeDPLkRw81iAsi42QumCt2RL0/6vULEXbfThtEleBPfCO9jNpLpwgeuCiC9Hy160JHfSWJxmjGcyKVY4jKVVh22vARHb08/mh9eQgPgJWwfEXDnxtjSXZjl7yW0tc2F+RpcSvUOzxzIrgjKYCa2ZcVGwtRN7v7Ahev3h+sLaH6SBr37vzD0i/S6jl4ng8PjJU8X+TwR2c+oTNgaA9zpphILtYzU7l/HzkNt9u14Zx3C0pghekJd+Il root@runner-fa6cab46-project-10358398-concurrent-0 

 

Теперь наш сервер настроен и готов к следующим шагам настройки 🙌

 
Для начала, необходимо создать нового пользователя, под которым будут происходить все действия, связанная с проектом (перезапуск nginx, gunicorn, миграции, сбор статики и тд).

Так же, под этим пользователем будут заходить остальные разработчики проекта, для работы на сервере. (Имя пользователя должно соответствовать названию проекта)

```javascript
adduser somebody
```

Временно придумай пароль, в дальнейшем мы его отключим :)

Теперь создадим пользователя, к которому будет доступ только у гуру (великий r2d2)

```javascript
adduser r2d2
```

Далее выдадим sudo права для нашего r2d2, добавив его в группу

```javascript
usermod -aG sudo r2d2
```

> a - append
>
> G - group
>
> aG - append to Group (ну это так, на всякий)

После этого, необходимо отредактировать файл /etc/sudoers - он отвечает за настройку команды sudo (visudo закрывает файл sudoers для предотвращения одновременного редактирования, содержит основные проверки, и проверки на ошибки парсинга)

```javascript
sudo visudo
```

В этом файле мы уберем доступ к пользователям r2d2 и somebody к серверу по паролю (останется только ssh) и пользователю somebody дадим право на перезапуск gunicorn без прав sudo (если пользователю необходимо дать больше команд на исполнение без прав, то их можно продолжать перечислять через запятую).

```javascript
r2d2 ALL=(ALL) NOPASSWD:ALL
somebody ALL=NOPASSWD:/bin/systemctl restart gunicorn.service
```

Переключаемся на пользователя r2d2 и продолжаем настройку сервера с него:

```javascript
su r2d2
cd ~
```

Добавим ssh ключи в файл authorized_keys для нашего суперпользователя, чтобы к нему хоть кто-то мог подключиться:

```javascript
mkdir .ssh
nano .ssh/authorized_keys
```

После сохранения файла, можно для уверенности перезайти на сервер уже под пользователем r2d2, должно получиться)

Аналогично добавим ключи для пользователя somebody:

```javascript
sudo su somebody
cd ~
mkdir .ssh
nano .ssh
```

P.S. в дальнейшем, везде, где упоминается somebody - используем имя своего проекта

В терминале выполняем команды:

```bash
sudo su

# создаём нужные директории
mkdir -p /var/www/somebody/ss/releases/0
mkdir -p /var/www/somebody/ss/shared

# создаём симлинк current → releases/0
ln -nfs /var/www/somebody/ss/releases/0 /var/www/somebody/ss/current

# назначаем владельца
chown -R somebody:somebody /var/www/somebody

exit
```

Немного про систему папок:

**releases** - это папка, в которой хранятся релизы, их может быть несколько, и могут хранить историю нескольких состояний проекта. В дальнейшем, если у вас настроен ansible скрипт, старые релизы будут удаляться.

**shared** - это папка с файлами, которые будут переноситься из релиза в релиз (P.S. не копироваться, а путем создания символических ссылок на файлы или директории). Сюда можно отнести виртуальное окружение, .env файл, логи, медиа файлы и др.)

**current** - это всегда папка, которая является символической ссылкой на текущий релиз. 

Ну и для папки /var/www/somebody мы меняем владельца и группу пользователей на somebody (напомню, это наш пользователь, к которому мы даём доступ разработчикам проекта). Это сделано для того, чтобы разработчик мог работать на сервере только с папками в текущей директории, и не мог случайно отредактировать конфигурационные файлы того же nginx.

Всё началось с того, что мне дали задачу развернуть сервер, которую я смело оценил где-то в 6 часов, потому что до этого поднимал примитивные сервера, без настроек прав пользователя, без системы CI/CD и системы хранения релизов. В общем первые 2-3 часа я потратил на изучение всего этого и анализ тестового сервера, который был как подопытный для изучения и копирования. С задачей в итоге я справился за часов 14, что считалось уже победой, мне помогло великое видео, а также помощь сокомандников)

Из-за достаточно тяжелого опыта, я решил написать эту статейку, чтобы у будущих ребят не возникало трудности с деплоем проекта на удаленный сервер 😏


(Продолжаем работать под пользователем r2d2)

Для начала нужно обновить списки пакетов из репозиториев:

```javascript
sudo apt update
```

После окончания процесса обновления пакетов можно установить Nginx и Git:

```javascript
sudo apt install nginx git
```

Теперь установим PostgreSQL:

> Пакет PostgreSQL 16 недоступен в репозитории пакетов по умолчанию, поэтому сначала добавим его официальный репозиторий пакетов

```bash
# Добавляем репозиторий PostgreSQL
sudo sh -c 'echo "deb http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list'

# Добавляем ключ репозитория
wget -qO- https://www.postgresql.org/media/keys/ACCC4CF8.asc | sudo tee /etc/apt/trusted.gpg.d/postgresql.asc > /dev/null

# Обновляем список пакетов
sudo apt update
```

Наконец-то можно установить сам PostgreSQL:

```javascript
sudo apt install postgresql postgresql-client -y
```

Выполним команду ниже, и убедимся, что все установилось успешно:

```javascript
sudo systemctl status postgresql
```

Установка Redis (этот блок не обязательный, но если в вашем проекте

используется redis, то welcome):

```javascript
sudo apt install redis-server
```

И немного подредактируем конфиг:

```javascript
sudo nano /etc/redis/redis.conf
```

Поменяем строчку supervised no на supervised systemd

Замена этой строки определяет, как Redis будет управляться системой и как он будет интегрироваться с системным менеджером процессов. После изменения, Redis, будет управляться через systemd, который является стандартным менеджером системных служб Ubuntu. Несколько плюсов: 

* автоматический перезапуск
* упрощает просмотр логов
* управление ресурсами.

После внесения изменений, перезапустим редис:

```javascript
sudo systemctl restart redis.service
```

## 

(Сразу прикреплю ссылку на репозиторий, мало ли что поменяется)

Заходим на сервер под нашим пользователем somebody и клонируем репозиторий pyenv в домашнею директорию (cd \~):

```javascript
git clone https://github.com/pyenv/pyenv.git ~/.pyenv
```

После этого, необходимо установить ряд библиотек, для того, чтобы питон сбилдился успешно (предварительно нужно переключиться на r2d2 :)

```javascript
sudo apt install -y make build-essential liblzma-dev libssl-dev
```

> Опционально, при желании, можно скомпилировать динамическое расширение Bash, чтобы ускорить pyenv: cd \~/.pyenv && src/configure && make -C src

После этого, укажем на домашнюю директорию, где установлен pyenv, вторая команда будет проверять, доступен ли pyenv, и если нет, то добавляет директорию bin внутри PYENV_ROOT в переменную окружения PATH. Третья команда инициализирует сам pyenv.

```javascript
echo 'export PYENV_ROOT="$HOME/.pyenv"' >> ~/.profile
echo 'command -v pyenv >/dev/null || export PATH="$PYENV_ROOT/bin/
echo 'eval "$(pyenv init -)"' >> ~/.profile
```

После этого можно проверить работоспособность pyenv:

1\. Пере-зайди на сервер

2\. Введи команду pyenv

3\. Увидишь список доступных команд

Теперь можно начать установку питона:

```javascript
pyenv install 3.10.4
```

Когда установилось, поставим питон 3.10.4 в глобальное окружение и проверим, что все встало успешно:

```javascript
pyenv global 3.10.4
python -V
```

## Установка виртуального окружения (Pipenv) 🐍

Продолжаем работать с пользователем somebody и вводим в терминал команду:

```javascript
pip install pipenv
```

И по рекомендации обновим pip (похожую команду увидите в терминале):

```javascript
/home/somebody/.pyenv/versions/3.10.4/bin/python3.10 -m pip install
```

## 


1. ## Установка Poetry 📝🐍

Продолжаем работу под пользователем **somebody** (напомню, это основной рабочий пользователь проекта).

Poetry — это современный менеджер зависимостей и виртуальных окружений для Python, который использует `pyproject.toml`. Мы ставим его **глобально для пользователя somebody**, без использования sudo.


Рекомендуемый официальный способ установки — через инсталлер Poetry:

```bash
curl -sSL https://install.python-poetry.org | python3 -
```


После выполнения команды Poetry установится в:

```bash
/home/somebody/.local/share/pypoetry
```


и создаст бинарный файл:

```bash
/home/somebody/.local/bin/poetry
```



2. ## Добавляем Poetry в PATH

   Чтобы команда `poetry` была доступна в терминале, добавим путь в `.profile`:

   ```bash
   echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.profile
   ```


Для применения настроек нужно:


1. закончить сеанс
2. зайти снова под пользователем somebody

или выполнить:

```bash
source ~/.profile
```



3. ## Проверяем успешность установки

```bash
poetry --version
```


Если всё успешно — увидите что-то вроде:

```bash
Poetry (version 1.8.2)
```


Заходим на сервер под пользователем r2d2, переключаемся на пользователя postgres и заходим в psql:

```javascript
sudo su postgres
psql
```

Создаем БД (можно придерживаться имени название_проекта_db):

```javascript
CREATE DATABASE somebody_db;
```

Создаем пользователя (назовем также, как нашего пользователя в системе - somebody)

```javascript
CREATE USER somebody WITH PASSWORD '1234';
```

Теперь выдадим права доступа нашему пользователю для взаимодействия с БД:

```javascript
GRANT CONNECT ON DATABASE somebody_db TO somebody;
GRANT USAGE, CREATE ON SCHEMA public TO somebody;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO somebody;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT USAGE ON SEQUENCES TO somebody;

ALTER DATABASE somebody_db OWNER TO somebody;
```

**Описание команд:**


1. Предоставляет пользователю somebody право подключения к базе данных somebody_db.
2. Предоставляет пользователю somebody права на использование и создание объектов в схеме public.
3. Устанавливает права по умолчанию для новых таблиц, создаваемых в схеме public. Она предоставляет пользователю somebody права на выборку, вставку, обновление и удаление для всех новых таблиц, которые будут созданы в этой схеме.
4. Устанавливает права по умолчанию для новых последовательностей, создаваемых в схеме public.
5. Меняем владельца БД (если не поменять, то в дальнейшем, при запуске ansible скрипта будет ошибка, что у текущего пользователя (somebody), нет прав на создание таблиц в схеме public.

Также, если необходимо, то можно переключиться на созданную БД и создать там расширения. Команда для переключения:

```javascript
\c somebody_db;
```

После этого, выходим из psql командой \\q и затем вводим exit, чтобы

вернуться к пользователю r2d2.

Теперь настроим сам PostgreSQL, сначала перейдем в рабочий каталог:

```javascript
cd /etc/postgresql/16/main/
```

И откроем на редактирование файл pg_hba.conf (этот файл определяет правила доступа к БД для конкретного пользователя и хоста):

```javascript
sudo nano pg_hba.conf
```

В конце этого файла нужно дописать (по хорошему колонки должны сойтись с вышестоящими:

```javascript
host somebody_db somebody 127.0.0.1/32
```

Разберем, что за строчку мы дописали

* **host** - указывает, что правило применяется к соединениям по сети (TCP/IP).
* **somebody_db** - имя базы данных, к которой применяется данное правило.
* **somebody** - имя пользователя (роль), которому разрешено подключение к указанной базе данных.
* **127.0.0.1/32** - это IP-адрес и маска подсети, определяющие, откуда разрешено подключение. 127.0.0.1 — это адрес локального хоста (localhost), а /32 указывает, что разрешается подключение только с этого конкретного IP-адреса (то есть только с локального компьютера).
* **trust** - это метод аутентификации. trust - означает, что PostgreSQL не требует от пользователя ввода пароля для подключения к базе данных. Если пользователь somebody пытается подключиться к базе данных somebody_db с IP-адреса 127.0.0.1, он сможет сделать это без предоставления пароля.

После этого перезапустим PostgreSQL командой:

```javascript
sudo systemctl restart postgresql
```

Для теста, можно зайти на сервер под пользователем somebody и выполнить команду:

```javascript
psql -d somebody_db
```

Ты должен подключиться к БД без проблем 😀


Для начала перейдем в папку:

```javascript
cd /var/www/somebody/ss/shared/
```

И создадим там папку config, поместив туда .env файл (и заполняем содержимым):

```javascript
mkdir config
nano config/.env
```

Также нужна папочка для виртуального окружения, поэтому её тоже создадим (в эту папку в дальнейшем будет установлено виртуальное окружение):

```javascript
mkdir .venv
```

> Когда pipenv пытается создать в первый раз виртуальное окружение, то он в папке с проектом ищет папку .venv, и если такая папка существует, то он автоматически создаст виртуальное окружение в этой папке.

Теперь в shared необходимо создать папки, которые будут переноситься из релиза в релиз, на каждом проекте они свои, но для примера, это могут быть папки: logs, uploads\\media.

После проделанных операций, нужно на сервере поднять HTTP-сервер - gunicron (если у вас другой, то поднимаете другой 😁)

Для этого зайдем на сервер под пользователем r2d2 и создадим файл:

```javascript
sudo nano /etc/systemd/system/gunicorn.service
```

Со следующим содержимым:

```javascript
[Unit]
Description=gunicorn daemon
After=network.target

[Service]
User=somebody
Group=somebody
WorkingDirectory=/var/www/somebody/ss/current
ExecStart=/home/somebody/.pyenv/shims/pipenv run python /var/www/somebody/ss/shared/.venv/bin/gunicorn conf.wsgi:application --access-logfile - --timeout 600 --workers 2 --bind unix:/var/www/somebody/ss/current/university-of-poker.sock --capture-output --enable-stdio-inheritance

[Install]
WantedBy=multi-user.target
```

> \[ ! \] Не забудьте заменить somebody - на название вашей папки, и важно, чтобы в вашем виртуальном окружении, был установлен gunicorn.

Следующим важным этапом будет первичный перенос файлов. На этой этапе воспользуемся Ansible скриптом.

Для начала, в папке с вашим проектом, создайте файлик deploy.yml со следующим содержимым:

```javascript
- hosts: all
  user: "{{ project }}"

  vars:
    projectName: "{{ project }}"
    user: "{{ project }}"

  tasks:
    - name: Set username
      set_fact:
        remote_user: "{{ user }}"
        tmp_dir: /var/www/{{ projectName }}/ss/releases/{{ansible_date_time.date}}-{{ansible_date_time.hour}}{{ansible_date_time.minute}}{{ansible_date_time.second}}

    - name: Copy project src
      synchronize:
        src: ./
        dest: "{{ tmp_dir }}"
        dest_port: "{{ dest_port | default(22) }}"
        rsync_opts:
          - "--exclude=.git"
          - "--exclude=.venv"
          - "--exclude=deploy.yml"
          - "--exclude=.gitlab-ci.yml"

    - name: Make symlink for .env
      command: ln -s /var/www/{{ projectName }}/ss/shared/config/.env {{ tmp_dir }}/

    - name: Make symlink for newrelic.ini
      command: ln -s /var/www/{{ projectName }}/ss/shared/config/newrelic.ini {{ tmp_dir }}/

    - name: Make symlink for uploads
      command: ln -s /var/www/{{ projectName }}/ss/shared/public/uploads {{ tmp_dir }}/uploads

    - name: Make symlink for logs
      command: ln -s /var/www/{{ projectName }}/ss/shared/logs {{ tmp_dir }}/logs

    - name: Install/Update python version
      shell: |
        export PYENV_ROOT="$HOME/.pyenv"
        export PATH=$PYENV_ROOT/bin:$PATH
        eval "$(pyenv init -)"
        cd {{ tmp_dir }} && pyenv install -s

    - name: Install poetry
      shell: which poetry || curl -sSL https://install.python-poetry.org | python3 -

    - name: Install project dependencies
      shell: |
        cd {{ tmp_dir }}
        . ~/.profile
        ssh-keyscan git.snpdev.ru >> $HOME/.ssh/known_hosts
        export PATH="$HOME/.local/bin:$PATH"
        export POETRY_VIRTUALENVS_IN_PROJECT=1
        poetry install --no-root

    - name: Run migrations
      shell: |
        cd {{ tmp_dir }}
        export PATH="$HOME/.local/bin:$PATH"
        poetry run python manage.py migrate

    - name: Create static folder
      file:
        path: "{{ tmp_dir }}/static"
        state: directory

    - name: Collect static
      shell: |
        cd {{ tmp_dir }}
        export PATH="$HOME/.local/bin:$PATH"
        poetry run python manage.py collectstatic --noinput

    - name: Remove old symlink
      command: rm -f /var/www/{{ projectName }}/ss/current

    - name: Make symlink for new current
      command: ln -s  {{ tmp_dir }} /var/www/{{ projectName }}/ss/current

    - name: Remove old symlink for virtualenv
      command: rm -f /var/www/{{ projectName }}/ss/shared/.venv

    - name: Make symlink for virtualenv
      command: ln -s {{ tmp_dir }}/.venv /var/www/{{ projectName }}/ss/shared/.venv

    - name: Restart gunicorn service
      shell: sudo systemctl restart gunicorn.service

    - name: Restart celery service
      shell: sudo systemctl restart celery-worker.service

    - name: Restart celery beat service
      shell: sudo systemctl restart celery-beat.service

    - name: Delete prevs deploys
      shell: cd /var/www/{{ projectName }}/ss && CURRENT=`readlink -f ./current` && cd ./releases && ls  -d $PWD/* | grep -v $CURRENT | xargs rm -rf
```

Немного информации про сам Ansible :

Ansible - автоматизирует поставку ПО, управление конфигурацией и развёртывание приложений. Файл, который представлен выше, называют Playbook.

Структура Ansible состоит из:

* Хосты - указываются хосты, на которых будет выполнен данный Playbook. all - говорит о том, что скрипт будет выполнен на всех указанных хостах, а укажем мы их чуть позже.
* Переменные - работают также как любом языке программирования. Создали один раз - и использует дальше по коду (это как раз блок vars в коде выше)
* Модули - это небольшие программы, выполняющие определённую работу на сервере, в примере выше, модуль - это каждый раздел с атрибутом name.
* Задачи - задачи хранят в себе набор модулей и запускает их последовательно (сверху вниз).

**Информация по написанному:**

* user: "{{ project }}": Задает пользователя, под которым будут выполняться задачи.
* set_fact: remote_user: "{{ user }}" - устанавливаем пользователя, от имени которого будут производиться все действия. При этом эта переменная меняет пользователя только в рамках текущей задачи, в которой прописан этот модуль.
* tmp_dir: /var/www/{{ projectName }}/ss/releases/{{ansible_date_time.date}}-{{ansible_date_time.hour}}{{ansible_date_time.minute}}{{ansible_date_time.second}} - создаем переменную tmp_dir, которая будет хранить путь до текущего релиза. При этом папка будет всегда иметь уникальное название, так как Ansible будет ей присваивать название с

  текущей датой и временем.
* Модуль с названием “Copy project src” - копирует локальные файлы проекта на удаленный сервер. При этом с помощью атрибута rsync_opts можно исключить некоторые файлы из копирования.
* Дальше идет создание символических ссылок для файла .env, виртуального окружения, медиа и логов. (Как раз из папки shared, которая будет накапливать в себе новые актуальные файлы)
* “Restart gunicorn service” - в данном случае, мы для пользователя somebody выдавали права на использование данной команды без запроса пароля, поэтому она выполнится без проблем
* “Delete prevs deploys” - удаляет все предыдущие релизы. Это полезно, потому что не хочется засорять место на сервере бесконечными релизами. НО, так как это действие выполняется только после завершения ansible скрипта (то есть мы уверены, что все прошло хорошо), мы удалим старые релизы не беспокоясь, что потеряли что-то важное.

После того, как локально создали файл deploy.yml с данным содержимым, можно уже вводить команду, которая запустит наш ansible playbook на сервере:

```javascript
ansible-playbook ./deploy.yml -v -i сюда_ip_сервера, --extra-var="project_name=somebody"
```

Данной командой мы запустим скрипт. Он подключится к сервере и выполнит все указанные команды. На место "project=somebody” пишите своего пользователя, которого вы создавали для работы с проектом.

> \[ ! \] Важно, чтобы ваш публичный ключ, который привязан за ПК, с которого вы выполняете Ansible скрипт был добавлен в authorized_keys на удаленном сервере для пользователя somebody (в моем случае)

Если все прошло успешно, в терминале вы увидите заветный ==ok==

**Действия выполняются под пользователем root**

Данный блок достаточно размытый, потому-что все зависит от того, есть ли у вас SSL\\TLS сертификат, нужно ли вам кешировать информацию, и какие маршруты у вас есть в приложении. Поэтому я приведу пример конфигурации, которая получилась у меня.

Если nginx ещё не установлен, то устанавливаем:

```javascript
sudo apt install nginx
```

Добавляем nginx в автозагрузку:

```javascript
sudo systemctl enable nginx
```

И после этого можем начать конфигурировать. Создам файл somebody.conf:

```javascript
sudo nano /etc/nginx/sites-available/somebody.conf
```

Со следующим содержимым:

```javascript
upstream somebody-backend {
  server unix:/var/www/somebody/ss/current/somebody-api.sock;
}
server {
  server_name сюда_ip_сервера/доменное_имя;
  keepalive_timeout 5;
  client_max_body_size 0;
  access_log /var/log/nginx/somebody.access.log;
  error_log /var/log/nginx/somebody.error.log;
  proxy_set_header X-Forwarded-Proto $scheme;
  proxy_set_header X-Forwarded-For $proxy_addr;
  proxy_set_header X-Real-IP $remote_addr;
  proxy_set_header Host $host;
  proxy_set_header X-Forwarded-Host $host;
  proxy_set_header X-Request-Start "t=${msec}";
  proxy_redirect off;
  proxy_read_timeout 300;
  proxy_buffer_size 16k;
  proxy_buffers 32 16k;
  
  location ~* /\.(?!well-known).* {
    deny all;
    access_log off;
    log_not_found off;
    return 404;
  }
  
  location ^~ /(uploads|media) {
    alias /var/www/somebody/ss/shared/uploads;
  }
  
  location ~* ^/(admin|api|swagger|redoc|rss) {
    try_files $uri @backend;
  }
  
  location ~* ^/(static|uploads|media) {
    root /var/www/somebody/ss/current/;
  }

  location @backend {
    client_max_body_size 0;
    include proxy_params;
    proxy_pass http://somebody-backend;
  }

  location / {
    try_files $uri @backend;
    add_header Cache-Control "no-cache";
    client_max_body_size 200M;
  }

  location @backend-static {
    root /var/www/somebody/ss/current/static;
    try_files $uri @backend;
  }

  location ~* \.(?:css|js|jpg|jpeg|gif|png|ico|cur|gz|svg|svgz
    root /var/www/somebody/ss/current/public;
    try_files $uri @backend-static;
    access_log off;
    add_header Cache-Control "public";
}
```

Теперь создаем символическую ссылку, чтобы наша конфигурация появилась в sites-enabled:

```javascript
ln -s /etc/nginx/sites-available/somebody.conf /etc/nginx/sites-enabled/somebody.conf
```

И после этого перезапускаем nginx:

```javascript
sudo systemctl restart nginx
```

Перейдите по адресу или домену сервера, чтобы убедить, что у вас открылась главная страница сайта. Вот и всё, сервер доступен и работает, теоретически, можно остановиться на этом, но было бы круто настроить CI/CD для непрерывной интеграции и непрерывного развертывания нашего приложения.


## Разные locations для файлов и API

Во избежании дыр в безопастности - когда мы настраиваем **nginx** под работу с бэком и есть необходимость дополнительных **locations** (api/static/swagger и так далее) необходимо четко разделять когда location прокидывает нас в сокет (например **API**), а когда в файловую систему - например **static**.

 

**Что будет если так не сделать?** Например у нас есть роут "/api", а еще есть директория "/api" в проекте на файловой системе. В таком случае если у нас все **свалено в один локейшен** (в котором и try и root) - злоумышленники могут прочитать/скачать файлы с исходным кодом 😏 что есть очень и очень плохо:


```javascript
  location ~* ^/(admin|api|static|uploads)  {
    root /var/www/<PROJECT_NAME>/ss/current/;
    try_files $uri @backend;
  }
```

 

Вот так не надо 👆 Надо вот так так так 😅:

**Пример:**

```javascript
location ~* ^/(admin|api)  {
    try_files $uri @backend;
  }

location ~* ^/(static|uploads)  {
    root /var/www/<PROJECT_NAME>/ss/current/;
 }
```

