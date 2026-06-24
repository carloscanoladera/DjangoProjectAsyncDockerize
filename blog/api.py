# blog/api.py
from ninja import NinjaAPI, Schema
from ninja.security import django_auth
from django.core.paginator import AsyncPaginator
from blog.models import Post
from typing import List
from datetime import datetime
from .schemas import PostInSchema, PostOutSchema,SuccessSchema

# Initialize the API engine with clean namespace matching to handle slashes smoothly
api = NinjaAPI(title="DevBlog Async REST API", urls_namespace="async_api")





# 🔓 PUBLIC GET ENDPOINT: Highly scalable, lazy evaluation for lists
@api.get("/posts/", response=List[PostOutSchema])
async def list_posts_async(request, page: int = 1):
    # One clean SQL JOIN to grab everything needed upfront
    posts_queryset = Post.objects.all().select_related('author', 'author__profile').order_by('-date_posted')

    paginator = AsyncPaginator(posts_queryset, 5)
    page_obj = await paginator.apage(page)

    # Return the clean database object block; Ninja handles JSON compiling natively
    return [post async for post in page_obj.object_list]


# 🔒 SECURE POST ENDPOINT: Restricted explicitly via django_auth session middleware
@api.post("/posts/", response=SuccessSchema, auth=django_auth)
async def crear_post_async(request, data: PostInSchema):
    # request.auth extracts the safe, authenticated User object from cookies
    active_user = request.auth

    # Strictly non-blocking SQL row insertion using Django 6's native .acreate()
    nuevo_post = await Post.objects.acreate(
        title=data.title,
        content=data.content,
        author=active_user  # Bound straight to the User model, ignoring profile tables
    )

    return {
        "success": True,
        "message": f"Post '{nuevo_post.title}' created successfully by {active_user.username}.",
        "post_id": nuevo_post.id
    }