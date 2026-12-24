from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase
from django.urls import reverse


class HealthCheckTests(TestCase):
    def test_health_check_returns_200_when_database_is_available(self):
        response = self.client.get(reverse("healthz"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    @patch("clinic.views.connection.cursor")
    def test_health_check_returns_503_when_database_fails(self, mock_cursor):
        mock_cursor.side_effect = DatabaseError("Database unavailable")

        response = self.client.get(reverse("healthz"))

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "error"})

    @patch("clinic.views.connection.cursor")
    def test_health_check_does_not_expose_database_exception(self, mock_cursor):
        database_error_message = "sensitive database credentials"
        mock_cursor.side_effect = DatabaseError(database_error_message)

        response = self.client.get(reverse("healthz"))

        self.assertNotIn(database_error_message, response.content.decode())
        self.assertEqual(response.json(), {"status": "error"})

    def test_health_check_disables_caching(self):
        response = self.client.get(reverse("healthz"))

        cache_control = response.headers.get("Cache-Control", "")

        self.assertIn("no-store", cache_control)
        self.assertIn("no-cache", cache_control)

    def test_health_check_rejects_post_requests(self):
        response = self.client.post(reverse("healthz"))

        self.assertEqual(response.status_code, 405)
