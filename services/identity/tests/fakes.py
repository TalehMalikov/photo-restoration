# fakes.py
#
# In-memory fakes for Identity's outbound ports, used by unit tests
#
# Author: Taleh Malikov
##


class FakeIdentityProvider:
    """In-memory stand-in for IdentityProvider. Pre-load `identities[auth_code]` before use."""

    def __init__(self):
        self.identities = {}

    def resolve_identity(self, auth_code):
        identity = self.identities.get(auth_code)
        if identity is None:
            return f"invalid auth code: {auth_code}", None
        return None, identity


class FakeUserRepository:
    """In-memory stand-in for UserRepository."""

    def __init__(self):
        self.profiles = {}

    def save(self, profile):
        self.profiles[profile.identity_id.value] = profile
        return None

    def get_by_id(self, identity_id):
        return None, self.profiles.get(identity_id.value)

### EOF
