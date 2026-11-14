import string
import secrets
import base64
from io import BytesIO
import qrcode
import paramiko
import os
from dotenv import load_dotenv
import time

load_dotenv()

# ================= НАСТРОЙКИ =================
MIKROTIK_IP = os.getenv('MIKROTIK_IP')
MIKROTIK_PORT = 22
MIKROTIK_USER = os.getenv('MIKROTIK_USER')
MIKROTIK_PASSWORD = os.getenv('MIKROTIK_PASSWORD')  # Или используйте key_filename="/path/to/id_rsa"

# Имена Wi-Fi сетей (SSID)
SSID_2G = "MikroTik_2.4G"
SSID_5G = "MikroTik_5G"

# Имена профилей безопасности в MikroTik (для v6/v7 wireless)
PROFILE_2G_NAME = "default"  
PROFILE_5G_NAME = "default"  # Если для 5G отдельный профиль, укажите его (например, "sec_5g")

# Путь к HTML-файлу, который открыт в Fully Kiosk Browser
HTML_OUTPUT_PATH = "index.html"
# =============================================


def generate_password(length=12):
    """Генерация случайного устойчивого пароля из букв и цифр."""
    chars = string.ascii_letters + string.digits
    return ''.join(secrets.choice(chars) for _ in range(length))


def update_mikrotik_passwords(pass_2g, pass_5g):
    """Подключение к MikroTik по SSH и обновление wpa2-pre-shared-key."""
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    print(time.strftime("%d-%m-%Y %I:%M:%S %p"))
    print(f"Подключение к MikroTik {MIKROTIK_IP}...")
    ssh.connect(
        hostname=MIKROTIK_IP, # type: ignore
        port=MIKROTIK_PORT,
        username=MIKROTIK_USER,
        password=MIKROTIK_PASSWORD,
        timeout=10
    )

    if PROFILE_2G_NAME == PROFILE_5G_NAME:
        cmd = f'/interface wireless security-profiles set [find name="{PROFILE_2G_NAME}"] wpa2-pre-shared-key="{pass_2g}" wpa-pre-shared-key="{pass_2g}"'
        ssh.exec_command(cmd)
    else:
        cmd_2g = f'/interface wireless security-profiles set [find name="{PROFILE_2G_NAME}"] wpa2-pre-shared-key="{pass_2g}" wpa-pre-shared-key="{pass_2g}"'
        cmd_5g = f'/interface wireless security-profiles set [find name="{PROFILE_5G_NAME}"] wpa2-pre-shared-key="{pass_5g}" wpa-pre-shared-key="{pass_5g}"'
        ssh.exec_command(cmd_2g)
        ssh.exec_command(cmd_5g)

    ssh.close()
    print("Пароли на MikroTik успешно обновлены!")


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
    img.save(buffered, format="PNG") # type: ignore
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
    new_pass_2g = new_pass_5g = generate_password()
    # new_pass_5g = generate_password() if PROFILE_2G_NAME != PROFILE_5G_NAME else new_pass_2g

    try:
        update_mikrotik_passwords(new_pass_2g, new_pass_5g)
        
        qr_2g = generate_qr_base64(SSID_2G, new_pass_2g)
        qr_5g = generate_qr_base64(SSID_5G, new_pass_5g)

        update_html_page(qr_2g, qr_5g, SSID_2G, SSID_5G)
        
    except Exception as e:
        print(f"Ошибка при исполнении: {e}")