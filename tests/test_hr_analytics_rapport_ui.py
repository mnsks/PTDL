from django.test import TestCase, Client
from django.contrib.auth import get_user_model

class HRAnalyticsRapportUITest(TestCase):
    def setUp(self):
        self.client = Client()
        User = get_user_model()
        # Création d'un superuser pour le test
        self.admin = User.objects.create_superuser(username='admin', password='adminpass', email='admin@test.com')
        self.client.login(username='admin', password='adminpass')

    def test_rapport_page_has_data_and_buttons(self):
        response = self.client.get('/hr-analytics/rapport/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Equipe', msg_prefix="Aucune équipe trouvée dans le rapport")
        self.assertContains(response, 'Rechercher', msg_prefix="Bouton Rechercher absent")
        self.assertContains(response, 'Exporter', msg_prefix="Bouton Exporter absent")
        self.assertContains(response, 'Filtrer', msg_prefix="Bouton/Champ Filtrer absent")
