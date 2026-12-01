"""
Squad Up - Automation Testing (Selenium WebDriver + pytest)
Module: Community Management (test cases CM-01 to CM-12)

Before running:
  1. python seed.py      (fresh demo data)
  2. python app.py       (keep the website running)
Run (in a second terminal, from the project folder):
  pytest automation -v
Screenshots are saved in automation/screenshots/
"""
import os
import random
import time

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (NoSuchElementException,
                                        StaleElementReferenceException,
                                        TimeoutException)

BASE_URL = "http://127.0.0.1:5000"
PLAYER_EMAIL = "player@squadup.com"
PLAYER_PASSWORD = "player123"
PAUSE = 1  # seconds to wait so you can watch each step
SHOT_DIR = os.path.join(os.path.dirname(__file__), "screenshots")

# Community created in CM-01 (a number is added so the script can run again)
NEW_COMMUNITY = f"MITAOE Strikers {random.randint(100, 999)}"


# ---------- helpers ----------
@pytest.fixture(scope="module")
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--window-size=1400,950")
    # Turn off Chrome's password popups ("Save password?" / "Change your password"),
    # which can appear after login and swallow the next click.
    options.add_experimental_option("prefs", {
        "credentials_enable_service": False,
        "profile.password_manager_enabled": False,
        "profile.password_manager_leak_detection": False,
    })
    options.add_argument("--disable-features=PasswordLeakDetection")
    if os.environ.get("HEADLESS"):
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
    d = webdriver.Chrome(options=options)
    os.makedirs(SHOT_DIR, exist_ok=True)

    # Log in as the player once for all tests
    d.get(BASE_URL + "/login")
    d.find_element(By.ID, "email").send_keys(PLAYER_EMAIL)
    d.find_element(By.ID, "password").send_keys(PLAYER_PASSWORD)
    d.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
    WebDriverWait(d, 10).until(EC.url_contains("/player/dashboard"))
    yield d
    d.quit()


def page_text(d):
    return d.find_element(By.TAG_NAME, "body").text


def wait_for_text(d, text, seconds=10):
    """Wait until `text` appears on the page (pages need time to load)."""
    try:
        WebDriverWait(d, seconds, ignored_exceptions=(
            NoSuchElementException, StaleElementReferenceException)
        ).until(lambda drv: text in page_text(drv))
        return True
    except TimeoutException:
        return False


def screenshot(d, file_name, label):
    """Add a yellow label (test ID + URL) at the bottom, then save a screenshot."""
    d.execute_script(
        "var b = document.createElement('div');"
        "b.textContent = arguments[0];"
        "b.style = 'position:fixed;bottom:0;left:0;right:0;z-index:99999;"
        "background:#ffeb3b;color:#000;font:bold 15px Arial;padding:8px 12px';"
        "document.body.appendChild(b);",
        label + "   |   " + d.current_url,
    )
    d.save_screenshot(os.path.join(SHOT_DIR, file_name))


def card(d, name):
    """Return the community card whose title is exactly `name`."""
    for c in d.find_elements(By.CSS_SELECTOR, ".card"):
        if c.find_elements(By.TAG_NAME, "h3") and c.find_element(By.TAG_NAME, "h3").text == name:
            return c
    return None


def fill_create_form(d, name, max_players, location="", sport="Football"):
    d.get(BASE_URL + "/create-community")
    d.find_element(By.ID, "name").clear()
    d.find_element(By.ID, "name").send_keys(name)
    Select(d.find_element(By.ID, "sport")).select_by_visible_text(sport)
    d.find_element(By.ID, "location").send_keys(location)
    d.find_element(By.ID, "max_players").clear()
    d.find_element(By.ID, "max_players").send_keys(str(max_players))
    time.sleep(PAUSE)
    d.find_element(By.CSS_SELECTOR, "form.box button[type=submit]").click()


def search(d, text):
    d.get(BASE_URL + "/join-community")
    d.find_element(By.ID, "community-search").send_keys(text)
    d.find_element(By.CSS_SELECTOR, "form.searchbar button").click()
    WebDriverWait(d, 10).until(EC.url_contains("q="))
    time.sleep(PAUSE)


# ---------- test cases ----------
def test_cm01_create_community(driver):
    """CM-01 (Positive): create a new community with valid details."""
    fill_create_form(driver, NEW_COMMUNITY, 11, location="Alandi")
    if not wait_for_text(driver, "Community created successfully!", seconds=5):
        # Safety: if a browser popup swallowed the click, click Create once more
        driver.find_element(By.CSS_SELECTOR, "form.box button[type=submit]").click()
    assert wait_for_text(driver, "Community created successfully!")
    assert card(driver, NEW_COMMUNITY) is not None
    screenshot(driver, "CM01_create.png", "CM-01 PASSED: community created")


