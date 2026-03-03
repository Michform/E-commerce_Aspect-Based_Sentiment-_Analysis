import time
import random
import os
import shutil
import tempfile
import subprocess
import pandas as pd
from pathlib import Path
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


# ==================================================
# CONFIGURATION
# ==================================================
TARGET_URL       = "https://www.trustpilot.com/review/temu.com"
OUTPUT_FILE      = "temu_reviews.csv"
MAX_PAGES        = 100
RESUME_FROM_PAGE = 1      # ← change this after a crash e.g. → 11

# Delay settings (seconds)
DELAY_BETWEEN_PAGES  = (8, 15)    # random range — longer = safer
DELAY_AFTER_BLOCK    = 300        # 5 min cooldown when Trustpilot blocks us
RESTART_EVERY        = 10         # fresh Chrome every N pages


# ==================================================
# CHROME
# ==================================================
def kill_chrome():
    for proc in ("chrome.exe", "chromedriver.exe"):
        try:
            subprocess.run(["taskkill", "/F", "/IM", proc],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except:
            pass
    time.sleep(3)


def fresh_driver():
    """Kill Chrome, wipe all old temp profiles, launch brand-new session."""
    kill_chrome()

    # Delete leftover profile dirs
    tmp = tempfile.gettempdir()
    for entry in os.listdir(tmp):
        if entry.startswith("chrome_profile_temu_"):
            shutil.rmtree(os.path.join(tmp, entry), ignore_errors=True)

    user_data_dir = tempfile.mkdtemp(prefix="chrome_profile_temu_")
    print(f"  📁  New profile: {user_data_dir}")

    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-software-rasterizer")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-background-networking")
    options.add_argument("--disable-sync")
    options.add_argument("--no-first-run")
    options.add_argument("--renderer-process-limit=2")
    options.add_argument(f"--user-data-dir={user_data_dir}")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/121.0.0.0 Safari/537.36"
    )

    service = Service(ChromeDriverManager().install())
    driver  = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"}
    )
    return driver, user_data_dir


# ==================================================
# PAGE LOADING  (with block detection)
# ==================================================
def is_blocked(driver):
    """
    Returns True if Trustpilot is showing a Cloudflare / bot-challenge page.
    These pages have no <article> tags but contain challenge keywords.
    """
    try:
        page_src = driver.page_source.lower()
        block_signals = [
            "checking your browser",
            "cloudflare",
            "just a moment",
            "enable javascript",
            "captcha",
            "access denied",
            "ray id",
        ]
        return any(sig in page_src for sig in block_signals)
    except:
        return False


def open_page(driver, page_number, accept_cookies=False):
    """Load a Trustpilot page. Raises BlockedError if rate-limited."""
    url = TARGET_URL if page_number == 1 else f"{TARGET_URL}?page={page_number}"
    driver.get(url)
    time.sleep(6)

    if is_blocked(driver):
        raise RuntimeError("BLOCKED: Cloudflare challenge detected")

    if accept_cookies:
        try:
            btn = WebDriverWait(driver, 8).until(
                EC.element_to_be_clickable((By.ID, "onetrust-accept-btn-handler"))
            )
            btn.click()
            time.sleep(2)
        except:
            pass

    # Wait for reviews — short timeout so we fail fast, not hang
    WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "article"))
    )
    time.sleep(2)


# ==================================================
# EXTRACTION
# ==================================================
def clean_text(text):
    if not text:
        return None
    text = ' '.join(text.split())
    for suffix in ['... See more', '…See more', '... Read more']:
        if text.endswith(suffix):
            text = text[:-len(suffix)].strip()
    return text or None


def get_rating(article):
    try:
        val = article.find_element(
            By.CSS_SELECTOR, "div[data-service-review-rating]"
        ).get_attribute("data-service-review-rating")
        if val:
            return val
    except:
        pass
    try:
        alt = article.find_element(
            By.CSS_SELECTOR, "img[alt*='out of 5 stars']"
        ).get_attribute("alt")
        return alt.split()[1]
    except:
        pass
    return None


