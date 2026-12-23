# logging.py
#
# Logging setup shared across all services
#
# Author: Taleh Malikov
##

import logging


def get_logger(name):
    """
    :param name: logger name, typically __name__ of the calling module
    :return: a configured logger that writes to the console
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger

### EOF
