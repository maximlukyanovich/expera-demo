# Работа с данными: локальное и удалённое окружение

## ⚠️ КРИТИЧЕСКИ ВАЖНО

**Перед любыми деструктивными операциями (DELETE, миграции, изменения схемы):**
1. ✅ Проверьте какая БД используется (локальная/продакшн)
2. ✅ Убедитесь что работаете с правильным окружением
3. ✅ Сделайте бэкап данных
4. ✅ Протестируйте на локальных данных
5. ✅ Получите явное подтверждение перед применением к продакшн

---


### 1. Локальная разработка (рекомендуется по умолчанию)
- **БД:** Docker PostgreSQL (с хоста: `localhost:${POSTGRES_PORT:-5432}`, внутри контейнеров: `postgres:5432`)
- **Медиа:** Локальные файлы в `apps/api/media/`
- **Использование:** Разработка, тестирование, эксперименты

### 2. Удалённое окружение (только для чтения или контролируемых операций)
- **БД:** Neon PostgreSQL (прод / prod-like данные)
- **Медиа:** Cloudinary (продакшн файлы)
- **Использование:** Проверка багов на реальных данных, синхронизация схемы

Текущий план команды:
- по умолчанию используем **локальную БД в Docker**
- **Neon подключаем только для продакшна** (и/или строго контролируемых операций)

---


### → Локальная разработка (безопасно)

**Файл `.env` в корне проекта:**

```env
# Database: закомментируйте или удалите DATABASE_URL
# DATABASE_URL=postgresql://...neon.tech/neondb

# Media: используйте локальные файлы
DJANGO_MEDIA_STORAGE=local

# Остальные настройки без изменений
DJANGO_DEBUG=1
POSTGRES_DB=gifts
POSTGRES_USER=gifts
POSTGRES_PASSWORD=gifts
```

**Применение:**
```bash
# Пересоздать API контейнер с новыми переменными
docker compose up -d --force-recreate api celery_worker celery_beat

# Проверить подключение
docker compose exec api python -c "
from django.conf import settings
db = settings.DATABASES['default']
print('ENGINE:', db.get('ENGINE'))
print('HOST:', db.get('HOST'))
print('PORT:', db.get('PORT'))
print('NAME:', db.get('NAME'))
"
# Для локального Docker-Postgres ожидаемо: HOST=postgres, PORT=5432
```

**Признаки локального окружения:**
- ✅ `DATABASE_URL` отсутствует или закомментирован
- ✅ `DJANGO_MEDIA_STORAGE=local`
- ✅ Файлы загружаются в `apps/api/media/`
- ✅ Внутри контейнера Django: `HOST=postgres`, `PORT=5432`
- ✅ С хоста Postgres доступен как `localhost:${POSTGRES_PORT:-5432}`

---

### → Удалённое окружение (ОСТОРОЖНО!)

**⚠️ Используйте ТОЛЬКО для:**
- Чтения данных (проверка багов на реальных данных)
- Контролируемых миграций через Django migrations
- Проверки совместимости схемы

**Файл `.env`:**

```env
# Database: подключение к Neon
DATABASE_URL=postgresql://USER:PASSWORD@HOST.neon.tech/DB?sslmode=require

# Media: используйте Cloudinary (только для чтения!)
DJANGO_MEDIA_STORAGE=cloudinary
CLOUDINARY_URL=cloudinary://API_KEY:API_SECRET@CLOUD_NAME
CLOUDINARY_FOLDER=expera-dev

# Debug:
# - локально можно оставить 1 для отладки
# - на реальном проде должен быть 0
DJANGO_DEBUG=1
```

**Применение:**
```bash
# Пересоздать контейнер
docker compose up -d --force-recreate api

# Проверить подключение
docker compose exec api python -c "
from django.conf import settings
print('DB:', settings.DATABASES['default']['HOST'])
print('Media:', settings.STORAGES.get('default', {}).get('BACKEND', 'local'))
"
# Должно показать: DB: ep-red-frost-aifq17qb-pooler.c-4.us-east-1.aws.neon.tech
```

