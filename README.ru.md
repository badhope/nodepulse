<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse logo" width="112">
</p>

<h1 align="center">NodePulse</h1>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.en.md">English</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <b>Русский</b>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="Сайт онлайн" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-c45a38?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="Refresh nodes" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="https://nodepulse.pages.dev/"><img alt="Cloudflare Pages" src="https://img.shields.io/badge/host-Cloudflare%20Pages-f38020?style=flat-square&logo=cloudflare&logoColor=white"></a>
</p>

**NodePulse** каждые 30 минут собирает Clash-ноды из 300+ публичных источников подписок, проверяет каждую ноду через Mihomo и оставляет только живые. Затем он проверяет выходной IP, чистоту, связность 12 сервисов, разблокировку 10 платформ и скорость загрузки, после чего публикует подписки для Clash / Mihomo / sing-box / v2rayN / Shadowrocket / Surge / Loon / Quantumult X / Stash.

Мы не продаём трафик, не рекламируем платные «аэропорты» и не размещаем ноды у себя — просто собираем то, что ещё работает в открытых источниках.

## Онлайн-адреса

| Ресурс | Адрес | Описание |
| --- | --- | --- |
| Сайт | <https://nodepulse.badhope.top/> | Основной сайт на Cloudflare Pages; зеркало <https://nodepulse.pages.dev/> |
| Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` | Группы по реальному региону выхода, с `PROXY` / `AUTO` |
| Лёгкая подписка | `https://nodepulse.badhope.top/clash-lite.yaml` | 30 нод с наименьшей задержкой |
| Приоритет стабильности | `https://nodepulse.badhope.top/clash-stable.yaml` | Живы не менее 2 раундов подряд |
| Приоритет чистоты | `https://nodepulse.badhope.top/clash-pure.yaml` | Оценка чистоты B и выше (≥ 60) |
| AI-доступ | `https://nodepulse.badhope.top/clash-ai.yaml` | ChatGPT полностью + Claude + Gemini |
| Медиа-доступ | `https://nodepulse.badhope.top/clash-media.yaml` | Netflix + Disney+ полностью + YouTube + TikTok |
| Азия | `https://nodepulse.badhope.top/clash-asia.yaml` | Гонконг / Тайвань / Япония / Корея / Сингапур / Макао |
| Быстрый профиль | `https://nodepulse.badhope.top/clash-fast.yaml` | Скорость загрузки ≥ 1.5 MB/s |
| Азия быстрая | `https://nodepulse.badhope.top/clash-asia-fast.yaml` | Азиатские узлы со скоростью загрузки ≥ 1.5 MB/s |
| sing-box | `https://nodepulse.badhope.top/singbox.json` | Готовый конфиг, mixed-вход `127.0.0.1:2080` |
| Универсальный Base64 | `https://nodepulse.badhope.top/v2ray.txt` | v2rayN / Shadowrocket / NekoBox и другие |
| Умная подписка `/sub` | Cloudflare Worker по User-Agent возвращает Clash / Surge / Shadowrocket / Stash / Quantumult X / Loon / sing-box / v2rayN / Xray, можно указать `?format=`; пул перепроверки до 80 нод прошлого раунда. Также поддерживает сравнение двух нод, 12 форматов пользовательского экспорта и 6 шаблонов правил маршрутизации. Также поддерживает пользовательские JS-фильтры и опциональный webhook обновлений. |
| Android APK | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk> | APK с постоянной подписью; инструкция на вкладке «Android» |

## Скриншоты

| Обзор | Ноды |
| --- | --- |
| ![Обзор](docs/screenshots/overview.webp) | ![Ноды](docs/screenshots/nodes.webp) |
| **Регионы** | **Проверка** |
| ![Регионы](docs/screenshots/regions.webp) | ![Проверка](docs/screenshots/check.webp) |
| **Подписки и экспорт** | **Android-клиент** |
| ![Подписки](docs/screenshots/subscribe.webp) | ![Android](docs/screenshots/download.webp) |

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="Мобильный обзор" width="280">
  <br>
  <sub>Адаптивная мобильная вёрстка</sub>
</p>

## Чем отличается

