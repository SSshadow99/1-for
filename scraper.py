import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from selenium_stealth import stealth

def get_page_source():
    """
    Uses Selenium to get the page source of the OpenLoot marketplace.
    """
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("start-maximized")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)

    stealth(driver,
            languages=["en-US", "en"],
            vendor="Google Inc.",
            platform="Win32",
            webgl_vendor="Intel Inc.",
            renderer="Intel Iris OpenGL Engine",
            fix_hairline=True,
            )

    url = "https://openloot.com/marketplace?gameId=56a149cf-f146-487a-8a1c-58dc9ff3a15c"
    driver.get(url)

    time.sleep(15) # wait 15 seconds

    page_source = driver.page_source
    driver.quit()
    return page_source

def parse_data(page_source):
    """
    Parses the HTML to extract NFT data.
    """
    soup = BeautifulSoup(page_source, 'html.parser')
    nfts = []
    listings = soup.find_all('div', class_='css-10n1vic')
    for listing in listings:
        name_element = listing.find('h2', class_='css-m8b7z0')
        price_element = listing.find('p', class_='css-j6dla4')
        if name_element and price_element:
            name = name_element.text.strip()
            price_str = price_element.text.strip().replace('$', '').replace(',', '')
            try:
                price = float(price_str)
                nfts.append({'name': name, 'price': price})
            except ValueError:
                print(f"Could not parse price for {name}: {price_str}")
    return nfts

import json

def load_previous_prices():
    """Loads prices from prices.json"""
    try:
        with open('prices.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_prices(prices):
    """Saves prices to prices.json"""
    with open('prices.json', 'w') as f:
        json.dump(prices, f, indent=4)

def compare_prices(previous_prices, current_nfts):
    """Compares prices and prints alerts for drops."""
    print("Comparing prices...")
    for nft in current_nfts:
        name = nft['name']
        current_price = nft['price']
        if name in previous_prices:
            previous_price = previous_prices[name]
            if current_price < previous_price * 0.95:
                print(f"PRICE DROP ALERT: {name} has dropped by {((previous_price - current_price) / previous_price) * 100:.2f}% to ${current_price:.2f}")

    # Create a dictionary of current prices for saving
    current_prices = {nft['name']: nft['price'] for nft in current_nfts}
    save_prices(current_prices)
    print("Updated prices saved.")

import schedule

def job():
    """The main job to be scheduled."""
    print("Running the price monitoring job...")
    previous_prices = load_previous_prices()
    source = get_page_source()
    nfts = parse_data(source)
    compare_prices(previous_prices, nfts)
    print("Job finished.")

if __name__ == "__main__":
    # Run the job once immediately
    job()

    schedule.every(10).minutes.do(job)

    print("Scheduler started. The job will run every 10 minutes.")
    while True:
        schedule.run_pending()
        if schedule.jobs:
            print(f"Waiting for next run... ({schedule.idle_seconds:.0f}s remaining)", end='\r')
        time.sleep(1)