**Признаки удалённого окружения:**
- ⚠️ `DATABASE_URL` указывает на neon.tech
- ⚠️ `DJANGO_MEDIA_STORAGE=cloudinary`
- ⚠️ Файлы загружаются/читаются из Cloudinary
- ⚠️ БД: `neondb@neon.tech`

---

## Матрица операций

| Операция | Локальная БД | Удалённая БД |
|----------|--------------|--------------|
| Создание/изменение моделей | ✅ Безопасно | ❌ Только через migrations |
| Django migrations | ✅ Тестируем здесь | ⚠️ После проверки локально |
| Seed данных | ✅ Свободно | ❌ Только для прода |
| DELETE запросы | ✅ Свободно | 🛑 **ЗАПРЕЩЕНО вручную** |
| Загрузка медиа | ✅ В apps/api/media | ❌ Только через Django admin |
| Чтение данных | ✅ Всегда | ✅ Разрешено |
| Тестирование API | ✅ Основное место | ⚠️ Для проверки багов |

---


### ❌ ЗАПРЕЩЕНО без явного подтверждения:

- `Model.objects.all().delete()`
- `Model.objects.filter(...).delete()`
- `cloudinary.api.delete_resources(...)`
- `DROP TABLE`, `TRUNCATE`
- Любые скрипты с DELETE/DROP в названии

### ✅ ОБЯЗАТЕЛЬНО перед выполнением:

```bash
# 1. Проверить какая БД используется
docker compose exec api python -c "
from django.conf import settings
db_host = settings.DATABASES['default'].get('HOST', 'localhost')
print('🗄️  Database:', db_host)
if 'neon' in db_host:
    print('⚠️  WARNING: PRODUCTION DATABASE!')
    print('❌ Деструктивные операции ЗАПРЕЩЕНЫ')
else:
    print('✅ Локальная БД - можно работать')
"

# 2. Сделать бэкап (если продакшн)
# Neon: автобэкапы в консоли dashboard.neon.tech
# Локально: pg_dump

# 3. Протестировать на копии данных
# Создать тестовую БД с дампом продакшн данных

# 4. Запустить с --dry-run (если поддерживается)
python manage.py your_command --dry-run

# 5. Получить явное подтверждение от разработчика
```

---


### Локальное хранилище (разработка)

```env
DJANGO_MEDIA_STORAGE=local
```

**Поведение:**
- Файлы сохраняются в `apps/api/media/experiences/%Y/%m/`
- URL: `http://localhost:8000/media/experiences/...`
- Удаление: файлы удаляются физически с диска

**Команды:**
```bash
# Просмотр загруженных файлов
ls -lah apps/api/media/experiences/

# Очистка (безопасно)
rm -rf apps/api/media/experiences/*
```

### Cloudinary (продакшн)

```env
DJANGO_MEDIA_STORAGE=cloudinary
CLOUDINARY_URL=cloudinary://...
CLOUDINARY_FOLDER=expera-dev  # или expera для прода
```

**Поведение:**
- Файлы загружаются в Cloudinary с префиксом `{FOLDER}/experiences/...`
- URL: `https://res.cloudinary.com/dreo48vwh/image/upload/...`
- Удаление: файлы удаляются из Cloudinary (НЕОБРАТИМО!)

**Сигналы автоудаления:**
```python
# apps/api/catalog/signals.py
# При удалении ExperienceMedia → файл удаляется из Cloudinary
# При замене файла → старый файл удаляется из Cloudinary
```

**⚠️ ВНИМАНИЕ:**
- Cloudinary НЕ имеет корзины по умолчанию (Free tier)
- Удаление файлов **необратимо** без версионирования
- Используйте локальное хранилище для экспериментов

---


### Локально → Продакшн (безопасно)

**Схема БД:**
```bash
# 1. Создать миграции локально
docker compose exec api python manage.py makemigrations

# 2. Протестировать локально
docker compose exec api python manage.py migrate

# 3. Закоммитить миграции
git add apps/api/*/migrations/
git commit -m "feat: add new fields to Experience model"

# 4. Задеплоить на Render
git push origin main
# Render автоматически применит миграции
```

