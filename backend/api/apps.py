from django.apps import AppConfig


# Los motores se registran cuando Django termina de cargar las aplicaciones.
class ApiConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api"

    def ready(self):
        from .games import register_engines

        register_engines()
