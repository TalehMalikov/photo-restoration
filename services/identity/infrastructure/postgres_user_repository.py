# postgres_user_repository.py
#
# UserRepository implementation backed by RDS/Postgres
#
# Author: Taleh Malikov
##

from shared_kernel.user_id import UserId
from services.identity.domain.user_profile import UserProfile, UserRole


def ensure_schema(db_connection):
    """
    Creates the profiles table if it doesn't exist yet. Run when the Identity
    API starts, since the RDS database can't be reached from outside the VPC.
    :param db_connection: a DB-API connection to the accounts database
    """
    with db_connection.cursor() as cursor:
        # Serializes concurrent starts: CREATE TABLE IF NOT EXISTS can still race.
        cursor.execute("SELECT pg_advisory_xact_lock(726001)")
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                identity_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                institution TEXT NOT NULL,
                role TEXT NOT NULL
            )
            """
        )
    db_connection.commit()


class PostgresUserRepository:
    """UserRepository implementation backed by RDS/Postgres."""

    def __init__(self, db_connection):
        """
        :param db_connection: a DB-API connection to the accounts database
        """
        self.db_connection = db_connection

    def save(self, profile):
        """
        :param profile: the UserProfile to save (insert, or update on conflict)
        :return: error message on failure, or None on success
        """
        try:
            with self.db_connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO profiles (identity_id, name, email, institution, role)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (identity_id) DO UPDATE
                    SET name = EXCLUDED.name,
                        email = EXCLUDED.email,
                        institution = EXCLUDED.institution,
                        role = EXCLUDED.role
                    """,
                    (profile.identity_id.value, profile.name, profile.email, profile.institution, profile.role.value),
                )
            self.db_connection.commit()
            return None
        except Exception as e:
            self.db_connection.rollback()
            return f"database error: {str(e)}"

    def get_by_id(self, identity_id):
        """
        :param identity_id: ID of the user to fetch
        :return: (error message, None) on failure, or (None, UserProfile or None) on success
        """
        try:
            with self.db_connection.cursor() as cursor:
                cursor.execute(
                    "SELECT identity_id, name, email, institution, role FROM profiles WHERE identity_id = %s",
                    (identity_id.value,),
                )
                row = cursor.fetchone()
        except Exception as e:
            return f"database error: {str(e)}", None

        if row is None:
            return None, None

        profile = UserProfile(
            identity_id=UserId.from_string(row[0]), name=row[1], email=row[2], institution=row[3], role=UserRole(row[4])
        )
        return None, profile

### EOF
