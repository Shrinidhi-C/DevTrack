import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase

from . import views
from .models import CriticalIssue, Issue, LowPriorityIssue, Reporter


class ModelTests(SimpleTestCase):
    def test_subclasses_inherit_issue(self):
        self.assertTrue(issubclass(CriticalIssue, Issue))
        self.assertTrue(issubclass(LowPriorityIssue, Issue))

    def test_empty_title_invalid(self):
        issue = Issue(1, '', 'd', 'open', 'low', 1)
        with self.assertRaisesMessage(ValueError, 'Title cannot be empty'):
            issue.validate()

    def test_bad_status_and_priority(self):
        with self.assertRaises(ValueError):
            Issue(1, 't', 'd', 'bogus', 'low', 1).validate()
        with self.assertRaises(ValueError):
            Issue(1, 't', 'd', 'open', 'bogus', 1).validate()

    def test_reporter_to_dict(self):
        r = Reporter(1, 'Asha', 'a@x.com', 'backend')
        self.assertEqual(r.to_dict(),
                         {'id': 1, 'name': 'Asha', 'email': 'a@x.com', 'team': 'backend'})


class ApiTests(SimpleTestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.issues_file = tmp / 'issues.json'
        self.reporters_file = tmp / 'reporters.json'
        self.issues_file.write_text('[]')
        self.reporters_file.write_text('[]')
        p1 = patch.object(views, 'ISSUES_FILE', self.issues_file)
        p2 = patch.object(views, 'REPORTERS_FILE', self.reporters_file)
        p1.start(), p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)

    def post(self, url, body):
        return self.client.post(url, json.dumps(body), content_type='application/json')

    def make_reporter(self):
        return self.post('/api/reporters/', {
            'id': 1, 'name': 'Asha', 'email': 'a@x.com', 'team': 'backend'})

    def issue_body(self, **kw):
        body = {'id': 1, 'title': 'Login button not working on mobile',
                'description': 'Users on iOS 17 cannot tap the login button',
                'status': 'open', 'priority': 'critical', 'reporter_id': 1}
        body.update(kw)
        return body

    def test_reporter_flow(self):
        self.assertEqual(self.make_reporter().status_code, 201)
        self.assertEqual(len(self.client.get('/api/reporters/').json()), 1)
        self.assertEqual(self.client.get('/api/reporters/?id=1').json()['name'], 'Asha')
        r = self.client.get('/api/reporters/?id=99')
        self.assertEqual(r.status_code, 404)

    def test_create_critical_issue(self):
        self.make_reporter()
        r = self.post('/api/issues/', self.issue_body())
        self.assertEqual(r.status_code, 201)
        self.assertEqual(
            r.json()['message'],
            '[URGENT] Login button not working on mobile — needs immediate attention')

    def test_validation_failure(self):
        self.make_reporter()
        r = self.post('/api/issues/', self.issue_body(title=''))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json(), {'error': 'Title cannot be empty'})

    def test_get_issue_and_filter(self):
        self.make_reporter()
        self.post('/api/issues/', self.issue_body())
        self.post('/api/issues/', self.issue_body(id=2, status='closed', priority='low'))
        self.assertEqual(self.client.get('/api/issues/?id=1').status_code, 200)
        self.assertEqual(self.client.get('/api/issues/?id=9').json(),
                         {'error': 'Issue not found'})
        self.assertEqual(len(self.client.get('/api/issues/?status=open').json()), 1)
        self.assertEqual(len(self.client.get('/api/issues/').json()), 2)