def extract_reviews(driver, page_number, seen_keys):
    articles = driver.find_elements(By.CSS_SELECTOR, "article")
    print(f"  Articles: {len(articles)}")
    page_reviews = []

    for idx, article in enumerate(articles, 1):
        try:
            rating = get_rating(article)

            try:
                title = clean_text(article.find_element(By.CSS_SELECTOR, "h2").text)
            except:
                title = None

            text = None
            try:
                paras = article.find_elements(By.TAG_NAME, "p")
                candidates = [clean_text(p.text) for p in paras
                              if p.text and len(p.text.strip()) > 30]
                if candidates:
                    text = max(candidates, key=len)
            except:
                pass

            try:
                date = article.find_element(By.CSS_SELECTOR, "time").get_attribute("datetime")
            except:
                date = None

            reviewer_name = None
            try:
                reviewer_name = clean_text(
                    article.find_element(
                        By.CSS_SELECTOR, "span[data-consumer-name-typography='true']"
                    ).text
                )
            except:
                pass

            reviewer_location = None
            try:
                reviewer_location = clean_text(
                    article.find_element(
                        By.CSS_SELECTOR, "div[data-consumer-country-typography='true']"
                    ).text
                )
            except:
                pass

            verified = False
            try:
                article.find_element(By.XPATH, ".//*[contains(text(),'Verified')]")
                verified = True
            except:
                pass

            dedup_key = f"{reviewer_name}||{date}||{rating}"
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)

            if text:
                page_reviews.append({
                    'rating': rating, 'title': title, 'text': text,
                    'date': date, 'reviewer_name': reviewer_name,
                    'reviewer_location': reviewer_location,
                    'verified': verified, 'page_number': page_number,
                    'scraped_at': datetime.now().isoformat(),
                })
                print(f"    {idx:3d}: {rating or '?'}★  {reviewer_name or 'Unknown'}")
        except:
            continue

    return page_reviews


# ==================================================
# CSV
# ==================================================
def save_to_csv(reviews, first_page=False):
    df = pd.DataFrame(reviews)
    if first_page and RESUME_FROM_PAGE == 1:
        df.to_csv(OUTPUT_FILE, mode='w', header=True,  index=False, encoding='utf-8')
        print(f"  💾  Fresh CSV: {OUTPUT_FILE}  ({len(reviews)} rows)")
    elif Path(OUTPUT_FILE).exists():
        df.to_csv(OUTPUT_FILE, mode='a', header=False, index=False, encoding='utf-8')
        print(f"  💾  Appended {len(reviews)} rows  →  {OUTPUT_FILE}")
    else:
        df.to_csv(OUTPUT_FILE, mode='w', header=True,  index=False, encoding='utf-8')
        print(f"  💾  Created {OUTPUT_FILE}  ({len(reviews)} rows)")


