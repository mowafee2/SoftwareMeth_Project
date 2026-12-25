"""Security tests for the identity API. Spec: openspec/changes/reject-malformed-input/."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

API = '/api/identity/'
PASSWORD = 'correct-horse-42'


class IdentitySecurityTests(TestCase):
    def setUp(self):
        self.client = APIClient(raise_request_exception=False)
        self.owner = get_user_model().objects.create_user('owner', password=PASSWORD, is_staff=True)

    def login(self, password=PASSWORD):
        return self.client.post(API + 'login/', {'username': 'owner', 'password': password}, format='json')

    def test_unusable_bodies_are_refused(self):
        for path in ('login/', 'password/'):
            for body in ([1], 'text', {'username': 'a\x00', 'password': 'x'}):
                with self.subTest(path=path, body=body):
                    self.assertEqual(self.client.post(API + path, body, format='json').status_code, 400)

    def test_token_endpoints_deny_without_a_valid_token(self):
        for headers in ({}, {'HTTP_AUTHORIZATION': 'Basic x'}, {'HTTP_AUTHORIZATION': 'Bearer nope'}):
            with self.subTest(headers=headers):
                self.assertEqual(self.client.post(API + 'verify/', **headers).status_code, 401)
                self.assertEqual(self.client.post(API + 'password/', {}, format='json', **headers).status_code, 401)
                # Logout reports nothing about whether the token existed.
                self.assertEqual(self.client.post(API + 'logout/', **headers).status_code, 204)

    def test_token_stops_working_when_the_account_loses_owner_rights(self):
        auth = {'HTTP_AUTHORIZATION': 'Bearer ' + self.login().json()['token']}
        self.assertEqual(self.client.post(API + 'verify/', **auth).status_code, 200)
        for lost in ({'is_staff': False}, {'is_staff': True, 'is_active': False}):
            get_user_model().objects.filter(pk=self.owner.pk).update(**lost)
            with self.subTest(lost):
                self.assertEqual(self.client.post(API + 'verify/', **auth).status_code, 401)

    def test_login_events_are_logged_without_secrets(self):
        with self.assertLogs('security', 'INFO') as logs:
            self.login('wrong-secret')
            token = self.login().json()['token']
            for _ in range(10):
                self.login('wrong-secret')
            self.login()
            self.client.post(API + 'logout/', HTTP_AUTHORIZATION=f'Bearer {token}')
        text = '\n'.join(logs.output)
        for event in ('login_failed', 'login_ok', 'login_locked', 'login_refused_while_locked', 'logout'):
            self.assertIn(f'event={event}', text)
        for secret in ('wrong-secret', PASSWORD, token):
            self.assertNotIn(secret, text)
