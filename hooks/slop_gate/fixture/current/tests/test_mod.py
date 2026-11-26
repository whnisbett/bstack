import pytest


def test_value():
    assert 1 == 1


@pytest.mark.skip
def test_later():
    pass
