from django.test import TestCase

from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import Task, TaskFile
from io import BytesIO
from django.core.files.uploadedfile import SimpleUploadedFile

User = get_user_model()

class TaskFileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='pass')
        self.other = User.objects.create_user(username='other', password='pass')
        self.task = Task.objects.create(title="Tâche test", created_by=self.user)
        self.client.login(username='testuser', password='pass')

    def upload_file(self, file, user=None):
        if user:
            self.client.login(username=user.username, password='pass')
        url = reverse('tasks:upload_file', args=[self.task.pk])
        return self.client.post(url, {'file': file}, follow=True)

    def test_upload_valid_pdf(self):
        file = SimpleUploadedFile('test.pdf', b'%PDF-1.4\n', content_type='application/pdf')
        response = self.upload_file(file)
        self.assertContains(response, "Fichier ajouté avec succès.")
        self.assertEqual(TaskFile.objects.count(), 1)

    def test_upload_too_large(self):
        big = BytesIO(b'0' * (10 * 1024 * 1024 + 1))
        file = SimpleUploadedFile('big.pdf', big.read(), content_type='application/pdf')
        response = self.upload_file(file)
        self.assertContains(response, "trop volumineux")
        self.assertEqual(TaskFile.objects.count(), 0)

    def test_upload_wrong_type(self):
        file = SimpleUploadedFile('test.exe', b'data', content_type='application/octet-stream')
        response = self.upload_file(file)
        self.assertContains(response, "Type de fichier non autorisé")
        self.assertEqual(TaskFile.objects.count(), 0)

    def test_delete_by_uploader(self):
        file = SimpleUploadedFile('test.pdf', b'%PDF-1.4\n', content_type='application/pdf')
        self.upload_file(file)
        task_file = TaskFile.objects.first()
        url = reverse('tasks:delete_file', args=[self.task.pk, task_file.pk])
        response = self.client.post(url, follow=True)
        self.assertContains(response, "Fichier supprimé avec succès")
        self.assertEqual(TaskFile.objects.count(), 0)

    def test_delete_refused_for_other_user(self):
        file = SimpleUploadedFile('test.pdf', b'%PDF-1.4\n', content_type='application/pdf')
        self.upload_file(file)
        task_file = TaskFile.objects.first()
        self.client.login(username='other', password='pass')
        url = reverse('tasks:delete_file', args=[self.task.pk, task_file.pk])
        response = self.client.post(url, follow=True)
        self.assertContains(response, "n'avez pas le droit de supprimer")
        self.assertEqual(TaskFile.objects.count(), 1)
