import unittest
from unittest.mock import patch

import app as app_module


class FakeDB:
    def __init__(self):
        self.user_states = {}

    def get_user_state(self, number):
        return self.user_states.get(number)

    def save_user_state(self, number, state):
        self.user_states[number] = state

    def reset_user_state(self, number):
        self.user_states.pop(number, None)

    def usuario_banido(self, number):
        return False


class ServiceMenuNoMediaTest(unittest.TestCase):
    def test_main_menu_option_1_returns_text_menu_without_media(self):
        fake_db = FakeDB()
        number = "+5511999999999"
        fake_db.user_states[number] = {
            "number": number,
            "ProfileName": "Cliente",
            "channel": "whatsapp",
            "status": "main",
            "messages": [],
            "last_message_sid": "OLD_SMS"
        }

        with patch.object(app_module, "db", fake_db), \
             patch.object(app_module.admin_manager, "is_admin", return_value=False):
            client = app_module.app.test_client()
            response = client.post(
                "/",
                data={
                    "Body": "1",
                    "From": "whatsapp:+5511999999999",
                    "ProfileName": "Cliente",
                    "MessageSid": "SM123"
                }
            )

        body = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("Cardápio de Serviços", body)
        self.assertIn("Corte de cabelo", body)
        self.assertNotIn("<Media>", body)


if __name__ == "__main__":
    unittest.main()
