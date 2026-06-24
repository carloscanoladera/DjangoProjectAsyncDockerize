import json
import os

from django.core.management.base import BaseCommand
from django.db import connection
class Command(BaseCommand):
    help = "Populates the PostgreSQL database asynchronously reading from posts.json"

    def handle(self, *args, **options):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import User
        # Reemplaza 'tu_app' por el nombre real de tu aplicación (ej. 'blog')
        from blog.models import (Post, Comment)
        from users.models import Profile
        User = get_user_model()

        superuser_name = "carlo"
        superuser_email = "carlo@company.com"
        superuser_pass = "carlo"

        if "auth_user" not in connection.introspection.table_names():
            return
        try:
            # Verificamos si el superusuario ya existe
            if not User.objects.filter(username=superuser_name).exists():
                # create_superuser se encarga de encriptar la clave y otorgar todos los permisos
                superuser = User.objects.create_superuser(
                    username=superuser_name,
                    email=superuser_email,
                    password=superuser_pass
                )
                print(f"👑 Superusuario  creado con éxito.")
                prof, created = Profile.objects.get_or_create(user=superuser)

                if created:
                    print("Profile created for superuser")
            else:
                print(f"ℹ️ The superuser already exists.")


        except Exception as e:
            print(f"❌ Error al crear el superusuario desde código: {e}")

        # 1. CREACIÓN DEL USUARIO DE PRUEBA
        username_prueba = "prueba"
        email_prueba = "prueba@example.com"
        password_prueba = "Django1@"

        if Post.objects.count() > 0:
            print("Data still loaded")
            return

        try:
            # Buscamos si ya existe el usuario por su username
            user_instance, created = User.objects.get_or_create(
                username=username_prueba,
                defaults={'email': email_prueba}
            )

            if created:
                # set_password encripta la contraseña de forma segura en la base de datos
                user_instance.set_password(password_prueba)
                user_instance.save()
                print(f"👤 Usuario de prueba  creado con éxito (ID: {user_instance.id}).")
                Profile.objects.create(user=user_instance)
            else:
                print(f"ℹ️ El usuario  ya existe en la base de datos.")

        except Exception as e:
            print(f"❌ Error al intentar crear el usuario de prueba: {e}")

        # Abrir y leer el archivo posts.json
        try:

            current_dir = os.path.dirname(os.path.abspath(__file__))
            json_path = os.path.join(current_dir, 'posts.json')

            # Abrimos el archivo usando la ruta absoluta calculada dinámicamente
            with open(json_path, 'r', encoding='utf-8') as f:
                posts_list = json.load(f)

            for item in posts_list:
                try:
                    # Busca al autor usando el user_id del JSON
                    author_instance = User.objects.get(id=item['user_id'])

                    # Crea el post mapeando los campos exactos de tu modelo
                    new_post = Post.objects.create(
                        title=item['title'],
                        content=item['content'],
                        author=author_instance  # Usamos 'author' como define tu ForeignKey
                    )
                    print(f"✅ Cargado: '{item['title']}' por {author_instance.username}")

                    if 'comments' in item:
                        for comment_data in item['comments']:
                            # Busca al autor de este comentario específico
                            comment_author = User.objects.get(id=comment_data['user_id'])

                            # Crea el comentario amarrándolo al 'nuevo_post' creado arriba
                            Comment.objects.create(
                                post=new_post,  # Relación Uno a Muchos
                                author=comment_author,
                                text=comment_data['text']  # Cambia 'text' por el campo de tu JSON
                            )
                            print(f"  Comentario añadido de {comment_author.username}")



                except User.DoesNotExist:
                    print(f"❌ Error: El usuario con ID {item['user_id']} no existe. Crea el usuario primero.")
                except Exception as e:
                    print(f"❌ Error al guardar '{item['title']}': {e}")

        except FileNotFoundError:
            print("❌ Error: No se encontró el archivo 'posts.json' en la raíz del proyecto.")
