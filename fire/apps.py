from django.apps import AppConfig

class FireConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'fire'
    
    # Initialize Firebase when Django starts
    def ready(self):
        import fire.firebase_init
