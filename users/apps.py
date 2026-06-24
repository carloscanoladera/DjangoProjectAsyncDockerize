from django.apps import AppConfig


class UsersConfig(AppConfig):
    name = 'users'
#The ready() method executes only after Django has successfully loaded the registry of all applications and models. Importing signals here ensures that the sender models actually exist in memory.
    def ready(self):
        import users.signals
