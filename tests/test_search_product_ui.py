import time

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class TestUITests:

    def _log_action(self, message):
        print(f"[ACTION] {message}")

    def _attach_screenshot(self, driver, name):
        try:
            driver.save_screenshot(f"{name}.png")
            self._log_action(f"Screenshot saved: {name}.png")
        except Exception as e:
            self._log_action(f"Failed to save screenshot: {e}")

    def _handle_city_popup(self, driver, wait):
        """Закрывает попапы города и куки"""
        # 1. Кнопка "Да" для города
        try:
            self._log_action("Looking for city selection popup")
            btn = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Да')]"))
            )
            btn.click()
            self._log_action("Город подтвержден")
        except TimeoutException:
            self._log_action("Попап с городом не появился или не найден")
        except Exception as e:
            self._log_action(f"Ошибка при закрытии попапа города: {e}")

        # 2. Кнопка "Хорошо" для куки
        try:
            btn = wait.until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(., 'Хорошо')]")
                )
            )
            btn.click()
            self._log_action("Куки приняты")
        except TimeoutException:
            self._log_action("Баннер с куками не появился или не найден")
        except Exception as e:
            self._log_action(f"Ошибка при закрытии баннера куков: {e}")

    def _close_bundle_modal(self, driver, wait):
        """Закрывает модальное окно 'Выгодный комплект' (крестик)"""
        self._log_action("Checking for 'Bundle Modal' (Выгодный комплект)...")

        close_btn_locator = (
            By.XPATH,
            "//button[@aria-label='Закрыть'] | "
            "//button[contains(@class, 'modal-close')] | "
            "//*[@data-testid='close-modal']",
        )

        try:
            close_btn = wait.until(EC.element_to_be_clickable(close_btn_locator))
            self._log_action("Bundle modal found. Closing it...")

            try:
                close_btn.click()
            except Exception:
                self._log_action("Normal click failed, trying JS click...")
                driver.execute_script("arguments[0].click();", close_btn)

            self._log_action("Bundle modal closed successfully.")
            self._attach_screenshot(driver, "step_05_modal_closed")
            return True
        except TimeoutException:
            self._log_action(
                "No bundle modal found or it closed automatically. Continuing test."
            )
            return False
        except Exception as e:
            self._log_action(f"Error closing modal: {e}")
            return False

    def test_search_product_ui(self, browser, wait):
        self._log_action("Opening base URL: https://shop.mts.ru")
        browser.get("https://shop.mts.ru")
        self._attach_screenshot(browser, "Page loaded — before handling city popup")
        self._handle_city_popup(browser, wait)
        self._log_action("Locating search input field")
        search_input = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "input.search-form-field__input[name='q']")
            )
        )
        search_input.clear()
        search_input.send_keys("huawei pura 90", Keys.ENTER)
        self._attach_screenshot(
            browser, "Search input filled with 'huawei pura 90' and Enter pressed"
        )
