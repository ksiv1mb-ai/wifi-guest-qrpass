# WiFi Guest QR Pass

<div align="center">

[🇬🇧 English](#english) · [🇷🇺 Русский](#русский)

</div>

---

## English

Automated guest Wi-Fi credential rotation with QR code generation for **MikroTik** and **Cudy** routers.

Generates secure random passwords, pushes them to the router, and produces a kiosk-ready HTML page with QR codes for both 2.4 GHz and 5 GHz bands.

### Features

- 🔐 Secure random password generation (letters + digits)
- 📡 Simultaneous 2.4 GHz and 5 GHz guest Wi-Fi configuration
- 📱 QR codes embedded as base64 in a responsive HTML page
- 🔄 HTML page auto-refreshes every 5 minutes (ideal for Fully Kiosk Browser)
- 🖥️ Dark-themed, responsive card layout for dual-band display

### Supported Routers

| Router | Method | Module |
|--------|--------|--------|
| MikroTik | SSH (RouterOS API) | `paramiko` |
| Cudy | HTTP API (LuCI web interface) | `requests` + `BeautifulSoup` |

### Project Structure

```
.
├── mikrotik/
│   ├── mikrotik_qrpass.py    # MikroTik SSH automation
│   └── .env                  # Credentials (MIKROTIK_IP, MIKROTIK_USER, MIKROTIK_PASSWORD)
├── cudy/
│   ├── cudy_qrpass.py        # Cudy HTTP API automation
│   ├── temp.html             # Reference request snippet
│   └── .env                  # Credentials (CUDYIP, CUDYPASS)
└── README.md
```

### Prerequisites

- Python 3.9+
- `paramiko` (MikroTik only)
- `requests`, `beautifulsoup4`, `qrcode` (Cudy only, also used by MikroTik for QR generation)

### Installation

```bash
pip install paramiko qrcode pillow requests beautifulsoup4 python-dotenv
```

### Usage

#### MikroTik

1. Copy and edit `.env`:

```ini
MIKROTIK_IP=192.168.88.1
MIKROTIK_USER=madmin
MIKROTIK_PASSWORD=your_password
```

2. Run:

```bash
cd mikrotik
python mikrotik_qrpass.py
```

#### Cudy

1. Copy and edit `.env`:

```ini
CUDYIP=192.168.10.1
CUDYPASS=your_admin_password
```

2. Run:

```bash
cd cudy
python cudy_qrpass.py
```

### Output

Both scripts produce `index.html` in their respective directories. Open this file in a browser or kiosk device to display the QR codes.

### How It Works

1. Generates two random passwords (one shared for both bands, or separate if configured).
2. Connects to the router and updates the WPA2 pre-shared key(s).
3. Generates QR codes in `WIFI:` format for easy phone scanning.
4. Writes a self-contained HTML page with embedded QR images.

### Configuration

Edit the constants at the top of each script:

| Setting | Description |
|---------|-------------|
| `SSID_2G` / `SSID_5G` | Wi-Fi network names |
| `PROFILE_2G_NAME` / `PROFILE_5G_NAME` | MikroTik security profile names |
| `HTML_OUTPUT_PATH` | Output HTML file name |

### License

MIT

---

## Русский

Автоматическая ротация паролей гостевого Wi-Fi с генерацией QR-кодов для роутеров **MikroTik** и **Cudy**.

Генерирует надёжные случайные пароли, применяет их на роутере и создаёт HTML-страницу с QR-кодами для диапазонов 2.4 GHz и 5 GHz, готовую к отображению на киоске.

### Возможности

- 🔐 Генерация стойких случайных паролей (буквы + цифры)
- 📡 Одновременная настройка гостевого Wi-Fi 2.4 GHz и 5 GHz
- 📱 QR-коды в формате base64, встроенные в адаптивную HTML-страницу
- 🔄 Автообновление HTML-страницы каждые 5 минут (идеально для Fully Kiosk Browser)
- 🖥️ Тёмная тема, адаптивная карточная раскладка для двухдиапазонного отображения

### Поддерживаемые роутеры

| Роутер | Метод | Модуль |
|--------|-------|--------|
| MikroTik | SSH (RouterOS API) | `paramiko` |
| Cudy | HTTP API (веб-интерфейс LuCI) | `requests` + `BeautifulSoup` |

### Структура проекта

```
.
├── mikrotik/
│   ├── mikrotik_qrpass.py    # Автоматизация MikroTik по SSH
│   └── .env                  # Учётные данные (MIKROTIK_IP, MIKROTIK_USER, MIKROTIK_PASSWORD)
├── cudy/
│   ├── cudy_qrpass.py        # Автоматизация Cudy через HTTP API
│   ├── temp.html             # Пример запроса для отладки
│   └── .env                  # Учётные данные (CUDYIP, CUDYPASS)
└── README.md
```

### Требования

- Python 3.9+
- `paramiko` (только для MikroTik)
- `requests`, `beautifulsoup4`, `qrcode` (для Cudy, также используется MikroTik для генерации QR)

### Установка

```bash
pip install paramiko qrcode pillow requests beautifulsoup4 python-dotenv
```

### Использование

#### MikroTik

1. Скопируйте и отредактируйте `.env`:

```ini
MIKROTIK_IP=192.168.88.1
MIKROTIK_USER=madmin
MIKROTIK_PASSWORD=ваш_пароль
```

2. Запустите:

```bash
cd mikrotik
python mikrotik_qrpass.py
```

#### Cudy

1. Скопируйте и отредактируйте `.env`:

```ini
CUDYIP=192.168.10.1
CUDYPASS=ваш_пароль_администратора
```

2. Запустите:

```bash
cd cudy
python cudy_qrpass.py
```

### Результат

Оба скрипта создают `index.html` в своих директориях. Откройте этот файл в браузере или на устройстве-киоске для отображения QR-кодов.

### Как это работает

1. Генерируются случайные пароли (один общий для обоих диапазонов или отдельные, если настроено).
2. Подключение к роутеру и обновление ключа WPA2 pre-shared key.
3. Генерация QR-кодов в формате `WIFI:` для удобного сканирования телефоном.
4. Запись самодостаточной HTML-страницы со встроенными изображениями QR-кодов.

### Конфигурация

Отредактируйте константы в начале каждого скрипта:

| Параметр | Описание |
|----------|----------|
| `SSID_2G` / `SSID_5G` | Имена Wi-Fi сетей |
| `PROFILE_2G_NAME` / `PROFILE_5G_NAME` | Имена профилей безопасности MikroTik |
| `HTML_OUTPUT_PATH` | Имя выходного HTML-файла |

### Лицензия

MIT
