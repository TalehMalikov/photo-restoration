# config.py
#
# Environment/config loading shared across all services
#
# Author: Taleh Malikov
##

import os


def get_env(name, default=None, required=False):
    """
    :param name: environment variable name
    :param default: value to use if not set
    :param required: if True, raises when missing and no default was given
    :return: the environment variable's value
    :raises RuntimeError: if required is True and the variable is missing
    """
    value = os.environ.get(name, default)
    if required and value is None:
        raise RuntimeError(f"missing required environment variable: {name}")
    return value

### EOF
