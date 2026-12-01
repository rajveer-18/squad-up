"""pytest hooks for the Squad Up Selenium tests.
- If a test fails, save a screenshot of the browser (FAILED_<test>.png).
- Add each test's screenshot to the HTML report (pytest-html).
"""
import base64
import glob
import os

import pytest

SHOT_DIR = os.path.join(os.path.dirname(__file__), "screenshots")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call":
        return
    os.makedirs(SHOT_DIR, exist_ok=True)

    # 1) failed test -> save what the browser showed
    driver = item.funcargs.get("driver")
    if report.failed and driver:
        driver.save_screenshot(os.path.join(SHOT_DIR, "FAILED_" + item.name + ".png"))

    # 2) attach the screenshot to the HTML report
    html = item.config.pluginmanager.getplugin("html")
    if html:
        test_id = item.name.split("_")[1].upper()          # test_cm01_create -> CM01
        files = glob.glob(os.path.join(SHOT_DIR, test_id + "_*.png"))
        if report.failed:
            files = glob.glob(os.path.join(SHOT_DIR, "FAILED_" + item.name + ".png"))
        if files:
            with open(files[0], "rb") as f:
                image = base64.b64encode(f.read()).decode()
            extras = getattr(report, "extras", [])
            extras.append(html.extras.image(image, mime_type="image/png"))
            report.extras = extras


def pytest_html_report_title(report):
    report.title = "Squad Up - Selenium Automation Report (Community module)"
