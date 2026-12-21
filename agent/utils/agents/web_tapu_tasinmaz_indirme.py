from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException,NoAlertPresentException,NoSuchWindowException,WebDriverException,StaleElementReferenceException,TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.alert import Alert
from selenium.webdriver.common.keys import Keys


import time
import pandas as pd
import getpass
import traceback
import os
import requests
import argparse

DJANGO_BASE = os.getenv("DJANGO_BASE", "http://localhost:8000/api")
AGENT_TOKEN = "__AGENT_TOKEN__"

def update(task_id, status, log=None):
    try:
        requests.post(
            f"{DJANGO_BASE}/agent/update_agent_task/",
            json={"task_id": task_id, "status": status, "log": log},
            headers={"X-Agent-Token": AGENT_TOKEN},
            timeout=5,
        )
    except Exception:
        pass

def is_browser_closed_error(exception):
    """Kullanıcının tarayıcı penceresini manuel kapatıp kapatmadığını tespit eder."""
    if isinstance(exception, NoSuchWindowException):
        return True
    if isinstance(exception, WebDriverException):
        mesaj = str(exception).lower()
        kapatma_isaretleri = [
            "no such window",
            "target window already closed",
            "web view not found",
            "chrome not reachable",
            "disconnected: not connected to devtools",
        ]
        return any(isaret in mesaj for isaret in kapatma_isaretleri)
    return False

def sayfa_hazir_mi(driver):
    """Aktif frame'deki sayfa tamamen yüklendi ve bekleyen ASP.NET AJAX / jQuery isteği yok mu?"""
    return driver.execute_script("""
        if (document.readyState !== 'complete') return false;
        try {
            if (window.Sys && Sys.WebForms && Sys.WebForms.PageRequestManager) {
                var prm = Sys.WebForms.PageRequestManager.getInstance();
                if (prm && prm.get_isInAsyncPostBack()) return false;
            }
        } catch (e) {}
        if (window.jQuery && jQuery.active > 0) return false;
        return true;
    """)

def postback_bitmesini_bekle(driver, eski_element, timeout=30):
    """
    Bir butona tıkladıktan sonra çağrılır.
    1) Tıklanan element stale olana kadar bekler (sayfa yeniden yüklendi = postback gerçekleşti)
    2) Yeni sayfa tamamen hazır olana kadar bekler.
    Async (UpdatePanel) postback'te element stale olmayabilir; bu durumda 1. adım
    zaman aşımına düşer ve yalnızca 2. adımla devam edilir.
    """
    try:
        WebDriverWait(driver, timeout).until(EC.staleness_of(eski_element))
    except TimeoutException:
        pass
    WebDriverWait(driver, timeout).until(sayfa_hazir_mi)

def run_bot(username, password, file_name, task_id):
    update(str(task_id), "in_progress")

    error_list = []

    url = "https://webtapu.tkgm.gov.tr"
    
    options = Options()
    options.debugger_address = "127.0.0.1:9222"

    driver = webdriver.Chrome(options=options)
    kullanici_sekmesi = driver.current_window_handle
    driver.switch_to.new_window("tab")
    wait = WebDriverWait(driver, 10)

    error_list = []

    try:
        driver.get(url)

        giris_button = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//a[contains(@class,'login-btn')][.//span[contains(normalize-space(.),'KURUMSAL GİRİŞ')]]")
        ))
        driver.execute_script("arguments[0].click();", giris_button)

        sirket_button = wait.until(EC.presence_of_element_located((By.ID, "pills-sirket-tab")))
        sirket_button.click()
        
        e_devlet_button = wait.until(EC.presence_of_element_located((By.CLASS_NAME, "btn-auth")))
        e_devlet_button.click()

        tc_input = wait.until(EC.element_to_be_clickable((By.ID, "tridField")))
        tc_input.click()
        tc_input.send_keys("19531696224")

        password_input = wait.until(EC.element_to_be_clickable((By.ID, "egpField")))
        password_input.click()
        password_input.send_keys("Cebu.5351")

        
        time.sleep(5)


        update(str(task_id), "completed")
    except Exception as e:
        if is_browser_closed_error(e):
            update(str(task_id), "rejected", log="Kullanıcı tarayıcıyı kapattı.")
        else:
            update(str(task_id), "rejected", log=traceback.format_exc())
    finally:
        try:
            driver.close()                        
            driver.switch_to.window(kullanici_sekmesi)
        except Exception:
            pass


    return error_list

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--file", required=True)
    parser.add_argument("--task-id", required=True)
    args = parser.parse_args()

    error_list = run_bot(args.username, args.password, args.file, args.task_id)

    update(args.task_id, "completed")