**Медиа файлы:**
```bash
# 1. Подключиться к продакшн БД + Cloudinary
# В .env установить DATABASE_URL и CLOUDINARY_*

# 2. Запустить миграцию (ТОЛЬКО после проверки!)
docker compose exec api python manage.py migrate_media_to_cloudinary --dry-run

# 3. Убедиться что всё правильно
# 4. Запустить без --dry-run
docker compose exec api python manage.py migrate_media_to_cloudinary

# 5. Вернуться на локальное окружение!
```

### Продакшн → Локально (для тестирования)

**Дамп БД:**
```bash
# Через Neon Console: скачать dump
# Или через pg_dump:
pg_dump $PROD_DATABASE_URL > prod_dump.sql

# Восстановить локально
docker compose exec -T postgres psql -U gifts -d gifts < prod_dump.sql
```

**Медиа файлы:**
```bash
# Скачать из Cloudinary (вручную или API)
# Поместить в apps/api/media/experiences/
```

---

## Продакшн деплой (Render)

**Environment Variables на Render:**

```
DATABASE_URL=postgresql://...neon.tech/neondb
DJANGO_DEBUG=0  # ОБЯЗАТЕЛЬНО False на проде!
DJANGO_ALLOWED_HOSTS=expera-dev.onrender.com
DJANGO_MEDIA_STORAGE=cloudinary
CLOUDINARY_URL=cloudinary://...
CLOUDINARY_FOLDER=expera  # без -dev для прода
```

**После деплоя автоматически:**
1. Применяются миграции
2. Собираются статические файлы
3. Перезапускается сервис

**Проверка:**
```bash
# Логи деплоя
https://dashboard.render.com/web/srv-xxx/logs

# Health check
curl https://expera-dev.onrender.com/api/health/
```

---


### Вопрос: Как узнать к какой БД я подключен?

```bash
# Самый надёжный способ — посмотреть, что Django реально использует:
docker compose exec api python -c "
from django.conf import settings
db = settings.DATABASES['default']
print('ENGINE:', db.get('ENGINE'))
print('HOST:', db.get('HOST'))
print('PORT:', db.get('PORT'))
print('NAME:', db.get('NAME'))
"

# Типовые признаки:
# - локальный docker-compose Postgres: HOST=postgres
# - Neon: HOST содержит neon.tech (и DATABASE_URL задан)
```

### Вопрос: Файлы не загружаются

```bash
# Проверить текущее хранилище
docker compose exec api python -c "
from django.conf import settings
backend = settings.STORAGES.get('default', {}).get('BACKEND', 'FileSystemStorage')
print('Media backend:', backend)
"

# Если FileSystemStorage → локально
# Если MediaCloudinaryStorage → Cloudinary
```

### Вопрос: Cloudinary отдаёт 404

```bash
# Проверить credentials
docker compose exec api python -c "
import cloudinary
try:
    result = cloudinary.api.ping()
    print('✅ Cloudinary OK')
except Exception as e:
    print('❌ Error:', e)
"
```

### Вопрос: Миграции не применяются

```bash
# Проверить состояние
docker compose exec api python manage.py showmigrations

# Применить вручную
docker compose exec api python manage.py migrate

# Откатить (если что-то сломалось)
docker compose exec api python manage.py migrate catalog 0003  # к конкретной миграции
```

---


### ✅ ДО (правильно):

1. **Разработка:** Локальная БД + локальные файлы
2. **Тестирование:** Дамп продакшн данных в локальную БД
3. **Миграции:** Сначала локально, потом через Django migrations на прод
4. **Бэкапы:** Перед любыми изменениями схемы или удалением данных
5. **Проверка:** Явно смотреть на DATABASE_URL перед запуском команд

### ❌ ПОСЛЕ (неправильно):

1. ~~Подключаться к продакшн БД для экспериментов~~
2. ~~Выполнять DELETE без подтверждения~~
3. ~~Удалять файлы из Cloudinary без бэкапа~~
4. ~~Предполагать что работаем локально без проверки~~
5. ~~Запускать деструктивные скрипты на продакшн данных~~

---

## См. также

- [WORKFLOW_PRINCIPLES.md](WORKFLOW_PRINCIPLES.md) - общие принципы работы
- [TECHDEBT.md](../TECHDEBT.md) - известные проблемы
