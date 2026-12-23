# identity_client.py
#
# HTTP client for calling the Identity service's profile endpoint
#
# Author: Taleh Malikov
##

import requests

from common.session import service_headers

def fetch_user_role(identity_base_url, user_id):
    """
    :param identity_base_url: base URL of the Identity service
    :param user_id: ID of the user to look up
    :return: error message on failure, or the user's role string on success
    """
    try:
        response = requests.get(f"{identity_base_url}/identity/profile/{user_id.value}", headers=service_headers(user_id), timeout=5)
        response.raise_for_status()
        return None, response.json()["role"]
    except requests.RequestException as e:
        return f"identity service error: {str(e)}", None

### EOF