- **Реальные измерения**: каждая нода проверяется запросом к `generate_204` через Mihomo; если регион неясен из названия, он определяется по фактическому выходу. Мы не перепубликуем содержимое источников вслепую.
- **Настоящая диагностика**: у каждой живой ноды есть выходной IP, ISP / ASN, признаки хостинга или прокси, оценка чистоты A–D, связность 12 сервисов, реальная разблокировка 10 платформ (с регионом и уровнем полная/частичная), скорость загрузки одним соединением, история жизни и задержки за 48 раундов, а также отметка, если заявленный регион не совпадает с фактическим.
- **Полная автоматизация**: обновление каждые 30 минут, поиск новых источников каждые 8 часов; весь цикл «сбор → проверка → диагностика → генерация → деплой» выполняется в GitHub Actions и публикуется на Cloudflare Pages, а `main` зеркалируется в GitHub / Gitee / GitCode.
- **Без внешнего сервиса конвертации**: разбор share-ссылок, outbound’ы sing-box и генерация конфигов выполняются локально и в сборщике, и в браузере встроенным открытым движком [submorph](https://github.com/Juwan-Hwang/submorph) (Rust → WebAssembly, MIT).

## Возможности

| Блок | Что делает |
| --- | --- |
| Сбор и очистка | Параллельно забирает репозитории GitHub, прямые веб-подписки и ежедневные статьи; поддерживает Clash YAML, Base64-подписки и share-ссылки `vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic`; удаляет дубли, отбрасывает приватные адреса, нормализует плагины и перечисления. |
| Проверка и отбор | Замер задержки по каждой ноде; регион определяется по фактической стране выхода, а не по названию; есть нижний и верхний лимит на регион; ведётся счётчик `streak`; за раунд сохраняется до 200 нод. |
| Диагностика | Выходной IP / страна, ISP / ASN, тип IP, чистота по fraud-оценке (A/B/C/D), связность 12 сервисов: Google / YouTube / GitHub / ChatGPT / Claude / Gemini / Netflix / Disney+ / TikTok / Spotify / Telegram / X, а также совпадение заявленного региона с реальным. |
| Подписки и экспорт | `clash.yaml`, `clash-lite.yaml`, `clash-stable.yaml`, `clash-pure.yaml`, `clash-ai.yaml`, `clash-media.yaml`, `clash-asia.yaml`, `clash-fast.yaml`, `clash-asia-fast.yaml`, `v2ray.txt`, `shadowrocket.txt`, `surge.conf`, `surfboard.conf`, `quantumultx.conf`, `loon.conf`, `shadowrocket.conf`, `stash.yaml`, `egern.yaml`, `xray.json`, `uri.txt`, `singbox.json`, `proxies.json`; конструктор на странице собирает Clash / Mihomo или sing-box JSON по региону, протоколу, streak, чистоте, разблокировке, ключевым словам и количеству прямо в браузере. |
| Веб-интерфейс | Восемь разделов: обзор, ноды, регионы, проверка, подписки, проверка IP, Android, FAQ; мультивыбор фильтров, готовые сценарии (AI-помощники / стриминг / соцсети / высокая чистота / стабильность / низкая задержка / новые), карточка ноды, полоса жизни за 24 часа, ссылаемые hash-фильтры. |
| Автопоиск | Поиск по репозиториям и коду GitHub, не-GitHub сайты, выдача Bing и внешние ссылки; кандидаты проходят тот же парсер и выборочную проверку Mihomo; остановившиеся или сломанные авто-источники удаляются. |
| Локальный ретест и здоровье источников | В проверке IP появился браузерный ретест сети: 3 замера задержки/джиттера, загрузка 1.5 МБ и отдача 512 КБ напрямую через публичные endpoint’ы Cloudflare, сравнение со средним по пулу и копирование результата; в футере показано здоровье источников и сравнение с прошлым снимком (новые сбои / восстановление / устойчивые сбои); мобильные окна узла, сравнения и QR открываются как нижние панели. |
| Android | Отдельный WebView-клиент v0.14.0: запуск Clash в один тап, системное меню «Поделиться», сохранение пользовательских конфигов, повтор при офлайне и уведомление об обновлении оболочки; с v0.11.0 постоянная подпись. |

## Поток данных

```mermaid
flowchart LR
    A["Публичные источники<br/>300+ GitHub / веб / ежедневные статьи"] --> B["Сбор и очистка<br/>YAML · Base64 · share-ссылки"]
    B --> C["Проверка нод в Mihomo<br/>задержка · жизнь"]
    C --> D["Реальный регион выхода<br/>Cloudflare trace"]
    D --> E["Диагностика нод<br/>выходной IP · чистота · 12 сервисов · 10 разблокировок · скорость"]
    E --> F["Снимок и подписки<br/>data.json · clash*.yaml · singbox.json"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["GitHub Actions<br/>обновление раз в 30 мин · 3 зеркала"]
```

## Быстрый старт

1. Откройте <https://nodepulse.badhope.top/>, нажмите **«Импорт в Clash»** или скопируйте адрес подписки в Clash Verge Rev / Clash Meta for Android / FlClash.
2. Пользователи sing-box могут сразу импортировать <https://nodepulse.badhope.top/singbox.json> или собрать свой конфиг на вкладке «Подписки».
3. На Android скачайте APK на вкладке «Android». WebView-клиент открывает только сайт и загрузки, встроенных конфигов нод в нём нет.

## Локальный запуск

Нужны **Python 3.11+**, **Node.js 18+** (для встроенного движка submorph) и исполняемый **Mihomo**. Каталог `site/vendor/submorph/` уже лежит в репозитории — `npm install` и загрузка конвертера из сети не требуются.

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
```

Основные параметры:

| Параметр | По умолчанию | Описание |
| --- | --- | --- |
| `--project-root` | родительский каталог скрипта | Корень проекта; результаты пишутся в его `site/` |
| `--mihomo` | переменная `MIHOMO_BIN` | Путь к исполняемому файлу Mihomo |
| `--timeout-ms` | `4000` | Таймаут проверки задержки одной ноды |
| `--workers` | `256` | Число параллельных обработчиков |
| `--max-alive` | `200` | Максимум живых нод, которые оставляем |

Если все источники недоступны или ни одна нода не прошла проверку, скрипт сохраняет предыдущую подписку и снимок страницы, завершаясь с ненулевым кодом, а не перезаписывает продакшен пустыми данными.

## Структура проекта

```text
collector/                    сбор, очистка, замеры, диагностика, автопоиск
  collect.py                  основной конвейер сбора и генерация подписок
  outputs.py                  генерация 22 фиксированных артефактов, общие политики/правила и реальные счётчики
  selfcheck.py                пост-проверка (парсинг, политики/правила, количество, совпадение снимка)
  sources_builtin.json        290 встроенных GitHub-источников
  submorph_client.py          постоянный клиент Node/submorph
  version.py                  единый источник версии
  discover.py                 поиск новых источников на GitHub
  discover_web.py             поиск веб- / ежедневных источников
  submorph_bridge.mjs         постоянный Node-мост к встроенному движку
  tests/                      офлайн-юнит-тесты
site/                         статический сайт и сгенерированные файлы
  assets/                     page stylesheet and 8 ordered classic script modules (core/overview/nodes/node/ip/status/custom/shell); index.html references auto-stamped with ?v=<snapshot version>
  vendor/submorph/            встроенный открытый конвертер (MIT, WASM)
  _headers                    кеш- и security-заголовки Cloudflare Pages
android/                      Android WebView-клиент (Gradle + Java)
.github/workflows/            refresh / discover / android / cloudflare deploy
ops/cloudflare-scheduler/    Cloudflare Worker Cron (обновление каждые 30 мин, поиск 3 раза в день)
docs/                         список источников, скриншоты и бренд-материалы
CHANGELOG.md                  история изменений
```

## Документация

- [Список источников](docs/SOURCES.md)
- [История изменений](CHANGELOG.md)
- [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md)
- [MIT License](LICENSE)

## Отказ от ответственности

- Бесплатные публичные ноды крайне нестабильны и могут перестать работать через несколько минут — это нормально, а не поломка.
- Не входите через них в чувствительные аккаунты, не вводите пароли и коды подтверждения, не привязывайте карты и не совершайте платежи.
- Проект предназначен для изучения сетевых инструментов и автоматизации; соблюдайте законы и сетевые правила вашего региона.

## Лицензия

[MIT](LICENSE) © 2026 badhope
