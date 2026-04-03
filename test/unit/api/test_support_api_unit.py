import json
from unittest.mock import mock_open, patch

from app_api.routes.support import get_support_contacts
import pytest

@pytest.mark.unit
def test_support_contacts_format():
    fake_data = {
        "student_services": {
            "admissions": {
                "description": "Contact admissions office",
                "email": ["admissions@dal.ca"],
                "phone": ["902-111-2222"],
            },
            "registrar": {
                "description": "Contact registrar",
                "email": [],
                "phone": [],
            },
        }
    }

    with patch("builtins.open", mock_open(read_data="{}")):
        with patch("json.load", return_value=fake_data):
            response = get_support_contacts()

    content = response["content"]
    assert "DALHOUSIE SUPPORT DIRECTORY" in content
    assert "Student Services" in content
    assert "Admissions" in content
    assert "Contact admissions office" in content
    assert "admissions@dal.ca" in content
    assert "902-111-2222" in content
    assert "Registrar" in content
    assert "Contact registrar" in content

@pytest.mark.unit
def test_support_json_path():
    fake_data = {
        "student_services": {
            "admissions": {
                "description": "x",
                "email": [],
                "phone": [],
            }
        }
    }

    mocked_open = mock_open(read_data=json.dumps(fake_data))

    with patch("builtins.open", mocked_open):
        with patch("json.load", return_value=fake_data):
            get_support_contacts()

    import os
    mocked_open.assert_called_once_with(
        os.path.join("database", "support_contacts.json"), "r", encoding="utf-8"
    )