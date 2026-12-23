# rds_profile_lookup.py
#
# ProfileLookup implementation - reads directly from the accounts database
#
# Author: Taleh Malikov
##


class RdsProfileLookup:
    """
    Superseded by IdentityProfileLookup now that the Identity service exists
    and exposes GET /identity/profile/{identity_id}. No longer used by the
    webhook - kept here as a record of the interim approach taken before
    Identity was built. Reading another service's table directly is exactly
    the kind of coupling proper service boundaries exist to avoid.
    """

    def __init__(self, db_connection):
        """
        :param db_connection: a DB-API connection to the accounts database
        """
        self.db_connection = db_connection

    def get_email(self, user_id):
        """
        :param user_id: ID of the user to look up
        :return: error message on failure, or the user's email address on success
        """
        try:
            with self.db_connection.cursor() as cursor:
                cursor.execute("SELECT email FROM profiles WHERE identity_id = %s", (user_id.value,))
                row = cursor.fetchone()
        except Exception as e:
            return f"database error: {str(e)}", None

        if row is None:
            return f"no profile found for user {user_id.value}", None

        return None, row[0]

### EOF
