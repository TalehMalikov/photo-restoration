# globus_identity_provider.py
#
# IdentityProvider implementation backed by Globus Auth
#
# Author: Taleh Malikov
##

import requests


class GlobusIdentityProvider:
    """IdentityProvider implementation backed by Globus Auth's OAuth2 authorization-code flow."""

    def __init__(self, client_id, client_secret, redirect_uri, token_url, userinfo_url):
        """
        :param client_id: Globus Auth application client ID
        :param client_secret: Globus Auth application client secret
        :param redirect_uri: registered OAuth2 redirect URI
        :param token_url: Globus Auth token exchange endpoint
        :param userinfo_url: Globus Auth userinfo endpoint
        """
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.token_url = token_url
        self.userinfo_url = userinfo_url

    def resolve_identity(self, auth_code):
        """
        :param auth_code: authorization code returned by Globus Auth's login redirect
        :return: error message on failure, or a dict with identity_id/name/email/institution on success
        """
        try:
            token_response = requests.post(
                self.token_url,
                data={"grant_type": "authorization_code", "code": auth_code, "redirect_uri": self.redirect_uri},
                auth=(self.client_id, self.client_secret),
                timeout=10,
            )
            token_response.raise_for_status()
            access_token = token_response.json()["access_token"]
        except requests.RequestException as e:
            return f"globus token exchange error: {str(e)}", None

        try:
            userinfo_response = requests.get(
                self.userinfo_url, headers={"Authorization": f"Bearer {access_token}"}, timeout=10
            )
            userinfo_response.raise_for_status()
            userinfo = userinfo_response.json()
        except requests.RequestException as e:
            return f"globus userinfo error: {str(e)}", None

        return None, {
            "identity_id": userinfo["sub"],
            "name": userinfo.get("name", ""),
            "email": userinfo.get("email", ""),
            "institution": userinfo.get("organization", ""),
        }

### EOF