# ==================================================
# MAIN
# ==================================================
def scrape_temu_reviews():
    print("=" * 60)
    print("TEMU TRUSTPILOT SCRAPER  v6  (rate-limit aware)")
    print("=" * 60)
    print(f"Target:          {TARGET_URL}")
    print(f"Max pages:       {MAX_PAGES}")
    print(f"Resume from:     page {RESUME_FROM_PAGE}")
    print(f"Page delay:      {DELAY_BETWEEN_PAGES[0]}–{DELAY_BETWEEN_PAGES[1]}s")
    print(f"Block cooldown:  {DELAY_AFTER_BLOCK}s ({DELAY_AFTER_BLOCK//60} min)")
    print(f"Chrome restart:  every {RESTART_EVERY} pages")
    print("=" * 60)

    seen_keys          = set()
    total_scraped      = 0
    page_number        = RESUME_FROM_PAGE
    driver             = None
    user_data_dir      = None
    pages_this_session = 0
    consecutive_fails  = 0

    try:
        while page_number <= MAX_PAGES:

            # ── Start or restart Chrome ────────────────────────────
            if driver is None or pages_this_session >= RESTART_EVERY:
                if driver is not None:
                    print(f"\n♻️  Restarting Chrome (page {page_number})…")
                    try:
                        driver.quit()
                    except:
                        pass
                    if user_data_dir:
                        shutil.rmtree(user_data_dir, ignore_errors=True)

                driver, user_data_dir = fresh_driver()
                pages_this_session    = 0
                first_open            = True
                print("  ✅  Chrome ready")
            else:
                first_open = False

            print(f"\n{'='*60}")
            print(f"PAGE {page_number}/{MAX_PAGES}  |  Saved: {total_scraped}")
            print(f"{'='*60}")

            # ── Load page ──────────────────────────────────────────
            loaded = False
            for attempt in range(1, 3):
                try:
                    open_page(driver, page_number, accept_cookies=first_open)
                    first_open = False
                    loaded = True
                    consecutive_fails = 0
                    break

                except RuntimeError as e:
                    # Cloudflare block detected
                    print(f"  🚫  {e}")
                    print(f"  ⏸️   Taking a {DELAY_AFTER_BLOCK//60}-minute break to avoid ban…")
                    try:
                        driver.quit()
                    except:
                        pass
                    if user_data_dir:
                        shutil.rmtree(user_data_dir, ignore_errors=True)

                    # Countdown so you can see it's still alive
                    for remaining in range(DELAY_AFTER_BLOCK, 0, -30):
                        print(f"      ⏳ {remaining}s remaining…")
                        time.sleep(30)

                    driver, user_data_dir = fresh_driver()
                    pages_this_session = 0
                    first_open = True
                    print("  🔄  Resuming after cooldown…")

                except Exception as e:
                    print(f"  ⚠️  Attempt {attempt}/2 failed: {str(e)[:80]}")
                    if attempt == 1:
                        time.sleep(10)
                    else:
                        print("  🔄  Hard restart before final try…")
                        try:
                            driver.quit()
                        except:
                            pass
                        if user_data_dir:
                            shutil.rmtree(user_data_dir, ignore_errors=True)
                        driver, user_data_dir = fresh_driver()
                        pages_this_session = 0
                        try:
                            open_page(driver, page_number, accept_cookies=True)
                            loaded = True
                            consecutive_fails = 0
                        except Exception as e2:
                            consecutive_fails += 1
                            print(f"  ❌  Page {page_number} still failing ({consecutive_fails} in a row).")
                            if consecutive_fails >= 3:
                                print(f"\n⛔  3 consecutive page failures.")
                                print(f"    Trustpilot may have banned this IP for a while.")
                                print(f"    → Wait 30–60 minutes, then restart with:")
                                print(f"      RESUME_FROM_PAGE = {page_number}")
                                return

            if not loaded:
                page_number += 1
                continue

            # ── Extract ────────────────────────────────────────────
            page_reviews = extract_reviews(driver, page_number, seen_keys)

            if page_reviews:
                is_first = (page_number == RESUME_FROM_PAGE)
                save_to_csv(page_reviews, first_page=is_first)
                total_scraped += len(page_reviews)
                print(f"→ Page {page_number}: {len(page_reviews)} reviews  |  Total: {total_scraped}")
            else:
                print(f"→ Page {page_number}: 0 new reviews")

            pages_this_session += 1

            if page_number >= MAX_PAGES:
                print(f"\n🏁 Reached MAX_PAGES ({MAX_PAGES}). Done!")
                break

            page_number += 1
            sleep_time = random.uniform(*DELAY_BETWEEN_PAGES)
            print(f"Sleeping {sleep_time:.0f}s …")
            time.sleep(sleep_time)

    except KeyboardInterrupt:
        print(f"\n⛔  Stopped by user.")
        print(f"    To resume → set  RESUME_FROM_PAGE = {page_number}")

    except Exception as e:
        import traceback
        print(f"\nFATAL ERROR: {e}")
        traceback.print_exc()
        print(f"\n💡 To resume → set  RESUME_FROM_PAGE = {page_number}")

    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass
        if user_data_dir:
            shutil.rmtree(user_data_dir, ignore_errors=True)
        kill_chrome()

        print("\n" + "=" * 60)
        print("DONE")
        print("=" * 60)
        print(f"Reviews saved : {total_scraped}")
        print(f"Last page     : {page_number}")
        if Path(OUTPUT_FILE).exists():
            df = pd.read_csv(OUTPUT_FILE)
            print(f"CSV rows      : {len(df)}")
            print(f"\nRatings:\n{df['rating'].value_counts().sort_index()}")
        print("=" * 60)


if __name__ == "__main__":
    scrape_temu_reviews()
