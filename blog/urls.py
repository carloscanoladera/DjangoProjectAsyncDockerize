from django.urls import path


from .views import (
    PostDetailView, PostCreateView,
    DeleteView, PostUpdateView,
    PostDeleteView, UserPostListView, post_list_view_async, CommentDeleteView, PostCommentListView,
    PostCommentCreateView, async_details_post_with_comments, post_comment_create_view_async, create_post_view_async
, update_post_view_async, delete_post_view_async, post_comment_delete_view_async, post_comment_list_async_view)




from . import views

from . import views

urlpatterns = [
    path('', post_list_view_async, name='blog-home'),

    path('user/<str:username>/', views.user_posts_list_view_async, name='user-posts'),
    path('about/', views.about, name='blog-about'),

    path('about/', views.about, name='blog-about'),
    path('post/<int:pk>/', async_details_post_with_comments, name='post-detail'),

    path('post/new/', create_post_view_async, name='post-create'),
    path('post/<int:pk>/update/', update_post_view_async, name='post-update'),
    path('post/<int:pk>/delete/', delete_post_view_async, name='post-delete'),

    path('post/comment/<int:pk>/delete/', post_comment_delete_view_async, name='comment-delete'),

    path('post/<int:pk>/comments/', post_comment_list_async_view, name='comment-show'),
    path('post/<int:pk>/add_comments/', post_comment_create_view_async, name='comment-add'),
]
