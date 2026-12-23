# identity_profile_lookup.py
#
# ProfileLookup implementation - calls the Identity service's API
#
# Author: Taleh Malikov
##

import requests

from common.session import service_headers

class IdentityProfileLookup:
    """
    ProfileLookup implementation backed by a real call to Identity's API.
    Replaces RdsProfileLookup now that Identity exists - Notification no
    longer needs to read Identity's table directly.
    """

    def __init__(self, identity_base_url):
        """
        :param identity_base_url: base URL of the Identity service
        """
        self.identity_base_url = identity_base_url

    def get_email(self, user_id):
        """
        :param user_id: ID of the user to look up
        :return: error message on failure, or the user's email address on success
        """
        try:
            response = requests.get(f"{self.identity_base_url}/identity/profile/{user_id.value}", headers=service_headers(user_id), timeout=5)
            response.raise_for_status()
            return None, response.json()["email"]
        except requests.RequestException as e:
            return f"identity service error: {str(e)}", None

### EOF
