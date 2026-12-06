from streamlit.testing.v1 import AppTest

def test_app_renders_without_exception():
    at = AppTest.from_file("app.py", default_timeout=120)
    at.run()
    assert len(at.exception) == 0
