from config.settings.django import env


DATABASES = {"default": env.db()}
