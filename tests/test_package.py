import plybook


def test_version_is_a_string():
    assert isinstance(plybook.__version__, str)


def test_public_names_exist():
    for name in plybook.__all__:
        assert hasattr(plybook, name)
