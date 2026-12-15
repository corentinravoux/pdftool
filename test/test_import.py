import re

import mergepdf


def test_version_is_semver():
    assert re.fullmatch(r"\d+\.\d+\.\d+", mergepdf.__version__)
