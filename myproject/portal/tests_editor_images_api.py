import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.test import TransactionTestCase, override_settings
from starlette.testclient import TestClient

from myproject.asgi import application
from myproject.fastapi_app import create_admin_token


@override_settings(MEDIA_URL='/media/')
class EditorImageUploadApiTests(TransactionTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._temp_media_root = tempfile.mkdtemp(prefix='editor-images-tests-')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls._temp_media_root, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.client = TestClient(application)
        self.user_model = get_user_model()
        self.admin_user = self.user_model.objects.create_user(
            username='apiadmin',
            email='apiadmin@example.com',
            password='SafePass123!',
            is_staff=True,
            is_active=True,
        )
        self.headers = {
            'Authorization': f'Bearer {create_admin_token(self.admin_user.username)}',
        }

    @override_settings(MEDIA_ROOT=tempfile.gettempdir())
    def test_successful_upload_returns_location(self):
        with override_settings(MEDIA_ROOT=self._temp_media_root):
            response = self.client.post(
                '/api/editor-images/',
                files={
                    'file': ('tiny.png', b'\x89PNG\r\n\x1a\n' + b'a' * 1024, 'image/png'),
                },
                headers=self.headers,
            )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertIn('location', body)
        self.assertTrue(body['location'])
        self.assertIn('/media/editor-images/', body['location'])

    def test_invalid_mime_returns_400(self):
        response = self.client.post(
            '/api/editor-images/',
            files={
                'file': ('not-image.txt', b'hello world', 'text/plain'),
            },
            headers=self.headers,
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('message', response.json())

    @override_settings(EDITOR_IMAGE_MAX_SIZE=16)
    def test_oversized_file_returns_413(self):
        with override_settings(MEDIA_ROOT=self._temp_media_root):
            response = self.client.post(
                '/api/editor-images/',
                files={
                    'file': ('big.png', b'\x89PNG\r\n\x1a\n' + b'a' * 64, 'image/png'),
                },
                headers=self.headers,
            )

        self.assertEqual(response.status_code, 413)
        self.assertIn('message', response.json())

    def test_unauthenticated_returns_401(self):
        response = self.client.post(
            '/api/editor-images/',
            files={
                'file': ('tiny.png', b'\x89PNG\r\n\x1a\n' + b'a' * 1024, 'image/png'),
            },
        )

        self.assertEqual(response.status_code, 401)
        self.assertIn('message', response.json())

    def test_response_contains_location(self):
        with override_settings(MEDIA_ROOT=self._temp_media_root):
            response = self.client.post(
                '/api/editor-images/',
                files={
                    'file': ('tiny.webp', b'RIFF' + b'a' * 1024, 'image/webp'),
                },
                headers=self.headers,
            )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertIn('location', body)
        self.assertIsInstance(body['location'], str)
        self.assertGreater(len(body['location']), 0)
