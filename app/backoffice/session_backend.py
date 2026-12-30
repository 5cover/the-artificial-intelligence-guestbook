"""Django's database session implementation using the private session table."""

from django.contrib.sessions.backends.db import SessionStore as DatabaseSessionStore

from backoffice.models import ModeratorSession


class SessionStore(DatabaseSessionStore):
    @classmethod
    def get_model_class(cls) -> type[ModeratorSession]:
        return ModeratorSession
