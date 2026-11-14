import requests
import os
from dotenv import load_dotenv
import re
import time
import hashlib
from bs4 import BeautifulSoup
import string
import secrets
import base64
from io import BytesIO
import qrcode

load_dotenv()

BASE = f'http://{os.getenv("CUDYIP")}'
USER = "admin"
TZ = "Europe/Moscow"

GUEST = "/cgi-bin/luci/admin/network/wireless/guest"
RESTART = "/cgi-bin/luci/admin/servicectl/restart/guest,firewall"
HDR = {"X-Requested-With": "XMLHttpRequest"}

F_SSID_24 = "cbid.wireless.wlan02.ssid"
F_KEY_24 = "cbid.wireless.wlan02.key"
F_SSID_5 = "cbid.wireless.wlan12.ssid"
F_KEY_5 = "cbid.wireless.wlan12.key"

# Путь к HTML-файлу, который открыт в Fully Kiosk Browser
HTML_OUTPUT_PATH = "index.html"

def sha256(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def hidden(html: str, name: str) -> str:
    m = re.search(rf'name="{name}"[^>]*value="([^"]*)"', html)
    return m.group(1) if m else ""


def login(admin_password: str) -> requests.Session:
    
    s = requests.Session()
    page = s.get(f"{BASE}/cgi-bin/luci/").text
    salt, token = hidden(page, "salt"), hidden(page, "token")

    pwd = sha256(admin_password + salt)
    if token:
        pwd = sha256(pwd + token)

    r = s.post(f"{BASE}/cgi-bin/luci/", allow_redirects=False, data={
        "_csrf": hidden(page, "_csrf"),
        "token": token,
        "salt": salt,
        "zonename": TZ,
        "timeclock": str(int(time.time())),
        "luci_language": "auto",
        "luci_username": USER,
        "luci_password": pwd,
    })
    if r.status_code != 302 or "sysauth" not in s.cookies.get_dict():
        raise RuntimeError(f"Вход не удался (status {r.status_code})")
    return s


def read_form(s: requests.Session, path: str):
    r = s.get(f"{BASE}{path}", headers=HDR)
    r.raise_for_status()
    form = BeautifulSoup(r.text, "html.parser").find("form")
    if form is None:
        raise RuntimeError("Форма не найдена (сессия истекла?)")
    fields = {}
    for el in form.find_all(["input", "select", "textarea"]):
        name = el.get("name")
        if not name:
            continue
        typ = el.get("type", el.name)
        if typ in ("checkbox", "radio"):
            if el.has_attr("checked"):
                fields[name] = el.get("value", "1")
        elif el.name == "select":
            opt = el.find("option", selected=True) or el.find("option")
            fields[name] = opt.get("value", "") if opt else ""
        elif el.name == "textarea":
            fields[name] = el.text
        else:
            fields[name] = el.get("value", "")
    return form.get("action") or path, fields

def restart_services(s, token):
    r = s.post(f"{BASE}{RESTART}", data={"token": token}, headers=HDR,
               allow_redirects=False)
    print("RESTART status:", r.status_code, r.text[:200])
    return r

def set_guest_wifi(s, ssid24, key24, ssid5, key5):
    print(time.strftime("%d-%mS-%Y %H:%M:%S"))
    for k in (key24, key5):
        if not 8 <= len(k) <= 63:
            raise ValueError("Пароль WPA должен быть от 8 до 63 символов")
    for v in (ssid24, ssid5):
        if not 1 <= len(v.encode()) <= 32:
            raise ValueError("SSID должен быть от 1 до 32 байт")

    # 1. сохранить настройки
    action, fields = read_form(s, GUEST)
    fields.update({
        F_SSID_24: ssid24, F_KEY_24: key24,
        F_SSID_5: ssid5, F_KEY_5: key5,
        "timeclock": str(int(time.time())),
    })
    r = s.post(f"{BASE}{action}", data=fields, headers=HDR, allow_redirects=False)
    print("SAVE status:", r.status_code)

    # 2. применить: перезапуск guest + firewall
    r = restart_services(s, fields["token"])
    if r.status_code not in (200, 204, 302):
        # токен мог измениться после сохранения: берём свежий из формы
        _, fresh = read_form(s, GUEST)
        r = restart_services(s, fresh["token"])

    # 3. проверка по SSID
    time.sleep(5)
    _, now = read_form(s, GUEST)
    ok = now.get(F_SSID_24) == ssid24 and now.get(F_SSID_5) == ssid5
    print("SSID в конфиге совпадают:", ok)
    return ok

def generate_password(length=12):
    """Генерация случайного устойчивого пароля из букв и цифр."""
    chars = string.ascii_letters + string.digits
    return ''.join(secrets.choice(chars) for _ in range(length))

def generate_qr_base64(ssid, password):
    """Генерация QR-кода и перевод его в base64 строку для HTML."""
    wifi_data = f"WIFI:S:{ssid};T:WPA;P:{password};;"
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(wifi_data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    
    buffered = BytesIO()
    img.save(buffered, format="PNG") # pyright: ignore
    img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{img_str}"

def update_html_page(qr_2g_b64, qr_5g_b64, ssid_2g, ssid_5g):
    """Запись готовой HTML-страницы со встроенными картинками."""
    html_content = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta http-equiv="refresh" content="300">
    <title>Wi-Fi Access</title>
    <style>
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}
        html, body {{
            width: 100%;
            height: 100vh;
            overflow: hidden;
            background-color: #0f172a;
            color: #f8fafc;
            font-family: system-ui, -apple-system, sans-serif;
        }}
        body {{
            display: flex;
            justify-content: center;
            align-items: center;
            gap: clamp(10px, 2vmin, 30px);
            padding: clamp(10px, 2vmin, 20px);
            flex-wrap: wrap;
        }}
        .card {{
            background: #1e293b;
            border: 2px solid #334155;
            border-radius: clamp(12px, 2vmin, 24px);
            padding: clamp(12px, 2.5vmin, 24px);
            text-align: center;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.5);
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            flex: 1 1 280px;
            max-width: 45%;
            max-height: 90vh;
        }}
        .card h2 {{
            font-size: clamp(16px, 3.5vmin, 28px);
            color: #38bdf8;
            margin-bottom: 4px;
            word-break: break-all;
        }}
        .card p {{
            color: #94a3b8;
            font-size: clamp(12px, 2vmin, 16px);
            margin-bottom: clamp(8px, 1.5vmin, 16px);
        }}
        .qr-wrapper {{
            background: #ffffff;
            padding: clamp(8px, 1.5vmin, 14px);
            border-radius: clamp(8px, 1.5vmin, 16px);
            display: flex;
            justify-content: center;
            align-items: center;
            max-width: 100%;
        }}
        .qr-wrapper img {{
            width: auto;
            height: auto;
            max-width: clamp(140px, 35vmin, 260px);
            max-height: clamp(140px, 35vmin, 260px);
            object-fit: contain;
            display: block;
        }}
        @media (max-aspect-ratio: 1/1) {{
            .card {{
                max-width: 90%;
                max-height: 44vh;
            }}
            .qr-wrapper img {{
                max-width: clamp(120px, 25vh, 200px);
                max-height: clamp(120px, 25vh, 200px);
            }}
        }}
    </style>
