import pytest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from app import app


@pytest.fixture
def client():
    app.config['TESTING'] = True
    return app.test_client()
