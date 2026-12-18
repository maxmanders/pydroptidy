import logging
import subprocess
import sys

from pydroptidy import log_config, tidy


def test_importing_pydroptidy_does_not_configure_logging():
    result = subprocess.run(
        [sys.executable, "-c", "import logging, pydroptidy; print(len(logging.getLogger().handlers))"],
        capture_output=True,
        check=True,
        text=True,
    )

    assert result.stdout.strip() == "0"


def test_setup_keeps_existing_loggers_enabled():
    logger = logging.getLogger(tidy.__name__)

    log_config.setup_logging()

    assert not logger.disabled
    assert logger.isEnabledFor(logging.INFO)
