from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest


def fake_get(url, **kwargs):
    # Pretend to be the backend
    response = MagicMock(ok=True, status_code=200)
    response.json.return_value = [{"id": 1, "name": "Rahul"}]
    return response


@patch("requests.get", fake_get)
def test_chat_page_loads():
    app = AppTest.from_file("frontend.py").run()
    assert not app.exception
    assert app.header[0].value == "Chat"


@patch("requests.get", fake_get)
def test_login_form_shows():
    app = AppTest.from_file("frontend.py").run()
    app.sidebar.radio[0].set_value("Approvals").run()
    assert not app.exception
    assert len(app.text_input) == 2