'''
import selenium.webdriver as webdriver
from selenium.webdriver.chrome.service import Service  # Fix: Import class 'Service' (capital S), not module 'service'
from selenium.webdriver.chrome.options import Options
import time

def scrape_website(url):
    print("launching chrome browser")
    chrome_driver_path = "./chromedriver"  # Verify this file exists (ARM64 for Mac M4)
    options = Options()
    service = Service(chrome_driver_path)  # Fix: Instantiate Service directly (no 'service.Service')
    driver = webdriver.Chrome(service=service, options=options)  # Now passes valid service object

    try:
        driver.get(url)
        print("Website opened successfully")
        time.sleep(10)  # Wait for dynamic content to load
        html = driver.page_source
        return html
    finally:
        driver.quit()
'''

# ------------------------------------------------------------
# scrape.py  –  100 % Bright-Data-free, robust proxy + hCaptcha
# ------------------------------------------------------------
import time
import random
import threading
from typing import List

import requests
from bs4 import BeautifulSoup

# ---------- 1. Stealth Chrome ----------
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# ---------- 2. hCaptcha solver ----------
try:
    from hcaptcha_challenger import install as hcaptcha_install
    from hcaptcha_challenger import Challenger
    _HCAPTCHA_AVAILABLE = True
    hcaptcha_install()          # one-time download (~200 MB)
except Exception as e:
    print("hcaptcha-challenger not available (optional):", e)
    _HCAPTCHA_AVAILABLE = False

# ------------------------------------------------------------
# ---------- 3. Reliable free-proxy pool ----------
# ------------------------------------------------------------

PROXY_APIS = [
    "https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=5000&country=all&ssl=yes&anonymity=elite",
    "https://www.proxy-list.download/api/v1/get?type=http",
    "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
]

PROXIES: List[str] = []


def _test_proxy(proxy: str, timeout: float = 3.0) -> bool:
    try:
        resp = requests.get(
            "https://httpbin.org/ip",
            proxies={"http": proxy, "https": proxy},
            timeout=timeout,
        )
        return resp.status_code == 200
    except Exception:
        return False


def _load_proxies() -> None:
    global PROXIES
    seen = set()

    for api in PROXY_APIS:
        if len(PROXIES) >= 10:      # stop early if we have enough
            break
        try:
            txt = requests.get(api, timeout=12).text
            candidates = [
                line.strip()
                for line in txt.splitlines()
                if line.strip() and ":" in line
            ]
            random.shuffle(candidates)

            lock = threading.Lock()
            good = []

            def worker(p):
                if _test_proxy(p):
                    with lock:
                        good.append(p)

            threads = []
            for p in candidates[:40]:
                t = threading.Thread(target=worker, args=(p,), daemon=True)
                t.start()
                threads.append(t)

            for t in threads:
                t.join(timeout=5)

            for p in good:
                if p not in seen:
                    seen.add(p)
                    PROXIES.append(p)

        except Exception as exc:
            print(f"Proxy API failed ({api}): {exc}")

    print(f"Loaded {len(PROXIES)} **working** free proxies")
    if not PROXIES:
        print("No proxies – scraper will run without proxy (still stealthy)")


# Load once at import time
_load_proxies()


# ------------------------------------------------------------
def _solve_hcaptcha_if_present(driver) -> bool:
    if not _HCAPTCHA_AVAILABLE:
        return False
    try:
        driver.find_element(By.CSS_SELECTOR, "iframe[src*='hcaptcha']")
    except Exception:
        return False

    print("hCaptcha detected – running local ML solver...")
    try:
        challenger = Challenger(driver)
        token = challenger.solve()
        if token:
            driver.execute_script(
                "document.getElementById('h-captcha-response').innerHTML = arguments[0];",
                token,
            )
            driver.execute_script("document.querySelector('form').submit();")
            time.sleep(2)
            return True
    except Exception as exc:
        print("hCaptcha solve failed:", exc)
    return False


# ------------------------------------------------------------
def scrape_website(website: str) -> str:
    print("\nLaunching stealth Chrome...")

    options = uc.ChromeOptions()
    options.headless = True
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")

    if PROXIES:
        proxy = random.choice(PROXIES)
        options.add_argument(f"--proxy-server={proxy}")
        print(f"Using proxy: {proxy}")

    driver = uc.Chrome(options=options)
    wait = WebDriverWait(driver, 15)

    try:
        driver.get(website)
        print("Page loading…")
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        time.sleep(3)

        _solve_hcaptcha_if_present(driver)

        return driver.page_source

    except TimeoutException:
        print("Timeout")
        return ""
    except Exception as e:
        print("Error:", e)
        return ""
    finally:
        driver.quit()


# ------------------------------------------------------------
def extract_body_content(html_content: str) -> str:
    soup = BeautifulSoup(html_content, "html.parser")
    body = soup.body
    return str(body) if body else ""


def clean_body_content(body_content: str) -> str:
    soup = BeautifulSoup(body_content, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    lines = (line.strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def split_dom_content(dom_content: str, max_length: int = 6000) -> list[str]:
    return [
        dom_content[i: i + max_length]
        for i in range(0, len(dom_content), max_length)
    ]