from rest_framework import serializers
from .models import Post  # Asegúrate de tener tu modelo Post creado

class PostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = '__all__'  # Esto envía todos los campos. Puedes listar específicos: ['id', 'title', 'content']
