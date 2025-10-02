from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from .models import Task, Tag
from rest_framework.authtoken.models import Token
from datetime import date, timedelta

User = get_user_model()

class BaseTestCase(APITestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='alice', password='password')
        self.user2 = User.objects.create_user(username='bob', password='password')
        self.token1 = Token.objects.create(user=self.user1)
        self.token2 = Token.objects.create(user=self.user2)
        self.auth_header1 = {'HTTP_AUTHORIZATION': f'Token {self.token1.key}'}
        self.auth_header2 = {'HTTP_AUTHORIZATION': f'Token {self.token2.key}'}

class AuthRequiredTests(BaseTestCase):
    def test_unauthenticated_rejected(self):
        url = reverse('task-list')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

class TaskCrudTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.tag1 = Tag.objects.create(owner=self.user1, name='backend')
        self.tag2 = Tag.objects.create(owner=self.user1, name='urgent')
        self.other_task = Task.objects.create(owner=self.user2, title='Other', status='todo', priority='low')

    def test_create_task_defaults_and_attach_tags(self):
        url = reverse('task-list')
        payload = {
            'title': 'Write tests',
            'description': 'Test the tasks API',
            'tags': [self.tag1.id, self.tag2.id],
        }
        resp = self.client.post(url, data=payload, format='json', **self.auth_header1)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data['status'], 'todo')
        self.assertEqual(resp.data['priority'], 'medium')
        self.assertIn(self.tag1.id, resp.data['tags'])

    def test_create_invalid_due_date_rejected(self):
        url = reverse('task-list')
        past = (date.today() - timedelta(days=1)).isoformat()
        payload = {'title': 'Late', 'status': 'todo', 'priority': 'low', 'due_date': past}
        resp = self.client.post(url, data=payload, format='json', **self.auth_header1)
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('due_date', resp.data)

    def test_ownership_blocking(self):
        url = reverse('task-detail', args=[self.other_task.id])
        resp = self.client.get(url, **self.auth_header1)
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_and_delete_by_owner_only(self):
        task = Task.objects.create(owner=self.user1, title='Mine', status='todo', priority='low')
        url = reverse('task-detail', args=[task.id])
        resp = self.client.patch(url, data={'status': 'doing'}, format='json', **self.auth_header1)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['status'], 'doing')
        resp = self.client.delete(url, **self.auth_header2)
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_filters_status_priority_tag_search(self):
        Task.objects.create(owner=self.user1, title='Alpha tests', status='todo', priority='low')
        t2 = Task.objects.create(owner=self.user1, title='Beta work', status='doing', priority='high')
        t2.tags.add(self.tag1)
        t3 = Task.objects.create(owner=self.user1, title='Gamma', status='doing', priority='medium')

        url = reverse('task-list')
        resp = self.client.get(url + '?status=doing', **self.auth_header1)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        for item in resp.data['results']:
            self.assertEqual(item['status'], 'doing')

        resp = self.client.get(url + f'?tag={self.tag1.id}', **self.auth_header1)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(any(self.tag1.id in item['tags'] for item in resp.data['results']))

        resp = self.client.get(url + '?search=tests', **self.auth_header1)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(all('tests' in item['title'].lower() or 'tests' in (item.get('description') or '').lower() for item in resp.data['results']))

    def test_pagination_keys_present(self):
        for i in range(15):
            Task.objects.create(owner=self.user1, title=f'P{i}', status='todo', priority='low')
        url = reverse('task-list')
        resp = self.client.get(url, **self.auth_header1)
        self.assertIn('count', resp.data)
        self.assertIn('next', resp.data)
        self.assertIn('previous', resp.data)

class TagTests(BaseTestCase):
    def test_tag_unique_per_user(self):
        Tag.objects.create(owner=self.user1, name='backend')
        url = reverse('tag-list')
        resp = self.client.post(url, data={'name': 'backend'}, format='json', **self.auth_header1)
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        resp = self.client.post(url, data={'name': 'backend'}, format='json', **self.auth_header2)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_attach_multiple_tags_to_task(self):
        t1 = Tag.objects.create(owner=self.user1, name='a')
        t2 = Tag.objects.create(owner=self.user1, name='b')
        url = reverse('task-list')
        payload = {'title': 'Multi tag', 'tags': [t1.id, t2.id]}
        resp = self.client.post(url, data=payload, format='json', **self.auth_header1)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(resp.data['tags']), 2)
