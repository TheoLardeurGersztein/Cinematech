from django.apps import AppConfig
from django.db.backends.signals import connection_created


def configure_sqlite(sender, connection, **kwargs):
    """WAL journal (readers do not block the writer) and a busy timeout, on every new SQLite connection."""
    if connection.vendor != "sqlite":
        return
    cursor = connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA synchronous=NORMAL;")
    cursor.execute("PRAGMA busy_timeout=20000;")
    cursor.close()


class MediaManagementConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "media_management"

    def ready(self):
        connection_created.connect(configure_sqlite, dispatch_uid="cinematech-sqlite-pragmas")