def test_cm02_blank_name(driver):
    """CM-02 (Negative): blank name is blocked by the browser."""
    driver.get(BASE_URL + "/create-community")
    name_box = driver.find_element(By.ID, "name")
    name_box.clear()
    driver.find_element(By.CSS_SELECTOR, "form.box button[type=submit]").click()
    time.sleep(PAUSE)
    warning = name_box.get_attribute("validationMessage")
    assert warning != ""                                 # browser shows a warning
    assert driver.current_url.endswith("/create-community")  # form not submitted
    screenshot(driver, "CM02_blank_name.png", "CM-02 PASSED: form blocked - " + warning)


def test_cm03_max_players_below_limit(driver):
    """CM-03 (Negative): max players = 1 is rejected."""
    fill_create_form(driver, "Solo Team", 1)
    assert wait_for_text(driver, "Maximum players must be between 2 and 50.")
    screenshot(driver, "CM03_max_players.png", "CM-03 PASSED: max players 1 rejected")


def test_cm04_duplicate_name(driver):
    """CM-04 (Negative): a name that already exists is rejected."""
    fill_create_form(driver, "Champions FC", 11)
    assert wait_for_text(driver, "A community with this name already exists.")
    screenshot(driver, "CM04_duplicate.png", "CM-04 PASSED: duplicate name rejected")


def test_cm05_search_by_sport(driver):
    """CM-05 (Positive): searching 'Cricket' lists only cricket communities."""
    search(driver, "Cricket")
    names = [h.text for h in driver.find_elements(By.CSS_SELECTOR, ".community-card h3")]
    assert "Mighty Raiders" in names
    assert "Champions FC" not in names
    screenshot(driver, "CM05_search.png", "CM-05 PASSED: search results " + str(names))


def test_cm06_join_community(driver):
    """CM-06 (Positive): join Champions FC, which has free places."""
    driver.get(BASE_URL + "/join-community")
    champions = card(driver, "Champions FC")
    assert champions.find_elements(By.XPATH, ".//button[text()='Join']"), \
        "Player is already a member - run python seed.py first"
    champions.find_element(By.XPATH, ".//button[text()='Join']").click()
    time.sleep(PAUSE)
    assert wait_for_text(driver, "You joined Champions FC!")
    assert "Joined - Open" in card(driver, "Champions FC").text
    screenshot(driver, "CM06_join.png", "CM-06 PASSED: joined Champions FC")


def test_cm07_full_community(driver):
    """CM-07 (Negative): a full community cannot be joined."""
    search(driver, "Team_5")
    button = card(driver, "Team_5_tennis").find_element(By.TAG_NAME, "button")
    assert button.text == "Full"
    assert not button.is_enabled()
    screenshot(driver, "CM07_full.png", "CM-07 PASSED: Join disabled, shows Full")


def test_cm08_send_message(driver):
    """CM-08 (Positive): a member sends a message in the group chat."""
    driver.get(BASE_URL + "/join-community")
    card(driver, "Champions FC").find_element(By.LINK_TEXT, "Joined - Open").click()
    driver.find_element(By.ID, "chat-input").send_keys("Ready for Sunday match!")
    time.sleep(PAUSE)
    driver.find_element(By.XPATH, "//button[text()='Send']").click()
    assert wait_for_text(driver, "Ready for Sunday match!")
    screenshot(driver, "CM08_chat.png", "CM-08 PASSED: message posted")


def test_cm09_empty_message(driver):
    """CM-09 (Negative): an empty message is not posted."""
    driver.find_element(By.ID, "chat-input").send_keys("   ")
    driver.find_element(By.XPATH, "//button[text()='Send']").click()
    time.sleep(PAUSE)
    assert wait_for_text(driver, "Message cannot be empty.")
    screenshot(driver, "CM09_empty_msg.png", "CM-09 PASSED: empty message rejected")


def test_cm10_non_member_cannot_chat(driver):
    """CM-10 (Negative): a non-member sees no chat box."""
    driver.get(BASE_URL + "/community/2")
    assert driver.find_element(By.TAG_NAME, "h1").text == "Team Avengers"
    assert not driver.find_elements(By.ID, "chat-input")
    assert wait_for_text(driver, "Join this community to send messages.")
    screenshot(driver, "CM10_non_member.png", "CM-10 PASSED: no chat box for non-member")


def test_cm11_leave_community(driver):
    """CM-11 (Positive): leave a joined community."""
    driver.get(BASE_URL + "/my_communities")
    card(driver, "Champions FC").find_element(By.XPATH, ".//button[text()='Leave']").click()
    time.sleep(PAUSE)
    assert wait_for_text(driver, "You left Champions FC.")
    assert card(driver, "Champions FC") is None
    screenshot(driver, "CM11_leave.png", "CM-11 PASSED: left Champions FC")


def test_cm12_creator_cannot_leave(driver):
    """CM-12 (Negative): the creator has no Leave option."""
    driver.get(BASE_URL + "/my_communities")
    created = card(driver, NEW_COMMUNITY)
    assert created is not None
    assert not created.find_elements(By.XPATH, ".//button[text()='Leave']")
    driver.execute_script("arguments[0].scrollIntoView();", created)
    screenshot(driver, "CM12_creator_leave.png", "CM-12 PASSED: no Leave button for creator")
