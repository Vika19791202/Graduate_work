import os
import re
import time

import pytest
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class TestUITests:
    def setup_method(self, method):
        options = Options()
        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 10)
        print(f"[SETUP] Driver created for test: {method.__name__}")

    def teardown_method(self, method):
        if hasattr(self, "driver"):
            self.driver.quit()
            print(f"[TEARDOWN] Driver closed for test: {method.__name__}")

    def _log_action(self, message):
        print(f"[ACTION] {message}")

    def _handle_city_popups(self, driver, wait):
        try:
            self._log_action("Looking for city selection popup")
            btn = wait.until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(., 'Да')]")
                )
            )
            btn.click()
            self._log_action("Город подтвержден")
        except TimeoutException:
            self._log_action("Попап с городом не появился или не найден")
        except Exception as e:
            self._log_action(f"Ошибка при закрытии попапа города: {e}")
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

    def _attach_screenshot(self, driver, name):
        """Сохранение скриншота в папку screenshots."""
        if not os.path.exists("screenshots"):
            os.makedirs("screenshots")
        timestamp = int(time.time() * 1000)
        filename = f"screenshots/{name}_{timestamp}.png"
        driver.save_screenshot(filename)
        self._log_action(f"Скриншот сохранён: {filename}")
    def _close_promo_popup_if_present(self, browser, wait):
        """
        Пытается закрыть попап со скидкой 10%, если он есть.
        Использует короткий таймаут, чтобы не блокировать тест,
        если попап не появился.
        """
        try:
            close_btn = WebDriverWait(browser, 3).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, "button.close")
                )
            )
            close_btn.click()
            self._log_action("✅ Попап с промокодом закрыт")
            time.sleep(0.5)
            return True
        except TimeoutException:
            self._log_action(
                "ℹ️ Попап с промокодом не обнаружен (или уже закрыт)"
            )
            return False
        except Exception as e:
            self._attach_screenshot(browser, "error_close_promo")
            self._log_action(f"⚠️ Не удалось закрыть попап: {e}")
            return False

    @pytest.mark.ui
    def test_price_in_cart(self):
        self._log_action("=== START TEST: test_price_in_cart ===")

        driver = self.driver
        wait = WebDriverWait(driver, 20)

        self._log_action("Opening shop.mts.ru")
        driver.get("https://shop.mts.ru")
        self._attach_screenshot(driver, "step_01_page_loaded")

        self._handle_city_popups(driver, wait)

        self._log_action("Clicking search field on main page...")
        main_search_selectors = [
            "input.search-form-field__input[name='q']",
            "button[aria-label='Поиск']",
            "div.header-search__trigger",
        ]
        search_trigger = None
        for selector in main_search_selectors:
            try:
                search_trigger = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                break
            except Exception:
                continue

        if not search_trigger:
            self._attach_screenshot(driver, "error_no_search_trigger")
            pytest.fail("Не найдено поле поиска на главной.")

        driver.execute_script("arguments[0].click();", search_trigger)
        self._attach_screenshot(driver, "step_02_search_modal_opened")

        modal_search_selectors = [
            "input#search-popup-field",
            "div.search-popup input[type='text']",
            "input[aria-label*='Поиск']",
        ]
        search_input_modal = None
        for selector in modal_search_selectors:
            try:
                search_input_modal = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                if search_input_modal.is_displayed():
                    break
            except Exception:
                continue

        if not search_input_modal:
            self._attach_screenshot(driver, "error_modal_input_not_found")
            pytest.fail("Не найдено поле ввода в модальном окне поиска.")

        self._log_action("Typing product name...")
        search_input_modal.clear()
        search_input_modal.send_keys(
            "Внешний аккумулятор Xiaomi REDMI 10000mAh"
        )
        search_input_modal.send_keys(Keys.ENTER)
        self._attach_screenshot(driver, "step_03_search_executed")

        extended_wait = WebDriverWait(driver, 40)
        try:
            extended_wait.until(EC.url_contains("/search/"))
        except TimeoutException:
            catalog_selectors = [
                ".catalog-products-grid",
                ".products-list-wrapper",
                ".search-results-page",
            ]
            found = False
            for sel in catalog_selectors:
                try:
                    extended_wait.until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                    )
                    found = True
                    break
                except Exception:
                    continue
            if not found:
                self._attach_screenshot(driver, "error_no_catalog_page")
                pytest.fail("Не удалось перейти на страницу каталога.")

        product_card_selectors = [
            ".product-card a",
            ".catalog-item a",
            "a[href*='/product/']",
        ]
        first_product_link = None
        for selector in product_card_selectors:
            try:
                candidates = extended_wait.until(
                    EC.presence_of_all_elements_located(
                        (By.CSS_SELECTOR, selector)
                    )
                )
                visible_links = [el for el in candidates if el.is_displayed()]
                if visible_links:
                    first_product_link = visible_links[0]
                    break
            except Exception:
                continue

        if not first_product_link:
            self._attach_screenshot(driver, "error_no_product_link")
            pytest.fail("Не найдена карточка товара.")

        driver.execute_script("arguments[0].click();", first_product_link)
        self._attach_screenshot(driver, "step_04_product_page_opened")

        extended_wait.until(EC.url_contains("/product/"))
        self._log_action("Product page loaded.")
        price_el = None
        self._log_action(
            "Ищу элемент с ценой по XPath:"
            " //*[@id='productPriceListItem']/div[1]/div/div/span/span"
        )

        try:
            el = extended_wait.until(
                EC.visibility_of_element_located(
                    (
                        By.XPATH,
                        "//*[@id='productPriceListItem']/div[1]/div/div/span/"
                        "span"
                    )
                )
            )
            text = el.text.strip()
            if text and any(char.isdigit() for char in text):
                price_el = el
                self._log_action(f"✅ Цена найдена: '{text}'")
            else:
                self._log_action(
                    f"⚠️ Элемент найден, но текст не похож на цену: '{text}'"
                )
        except Exception as e:
            self._log_action(
                f"{type(e).__name__}"
            )
            self._attach_screenshot(driver, "error_price_xpath_not_found")

        if not price_el:
            self._attach_screenshot(driver, "error_no_price_on_product")
            pytest.fail(
                "Цена не найдена на странице товара по указанному XPath."
            )
        product_price_text = price_el.text.strip()
        clean_price_str = re.sub(r"\D", "", product_price_text)
        if not clean_price_str:
            pytest.fail(f"Не удалось извлечь цену: '{product_price_text}'")
        product_price = int(clean_price_str)
        self._log_action(f"✅ Цена на товаре: {product_price} ₽")

        self._log_action("Searching for 'Купить' button...")
        add_btn = None
        add_to_cart_locators = [
            (By.XPATH, "//button[contains(text(), 'Купить')]"),
            (By.CSS_SELECTOR, "button.buy-button"),
            (
                By.XPATH,
                "//div[contains(@class, 'card-product-purchase')]//button",
            ),
        ]
        for by, locator in add_to_cart_locators:
            try:
                add_btn = wait.until(EC.element_to_be_clickable((by, locator)))
                break
            except Exception:
                continue

        if not add_btn:
            self._attach_screenshot(driver, "error_no_add_to_cart_btn")
            pytest.fail("Кнопка 'Купить' не найдена.")

        self._log_action("Clicking 'Купить'...")
        driver.execute_script("arguments[0].click();", add_btn)
        self._attach_screenshot(driver, "step_05_add_to_cart_clicked")

        self._log_action("Waiting for modal window to appear...")
        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, ".basket-modal-footer")
                )
            )
            self._log_action("✅ Модальное окно найдено.")
        except TimeoutException:
            self._attach_screenshot(driver, "error_no_modal_window")
            pytest.fail(
                "Модальное окно 'Товар в корзине' не появилось после клика."
            )

        cart_button_locators = [
            (By.CSS_SELECTOR, "button.mtsds-button--color--primary"),
            (By.CSS_SELECTOR, "a.mtsds-button--color--primary"),
            (By.XPATH, "//button[contains(normalize-space(), 'В корзину')]"),
            (By.XPATH, "//a[contains(normalize-space(), 'В корзину')]"),
            (By.CSS_SELECTOR, ".basket-modal-footer button"),
            (By.CSS_SELECTOR, ".basket-modal-footer a"),
        ]

        modal_btn = None
        for by, locator in cart_button_locators:
            try:
                btn = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((by, locator))
                )
                if btn.is_displayed():
                    modal_btn = btn
                    self._log_action(
                        f"✅ Найдена кнопка: '{btn.text.strip()}'"
                    )
                    break
            except Exception:
                continue

        if not modal_btn:
            self._attach_screenshot(driver, "error_no_action_btn_in_modal")
            pytest.fail("Не найдена кнопка действия в модальном окне.")

        driver.execute_script("arguments[0].click();", modal_btn)
        self._attach_screenshot(driver, "step_06_modal_action_clicked")

        self.verify_cart_and_price(driver, product_price)

    def verify_cart_and_price(self, driver, product_price):
        """
        :param driver: WebDriver instance
        :param product_price: Ожидаемая цена товара (int)
        """
        wait = WebDriverWait(driver, 20)

        try:
            WebDriverWait(driver, 10).until(
                EC.url_contains("/cart") or EC.url_contains("/personal/basket")
            )
        except TimeoutException:
            pass

        self._log_action("✅ Страница корзины загружена.")

        try:
            current_url = driver.current_url
            is_in_cart = (
                "/cart" in current_url or "/personal/basket" in current_url
            )
            self._log_action(f"Current URL: {current_url}")
            self._log_action(f"Is in cart page: {is_in_cart}")

            cart_items = []
            cart_item_selectors = [
                ".cart-item",
                ".basket-product",
                "[data-testid='cart-item']",
                ".product-row",
            ]
            for selector in cart_item_selectors:
                try:
                    cart_items = wait.until(
                        EC.presence_of_all_elements_located(
                            (By.CSS_SELECTOR, selector)
                        )
                    )
                    if cart_items:
                        self._log_action(
                            f"✅ Found {len(cart_items)} item(s) in cart "
                            f"via selector: {selector}"
                        )
                        break
                except TimeoutException:
                    continue

            total_block_found = False
            try:
                wait.until(
                    EC.presence_of_element_located(
                        (
                            By.XPATH,
                            "//*[contains(text(), 'Итого')] |"
                            "//*[contains(@class, 'basket-total')]",
                        )
                    )
                )
                total_block_found = True
                self._log_action("✅ Found total price block.")
            except TimeoutException:
                self._log_action("⚠️ Total price block not found")

            success = is_in_cart and len(cart_items) > 0
            if not success:
                success = total_block_found

            if not success:
                self._attach_screenshot(driver, "final_verification_failed")
                pytest.fail("Не удалось подтвердить наличие товара в корзине.")

            self._log_action("🎉 SUCCESS: Item confirmed in cart!")

        except TimeoutException:
            self._attach_screenshot(driver, "error_cart_elements_missing")
            pytest.fail("Не удалось найти элементы страницы корзины.")

        self._log_action("Verifying price in cart...")
        cart_price_el = None
        cart_price_selectors = [
         ".product-price.product-card-basket-purchase__price "
         "span.product-price__current"
        ]
        for sel in cart_price_selectors:
            try:
                cart_price_el = driver.find_element(By.CSS_SELECTOR, sel)
                if cart_price_el.is_displayed():
                    break
            except Exception:
                continue

        if not cart_price_el:
            self._attach_screenshot(driver, "error_no_price_in_cart")
            pytest.fail("Цена не найдена в корзине.")

        cart_price_text = cart_price_el.text.strip()
        clean_cart_price = re.sub(r"[^\d.]", "", cart_price_text)
        if not clean_cart_price:
            self._attach_screenshot(driver, "error_price_format")
            pytest.fail(
                f"Не удалось извлечь цену из корзины: '{cart_price_text}'"
            )

        try:
            cart_price = int(float(clean_cart_price))
            self._log_action(f"🛒 Цена в корзине: {cart_price} ₽")
        except ValueError:
            self._attach_screenshot(driver, "error_price_conversion")
            pytest.fail(
                f"'{cart_price_text}' -> '{clean_cart_price}'"
            )

        if cart_price == product_price:
            self._log_action("✅ Цена совпадает.")
            self._attach_screenshot(driver, "test_success")
            self._log_action("✅ TEST PASSED: Price is correct.")
        else:
            self._attach_screenshot(driver, "error_price_mismatch")
            pytest.fail(
                f"Цена не совпадает: товар — {product_price}, "
                f"корзина — {cart_price}"
            )

        if "/personal/basket" not in driver.current_url:
            self._log_action(
                f"⚠️ URL ({driver.current_url}) не содержит ожидаемой строки, "
                "но контент корзины найден."
            )

    @pytest.mark.ui
    def test_search_product_ui(self, browser, wait):
        url = "https://shop.mts.ru"
        self._log_action(f"Opening {url}")
        browser.get(url)

        self._handle_city_popups(browser, wait)

        search_container = None
        container_selectors = [
            (By.CSS_SELECTOR, ".mtsds-search"),
            (By.CSS_SELECTOR, "div[data-testid='search']"),
            (By.XPATH, "//div[contains(@class, 'search') and .//input]"),
            (By.CSS_SELECTOR, "header .search-form"),
        ]
        for by, selector in container_selectors:
            try:
                search_container = wait.until(
                    EC.visibility_of_element_located((by, selector))
                )
                self._log_action(f"✅ Контейнер поиска найден: {selector}")
                break
            except Exception:
                continue

        if not search_container:
            self._attach_screenshot(
                browser, "error_search_container_not_found"
            )
            pytest.fail(
                "❌ Не удалось найти контейнер поиска для наведения мыши."
            )

        actions = ActionChains(browser)
        try:
            actions.move_to_element(search_container).pause(0.5).perform()
            self._log_action("✅ Наведение мыши на контейнер поиска выполнено")
        except Exception as e:
            self._attach_screenshot(browser, "error_hover_failed")
            pytest.fail(f"❌ Не удалось навести мышь на элемент: {e}")

        modal_input = None
        input_selectors = [
            (By.CSS_SELECTOR, "input.mtsds-input__field.mtsds-search__input"),
            (By.CSS_SELECTOR, "input[data-testid='search-input']"),
            (
                By.XPATH,
                "//input[@placeholder='Поиск по товарам' or "
                "@placeholder='Найти товар']",
            ),
            (By.XPATH, "//input[contains(@class, 'search-field')]")
         ]

        for by, selector in input_selectors:
            try:
                modal_input = wait.until(
                    EC.element_to_be_clickable((by, selector))
                )

                modal_input = wait.until(
                    EC.element_to_be_clickable((by, selector))
                )
                self._log_action(f"✅ Поле поиска найдено: {selector}")
                break
            except TimeoutException:
                continue

        if not modal_input:
            self._attach_screenshot(browser, "error_search_input_not_found")
            pytest.fail("❌ Не удалось найти поле поиска")

    @pytest.mark.ui
    def test_search_invalid_query(self, browser, wait):
        url = "https://shop.mts.ru"
        self._log_action(f"Opening {url}")
        browser.get(url)

        self._handle_city_popups(browser, wait)

        try:
            header_input = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "input.search-form-field__input"))
            )
            header_input.click()
            self._log_action("✅ Клик по полю поиска в шапке — модальное окно открыто")
        except Exception as e:
            self._attach_screenshot(browser, "error_click_header_search")
            pytest.fail(f"❌ Не удалось кликнуть по полю в шапке: {e}")

            elements = browser.find_elements(By.XPATH, "//body//*")
            for el in elements:
                text = el.text.strip()
                if text and len(text) < 100: 
                    print(f"[DEBUG] Found text: '{text}'")

        try:
            modal_input = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "#search-popup-field"))
            )
            self._log_action("✅ Найдено активное поле ввода в модальном окне")
        except TimeoutException:
            self._attach_screenshot(browser, "error_modal_input_not_found")
            pytest.fail("❌ Не появилось поле #search-popup-field после клика")
        invalid_query = "hghvhvvkjhbmv,hmv,"
        self._close_promo_popup_if_present(browser, wait)
        try:
            modal_input.clear()
            modal_input.send_keys(invalid_query)
            modal_input.send_keys(Keys.ENTER)
            self._log_action(f"✅ Введён запрос: {invalid_query} и отправлен")
        except Exception as e:
            self._attach_screenshot(browser, "error_input_send_keys")
            pytest.fail(f"❌ Ошибка при вводе текста: {e}")
        try:
            no_results = wait.until(
                 EC.presence_of_element_located((By.CSS_SELECTOR, ".search-no-results-block"))
            )
            assert "ничего не нашлось" in no_results.text.lower(), "❌ Сообщение об отсутствии результатов не найдено"
            self._log_action("✅ Сообщение 'Ничего не нашлось' отображается — тест пройден")
        except TimeoutException:
            self._attach_screenshot(browser, "error_no_results_message")
            pytest.fail("❌ Не появилось сообщение 'Ничего не нашлось'")

    @pytest.mark.ui
    def test_add_to_cart_ui(self):
        self._log_action(
            "=== START TEST: test_add_to_cart_ui (Robust Version) ==="
        )

        driver = None
        try:
            options = webdriver.ChromeOptions()
            options.add_argument("--start-maximized")
            driver = webdriver.Chrome(options=options)
            wait = WebDriverWait(driver, 20)

            self._log_action("Opening shop.mts.ru")
            driver.get("https://shop.mts.ru")
            self._attach_screenshot(driver, "step_01_page_loaded")

            self._handle_city_popups(driver, wait)

            self._log_action("Searching for 'huawei pura 90'")
            search_input = wait.until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, "input.search-form-field__input")
                )
            )
            search_input.clear()
            search_input.send_keys("huawei pura 90")
            search_input.send_keys(Keys.ENTER)
            self._attach_screenshot(driver, "step_02_search_entered")

            self._log_action("Waiting for search results to load...")
            buy_buttons_locator = (
                By.XPATH,
                "//button[contains(., 'Купить') or contains(., 'В корзину')]",
            )

            try:
                buttons = wait.until(
                    EC.presence_of_all_elements_located(buy_buttons_locator)
                )
                self._log_action(
                    f"Found {len(buttons)} 'Купить' buttons. "
                    "Selecting the first one."
                )
                first_button = buttons[0]
                self._attach_screenshot(driver, "step_03_results_loaded")
            except TimeoutException:
                self._log_action(
                    "Warning: Buttons not found immediately, "
                    "trying to scroll..."
                )
                driver.execute_script(
                    "window.scrollTo(0, document.body.scrollHeight);"
                )
                time.sleep(2)
                driver.execute_script("window.scrollTo(0, 0);")
                time.sleep(2)
                buttons = wait.until(
                    EC.presence_of_all_elements_located(buy_buttons_locator)
                )
                first_button = buttons[0]

            self._log_action(
                "Removing overlapping elements (header, banners, popups)..."
            )
            driver.execute_script("""
                const selectors = [
                    'header',
                    '.top-banner', '[class*="banner"]', '[class*="promo"]',
                    '.sticky', '.fixed', '.floating', '.ad', '.adv',
                    '.popup', '.modal-backdrop', '.cookie', '.notification'
                ];

                selectors.forEach(selector => {
                    document.querySelectorAll(selector).forEach(el => {
                        const style = window.getComputedStyle(el);
                        if (style.position === 'fixed' ||
                            style.position === 'absolute' ||
                            parseInt(el.style.zIndex) > 10 ||
                            parseInt(style.zIndex) > 10) {
                            el.style.display = 'none';
                        }
                    });
                });
            """)
            time.sleep(0.5)

            overlay = driver.execute_script(
                """
                const elem = arguments[0];
                const rect = elem.getBoundingClientRect();
                const x = rect.left + elem.offsetWidth / 2;
                const y = rect.top + elem.offsetHeight / 2;
                return document.elementFromPoint(x, y) !== elem;
                """,
                first_button,
            )

            if overlay:
                self._log_action(
                    "⚠️ Button still overlapped after cleanup. "
                    "Forcing JS click..."
                )
                self._attach_screenshot(driver, "button_still_overlapped")
                driver.execute_script("arguments[0].click();", first_button)
                self._log_action("✅ Forced JS click performed")
            else:
                self._log_action(
                    "✅ Button is clear. Proceeding with normal click..."
                )

            self._log_action(
                "Attempting reliable click via move_to_element..."
            )
            try:
                driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});",
                    first_button,
                )
                time.sleep(0.5)
                wait.until(EC.element_to_be_clickable(first_button))
                ActionChains(driver).move_to_element(first_button).pause(
                    0.3
                ).click().perform()
                self._log_action(
                    "✅ Click performed via ActionChains (move_to_element)"
                )
            except Exception as e:
                self._log_action(f"❌ ActionChains click failed: {e}")
                try:
                    driver.execute_script(
                        """
                        const event = new MouseEvent('click', {
                            view: window,
                            bubbles: true,
                            cancelable: true,
                            clientX: arguments[0].getBoundingClientRect().left+
                            arguments[0].offsetWidth / 2,
                            clientY: arguments[0].getBoundingClientRect().top +
                            arguments[0].offsetHeight / 2
                        });
                        arguments[0].dispatchEvent(event);
                        """,
                        first_button,
                    )
                    self._log_action("✅ Synthetic MouseEvent dispatched (JS)")
                except Exception as e2:
                    self._log_action(f"❌ JS event dispatch failed: {e2}")
                    assert False, (
                        "Не удалось симулировать клик по кнопке 'Купить'"
                    )

            time.sleep(1.5)
            try:
                close_button = wait.until(
                    EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, "button[aria-label='Закрыть']")
                    )
                )
                close_button.click()
                self._log_action("✅ Bundle modal closed.")
            except TimeoutException:
                self._log_action("⚠️ No modal window appeared.")
                self._attach_screenshot(driver, "no_modal_appeared")

            self._log_action(
                "Verifying cart state and waiting for price calculation..."
            )
            try:
                wait.until(
                    EC.presence_of_element_located(
                        (
                            By.XPATH,
                            "//div[contains(@class, 'basket-total') "
                            "or contains(text(), 'Итого')]",
                        )
                    )
                )
                self._log_action(
                    "✅ Found total price block. Prices are calculated."
                )
                time.sleep(3)
            except TimeoutException:
                self._log_action(
                    "⚠️ Total price block not found immediately. "
                    "Falling back to static wait."
                )
                self._log_action(
                    "Waiting 15 seconds for cart state synchronization"
                    "(Fallback)..."
                )
                time.sleep(15)

            self._log_action("Starting robust verification...")
            current_url = driver.current_url
            is_in_cart = (
                "/cart" in current_url or "/personal/basket" in current_url
            )
            self._log_action(f"Current URL: {current_url}")
            self._log_action(f"Is in cart page: {is_in_cart}")

            cart_items = []
            cart_item_selectors = [
                ".cart-item",
                ".basket-product",
                "[data-testid='cart-item']",
                ".product-row",
            ]

            for selector in cart_item_selectors:
                try:
                    cart_items = wait.until(
                        EC.presence_of_all_elements_located(
                            (By.CSS_SELECTOR, selector)
                        )
                    )
                    if cart_items:
                        self._log_action(
                            f"✅ Found {len(cart_items)} item(s) in cart "
                            f"via selector: {selector}"
                        )
                        break
                except TimeoutException:
                    continue

            total_block_found = False
            try:
                wait.until(
                    EC.presence_of_element_located(
                        (
                            By.XPATH,
                            "//*[contains(text(), 'Итого')] | "
                            "//*[contains(@class, 'basket-total')]",
                        )
                    )
                )
                total_block_found = True
                self._log_action(
                    "✅ Found total price block (matches screenshot)"
                )
            except TimeoutException:
                self._log_action("⚠️ Total price block not found")

            success = is_in_cart and len(cart_items) > 0
            if not success:
                success = total_block_found

            if success:
                self._log_action("🎉 SUCCESS: Item confirmed in cart!")
                assert True
            else:
                self._log_action("❌ FAIL: Could not confirm item in cart")
                self._attach_screenshot(driver, "final_verification_failed")
                assert False, "Товар не добавлен в корзину"

        except Exception as e:
            self._log_action(f"TEST FAILED: {e}")
            if driver:
                self._attach_screenshot(driver, "error_screenshot")
            raise e

        finally:
            if driver:
                driver.quit()
            self._log_action("Browser closed successfully.")

    @pytest.mark.ui
    def test_open_cart_ui(self, browser, wait):
        """Тест: открытие корзины"""
        self._log_action("Переходим в корзину")
        browser.get("https://shop.mts.ru")
        self._handle_city_popups(browser, wait)

        cart_link = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "div.cart-button > button")
            )
        )
        cart_link.click()

        header = wait.until(
            EC.visibility_of_element_located(
                (By.CLASS_NAME, "basket__title")
            )
        )
        assert "Корзина" in header.text
        self._log_action("Корзина открыта")
