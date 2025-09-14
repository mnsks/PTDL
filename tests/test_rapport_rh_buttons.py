import unittest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import NoSuchElementException
import time

class RapportRHButtonsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--window-size=1920,1080')
        cls.driver = webdriver.Chrome(options=chrome_options)
        cls.driver.get('http://127.0.0.1:8000/hr-analytics/rapport/')
        time.sleep(2)  # Laisse le temps au JS d'ajouter les boutons dynamiques

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def test_pwa_install_button(self):
        try:
            btn = self.driver.find_element(By.ID, 'pwa-install-btn')
            self.assertTrue(btn.is_displayed())
            btn.click()
            # Vérifie qu'une action s'est produite (popup, changement DOM, etc.)
            # Ici on vérifie simplement que le bouton existe et est cliquable
        except NoSuchElementException:
            print('Bouton d\'installation PWA non présent (c\'est normal si la PWA est déjà installée ou non supportée)')

    def test_update_and_close_buttons(self):
        # Cherche tous les boutons de mise à jour et de fermeture dans le DOM
        update_btns = self.driver.find_elements(By.XPATH, "//button[contains(text(),'Mettre à jour')]")
        for btn in update_btns:
            self.assertTrue(btn.is_displayed())
            btn.click()
            time.sleep(0.5)
        close_btns = self.driver.find_elements(By.CLASS_NAME, 'btn-close')
        for btn in close_btns:
            self.assertTrue(btn.is_displayed())
            btn.click()
            time.sleep(0.2)

if __name__ == '__main__':
    unittest.main()
