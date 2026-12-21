from django.apps import AppConfig


class CommonConfig(AppConfig):
    name = 'common'

    def ready(self):
        from common.audit import register_configured_models

        register_configured_models()