</head>
<body>
    <div class="card">
        <h2>{ssid_2g}</h2>
        <p>Диапазон: 2.4 GHz</p>
        <div class="qr-wrapper">
            <img src="{qr_2g_b64}" alt="2.4GHz Wi-Fi QR">
        </div>
    </div>
    <div class="card">
        <h2>{ssid_5g}</h2>
        <p>Диапазон: 5 GHz</p>
        <div class="qr-wrapper">
            <img src="{qr_5g_b64}" alt="5GHz Wi-Fi QR">
        </div>
    </div>
</body>
</html>
"""
    with open(HTML_OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"Файл {HTML_OUTPUT_PATH} успешно обновлен!")

if __name__ == "__main__":
    admin_pw = os.getenv("CUDYPASS")
    ssid24 = "SECTOR-2.4G"
    ssid5 = "SECTOR-5G"
    key24 = key5 = generate_password()

    try:
        if admin_pw != None:
            s = login(admin_pw)
            set_guest_wifi(s, ssid24, key24, ssid5, key5)
            
            qr_2g = generate_qr_base64(ssid24, key24)
            qr_5g = generate_qr_base64(ssid5, key5)

            update_html_page(qr_2g, qr_5g, ssid24, ssid5)
    
    except Exception as e:
        print(f"Ошибка при исполнении: {e}")