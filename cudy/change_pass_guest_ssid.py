import requests
import os
from dotenv import load_dotenv
import re
import time
import hashlib
from bs4 import BeautifulSoup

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


if __name__ == "__main__":
    admin_pw = os.getenv("CUDYPASS")
    s = login(admin_pw)

    ssid24 = "SECTOR-2.4G"
    ssid5 = "SECTOR-5G"
    key24 = key5 = "00000000"

    set_guest_wifi(s, ssid24, key24, ssid5, key5)