import time
import os
import sys
import re
import urllib.parse
import urllib.request
import ssl
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5'
}

INVALID_EMAIL_EXTENSIONS = (
    '.png', '.jpg', '.jpeg', '.svg', '.gif', '.webp', '.ico',
    '.css', '.js', '.woff', '.woff2', '.ttf', '.eot', '.mp4', '.avi'
)

def extract_emails_from_url(url, timeout=5):
    """Visits a website and extracts valid professional email addresses."""
    if not url or not url.startswith('http'):
        return ""
    
    found_emails = set()
    pages_to_check = [url]
    
    try:
        parsed = urllib.parse.urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        if base_url != url.rstrip('/'):
            pages_to_check.append(base_url)
        pages_to_check.append(f"{base_url}/contact")
        pages_to_check.append(f"{base_url}/contact-us")
    except Exception:
        pass
    
    for target in pages_to_check[:3]:
        try:
            req = urllib.request.Request(target, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout, context=ssl_context) as response:
                html = response.read().decode('utf-8', errors='ignore')
                raw_emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', html)
                for email in raw_emails:
                    e_lower = email.lower()
                    if not any(e_lower.endswith(ext) for ext in INVALID_EMAIL_EXTENSIONS):
                        if len(e_lower) <= 50 and not e_lower.startswith(('bootstrap@', 'jquery@', 'example@', 'sentry@')):
                            found_emails.add(email)
                if found_emails:
                    break
        except Exception:
            continue
            
    def email_priority(e):
        e = e.lower()
        if any(k in e for k in ['contact', 'info', 'support', 'sales', 'office', 'admin', 'hr', 'purchase']):
            return 0
        return 1
        
    sorted_emails = sorted(list(found_emails), key=email_priority)
    return ", ".join(sorted_emails[:2]) if sorted_emails else ""

def scrape_gmaps(keyword, max_results=50, extract_emails=True, progress_callback=None, stop_checker=None):
    opts = Options()
    opts.add_argument('--headless=new')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-dev-shm-usage')
    opts.add_argument('--disable-gpu')
    opts.add_argument('--window-size=1920,1080')
    opts.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    # Configure Chromium for Linux/Docker environments
    if sys.platform != 'win32':
        for bin_path in ['/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/google-chrome']:
            if os.path.exists(bin_path):
                opts.binary_location = bin_path
                break

    driver = webdriver.Chrome(options=opts)
    search_url = 'https://www.google.com/maps/search/' + urllib.parse.quote(keyword) + '?hl=en'
    
    if progress_callback:
        progress_callback(None, 0, max_results, f"Searching Google Maps for: '{keyword}'...")
        
    driver.get(search_url)
    time.sleep(3)
    
    # Handle Google Cookie Consent modal on US/EU cloud servers
    try:
        consent_buttons = driver.find_elements(By.XPATH, "//button[contains(., 'Accept all') or contains(., 'I agree') or contains(., 'Alle akzeptieren')]")
        if consent_buttons:
            consent_buttons[0].click()
            time.sleep(2)
    except Exception:
        pass
    
    try:
        feed = driver.find_element(By.CSS_SELECTOR, 'div[role="feed"]')
    except Exception:
        driver.quit()
        if progress_callback:
            progress_callback(None, 0, max_results, "Error: No results found or Google Maps feed not loaded.")
        return []
        
    leads = []
    seen_names = set()
    scroll_attempts = 0
    max_scrolls = (max_results // 7) + 6
    
    phone_pattern = r'(\+?\d[\d -]{8,15}\d)'
    rating_pattern = r'([0-5]\.\d)\s*\(([\d,]+)\)'

    while len(leads) < max_results and scroll_attempts < max_scrolls:
        if stop_checker and stop_checker():
            break
            
        cards = driver.find_elements(By.CSS_SELECTOR, 'div[role="feed"] > div > div[jsaction]')
        for card in cards:
            if stop_checker and stop_checker():
                break
            if len(leads) >= max_results:
                break
                
            try:
                # 1. Title & Maps Link
                link_elem = card.find_elements(By.CSS_SELECTOR, 'a.hfpxzc')
                if not link_elem:
                    continue
                name = link_elem[0].get_attribute('aria-label')
                maps_link = link_elem[0].get_attribute('href')
                
                if not name or name in seen_names:
                    continue
                seen_names.add(name)
                
                # 2. Website Link
                website = ""
                web_elem = card.find_elements(By.CSS_SELECTOR, 'a[aria-label*="website" i], a.lcr4fd')
                if web_elem:
                    website = web_elem[0].get_attribute('href') or ""
                    
                # 3. Card Text parsing
                text = card.text
                lines = [l.strip() for l in text.split('\n') if l.strip() and l.strip() not in ['Website', 'Directions', '', '']]
                
                rating = ""
                reviews = ""
                m_r = re.search(rating_pattern, text)
                if m_r:
                    rating = m_r.group(1)
                    reviews = m_r.group(2)
                    
                phone = ""
                m_p = re.search(phone_pattern, text)
                if m_p:
                    phone = m_p.group(1).strip()
                    
                category = ""
                address = ""
                for line in lines:
                    if '·' in line:
                        parts = [p.strip() for p in line.split('·') if p.strip() and p.strip() != '']
                        if any('open' in p.lower() or 'closes' in p.lower() for p in parts):
                            pass
                        else:
                            if len(parts) >= 1 and not category:
                                category = parts[0]
                            if len(parts) >= 2:
                                address = parts[-1]
                
                email = ""
                if extract_emails and website:
                    if progress_callback:
                        progress_callback(None, len(leads) + 1, max_results, f"Extracting email from {name}'s website...")
                    email = extract_emails_from_url(website)
                    
                lead_data = {
                    'name': name,
                    'phone': phone,
                    'email': email,
                    'website': website,
                    'address': address,
                    'category': category,
                    'rating': rating,
                    'reviews': reviews,
                    'maps_link': maps_link
                }
                
                leads.append(lead_data)
                
                if progress_callback:
                    email_msg = f" (Email: {email})" if email else ""
                    progress_callback(lead_data, len(leads), max_results, f"[{len(leads)}/{max_results}] Added: {name}{email_msg}")
                    
            except Exception as e:
                continue
                
        # Scroll down to load more
        scroll_attempts += 1
        driver.execute_script('arguments[0].scrollTop = arguments[0].scrollHeight;', feed)
        time.sleep(2.5)
        
    driver.quit()
    if progress_callback:
        progress_callback(None, len(leads), max_results, f"Completed! Successfully collected {len(leads)} leads.")
    return leads
