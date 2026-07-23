"""Compatibilité anciens imports de schémas notifications.

Le schéma officiel est dans app.schemas.notification.
Ce fichier reste pour éviter les erreurs si un ancien endpoint importe encore
app.schemas.notification_schema.
"""

from app.schemas.notification import NotificationOut, NotificationReadResponse

__all__ = ["NotificationOut", "NotificationReadResponse"]
