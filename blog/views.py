import asyncio

from asgiref.sync import sync_to_async
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.transaction import atomic, non_atomic_requests
from django.shortcuts import render, get_object_or_404, redirect, aget_object_or_404


from .models import Post, Comment
from django.views.generic import ListView, DetailView
from django.views.generic import CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.core.paginator import Paginator

import math
from django.shortcuts import render, redirect

from asgiref.sync import sync_to_async

from .forms import CommentForm, CreatePostForm, UpdatePostForm  # Importamos el formulario que creamos arriba


posts = [
    {
        'author': 'CoreyMS',
        'title': 'Blog Post 1',
        'content': 'First post content',
        'date_posted': 'August 27, 2018'
    },
    {
        'author': 'Jane Doe',
        'title': 'Blog Post 2',
        'content': 'Second post content',
        'date_posted': 'August 28, 2018'
    }
]


async def home(request):
    # Evaluamos los posts de forma asíncrona para que no bloqueen el hilo
    posts_list = [post async for post in Post.objects.all()]

    context = {
        'posts': posts_list
    }
    return render(request, 'blog/home.html', context)


from django.core.paginator import AsyncPaginator


#@non_atomic_requests
async def post_list_view_async(request):
    # 1. Definimos la consulta optimizada. (Lazy Evaluation: aún no toca SQLite)
    posts_queryset = Post.objects.all().select_related('author', 'author__profile').order_by('-date_posted')

    # 2. Instanciamos el AsyncPaginator pasándole el QuerySet directo
    paginator = AsyncPaginator(posts_queryset, 5)
    page_number = request.GET.get('page', 1)

    # 3. Obtenemos el objeto página de forma asíncrona usando 'await'
    page_obj = await paginator.apage(page_number)

    # 4. Evaluamos estrictamente los 5 posts de esta página en la memoria RAM
    evaluated_posts = [post async for post in page_obj.object_list]

    # 5. 🌟 CRÍTICO PARA SQLITE/DJANGO 6: Evaluamos las propiedades asíncronas en Python.
    # El motor de plantillas de Django no sabe hacer 'await', se las mandamos ya resueltas.
    raw_page_range = await paginator.apage_range()
    total_pages = await paginator.anum_pages()

    context = {
        'posts': evaluated_posts,
        'page_obj': page_obj,
        'custom_page_range': list(raw_page_range),  # Enviamos el rango como lista normal
        'total_pages_count': total_pages,  # Enviamos el número total de páginas
    }

    # 🌟 KEY CHECK: Separación quirúrgica de HTMX
    if request.headers.get('HX-Request'):
        # Si viene de HTMX, inyectamos únicamente el trozo de los posts
        return render(request, 'blog/partials/posts_list_fragment.html', context)

    # Standard page hit: Carga la carcasa completa
    return render(request, 'blog/home.html', context)


class UserPostListView(ListView):
    model = Post
    template_name = 'blog/user_posts.html'
    context_object_name = 'posts'
    ordering = ['-date_posted']
    paginate_by = 5
    def get_queryset(self):
        user=get_object_or_404(User, username=self.kwargs.get('username'))
        return Post.objects.filter(author=user).order_by('-date_posted')


async def user_posts_list_view_async(request, username):
    # Buscamos al usuario de forma asíncrona (lanza 404 si no existe)
    user = await aget_object_or_404(User, username=username)

    # Si la petición es de HTMX en segundo plano (Lazy Load)
    await asyncio.sleep(4)
    posts_queryset = Post.objects.filter(author=user).select_related('author', 'author__profile').order_by(
        '-date_posted')

    # 2. Instanciamos el AsyncPaginator pasándole el QuerySet directo
    paginator = AsyncPaginator(posts_queryset, 5)
    page_number = request.GET.get('page', 1)

    # 3. Obtenemos el objeto página de forma asíncrona usando 'await'
    page_obj = await paginator.apage(page_number)

    # 4. Evaluamos estrictamente los 5 posts de esta página en la memoria RAM
    evaluated_posts = [post async for post in page_obj.object_list]

    # 5. 🌟 CRÍTICO PARA SQLITE/DJANGO 6: Evaluamos las propiedades asíncronas en Python.
    # El motor de plantillas de Django no sabe hacer 'await', se las mandamos ya resueltas.
    raw_page_range = await paginator.apage_range()
    total_pages = await paginator.anum_pages()
    total_posts = await paginator.acount()

    context = {
        'count' : total_posts,
        'posts': evaluated_posts,
        'page_obj': page_obj,
        'custom_page_range': list(raw_page_range),  # Enviamos el rango como lista normal
        'total_pages_count': total_pages,  # Enviamos el número total de páginas
        'current_user': user,
    }

    # 🌟 KEY CHECK: If HTMX requested it, send ONLY the posts without the navbar/base
    if request.headers.get('HX-Request'):
        return render(request, 'blog/partials/user_posts_fragment.html', context)

    # Standard page hit: Send full home shell
    return render(request, 'blog/user_posts.html', context)



class PostDetailView(DetailView):
    model = Post

    def get_context_data(self, **kwargs):
        # 1. Obtiene el contexto por defecto de Django (que ya incluye al 'post')
        context = super().get_context_data(**kwargs)

        # 2. 'self.object' representa el post específico que el usuario está viendo
        post_actual = self.object

        # 3. Traemos sus comentarios, ordenamos por fecha (del más nuevo al más viejo) y tomamos 3
        # 1. Traemos los comentarios (ordenados cronológicamente por defecto)
        all_comments = post_actual.comments.order_by('date_commented')

        # 2. Configuramos el paginador a 3 elementos por página
        paginator = Paginator(all_comments, 3)
        count = paginator.count

        # 3. Si no hay una página en la URL (?page=), calculamos la ÚLTIMA página
        page_number = self.request.GET.get('page')
        if page_number is None:
            page_number = paginator.num_pages  # Toma el total de páginas (ej: página 4 de 4)

        # 4. Obtenemos los datos de esa página
        page_obj = paginator.get_page(page_number)

        context['comments'] = page_obj
        context['page_obj'] = page_obj
        context['count_comments'] = count

        return context


async def async_details_post_with_comments(request, pk):

    # 1. Buscamos el post por su PK usando el método asíncrono aget() (Disponible desde Django 4.1+)
    post_actual = await aget_object_or_404(
        Post.objects.select_related('author', 'author__profile'),
        pk=pk
    )
    all_comments_queryset = post_actual.comments.select_related('author').order_by('date_commented')

 # 2. Instanciamos el AsyncPaginator pasándole el QuerySet directo
    paginator = AsyncPaginator(all_comments_queryset, 3)
    page_number = await paginator.anum_pages()
    count = await paginator.acount()
    page_obj = await paginator.apage(page_number)
    comments_list = await page_obj.aget_object_list()

    context = {
        'post_actual': post_actual,
        'count_comments' : count,
        'comments': comments_list
    }
    return render(request, 'blog/post_detail.html', context)

class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    fields = [ 'title', 'content']
    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)


@login_required(login_url='/login/')
async def create_post_view_async(request):
    user_authenticated = await request.auser()
    if not user_authenticated.is_authenticated:
        return redirect('login')


    if request.method == 'POST':

        form = CreatePostForm(request.POST)
        is_valid = await sync_to_async(form.is_valid)()


        if is_valid:
            post= await sync_to_async(form.save)(commit=False)
            post.author = user_authenticated
            post.author=user_authenticated
            await post.asave()
            return redirect(post.get_absolute_url())

    else:
        form = CreatePostForm()
        return render(request, 'blog/post_form.html', {'form': form})






class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    fields = ['title', 'content']

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def test_func(self):
        post = self.get_object()
        if self.request.user == post.author:
            return True
        return False



@login_required(login_url='/login/')
async def update_post_view_async(request,pk):
    user_authenticated = await request.auser()
    if not user_authenticated.is_authenticated:
        return redirect('login')

    post = get_object_or_404(Post.objects.select_related('author'), pk=pk)
    if user_authenticated != post.author:
        raise PermissionDenied("No tienes permisos para editar este post.")

    if request.method == 'POST':

        form = UpdatePostForm(request.POST,instance=post)
        is_valid = await sync_to_async(form.is_valid)()


        if is_valid:
            post= await sync_to_async(form.save)(commit=False)
            post.author = user_authenticated
            post.author=user_authenticated
            await post.asave()
            return redirect(post.get_absolute_url())

    else:
        form = CreatePostForm()
        return render(request, 'blog/post_form.html', {'form': form})




class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin,
                    DeleteView):
    model = Post
    success_url = '/'

    def test_func(self):
        post = self.get_object()
        if self.request.user == post.author:
            return True
        return False


@login_required(login_url='/login/')
async def delete_post_view_async(request,pk):

    user_authenticated = await request.auser()
    post =await aget_object_or_404(Post, pk=pk)


    if user_authenticated != post.author:
        raise PermissionDenied
    if request.method == 'POST':
        await post.adelete()
        return redirect('blog-home')
    return render(request, 'post_confirm_delete.html', {'post': post})




class PostCommentListView(ListView):
    model = Comment
    template_name = 'blog/post_comments.html'
    context_object_name = 'comments'
    ordering = ['-date_commented']
    paginate_by = 5

    def get_context_data(self, **kwargs):
        post = get_object_or_404(Post.objects.select_related('author'), pk=self.kwargs.get('pk'))
        context=context = super().get_context_data(**kwargs)
        context['post'] = post
        return context

    def get_queryset(self):
        post = get_object_or_404(Post.objects.select_related('author'), pk=self.kwargs.get('pk'))
        return Comment.objects.filter(post=post).order_by('-date_commented')


def extract_user_data(user):
    if user.is_authenticated:
        return {
            'id': user.id,
            'is_superuser': user.is_superuser,
            'username': user.username  # Por si quieres mostrar quién está logueado
        }
    return None

async def post_comment_list_async_view(request,pk):

    user_authenticated = await request.auser()
    if not user_authenticated.is_authenticated:
        return redirect('login')


    post= await aget_object_or_404(Post.objects.select_related('author', 'author__profile'), pk=pk)
    comments_queryset = Comment.objects.filter(post=post).select_related('author', 'author__profile').order_by('-date_commented')

    asyncPaginator = AsyncPaginator(comments_queryset, 5)

    page_number = request.GET.get('page')

    if page_number is None:
        page_number = 1

    page_obj = await asyncPaginator.apage(page_number)


    # 4. Evaluamos estrictamente los 5 posts de esta página en la memoria RAM
    evaluated_comments = [comment async for comment in page_obj.object_list]

    # 5. 🌟 CRÍTICO PARA SQLITE/DJANGO 6: Evaluamos las propiedades asíncronas en Python.
    # El motor de plantillas de Django no sabe hacer 'await', se las mandamos ya resueltas.
    raw_page_range = await asyncPaginator.apage_range()
    total_pages = await asyncPaginator.anum_pages()
    count = await asyncPaginator.acount()



    context=  {
        'user': user_authenticated,
        'post': post,
        'count_comments': count,
        'comments': evaluated_comments,
        'page_number': page_number,
        'page_obj': page_obj,
        'custom_page_range': raw_page_range,
        'total_pages_count': total_pages


    }

   # 🌟 KEY CHECK: If HTMX requested it, send ONLY the posts without the navbar/base
    if request.headers.get('HX-Request'):
        return render(request, 'blog/partials/comment_list_fragment.html', context)

    return render(request, 'blog/post_comments.html', context)

class PostCommentCreateView(LoginRequiredMixin,CreateView):
    model = Comment
    template_name = 'blog/post_add_comment.html'
    fields = [ 'text']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # This fetches the Post and joins the Author table in ONE single database query
        post_actual = get_object_or_404(Post.objects.select_related('author'), pk=self.kwargs.get('pk'))
        context['post_actual'] = post_actual
        print(post_actual.author.username)

        all_comments = post_actual.comments.select_related('author').order_by('date_commented')



        # 2. Configuramos el paginador a 3 elementos por página
        paginator = Paginator(all_comments, 3)
        count = paginator.count

        # 3. Si no hay una página en la URL (?page=), calculamos la ÚLTIMA página
        page_number = self.request.GET.get('page')
        if page_number is None:
            page_number = paginator.num_pages  # Toma el total de páginas (ej: página 4 de 4)

        # 4. Obtenemos los datos de esa página
        page_obj = AsyncPaginator.get_page(page_number)

       # context['post'] = post_actual
        context['post_actual'] = post_actual
        context['comments'] = page_obj
        context['count_comments'] = count

        return context

    def form_valid(self, form):
        # Tie the newly created comment to the Post record before saving
        post_actual = get_object_or_404(Post, pk=self.kwargs.get('pk'))
        form.instance.post = post_actual
        form.instance.author = self.request.user
        return super().form_valid(form)





async def post_comment_create_view_async(request, pk):
    # 1. Async Authentication Guard
    user_authenticated = await request.auser()
    if not user_authenticated.is_authenticated:
        return redirect('login')

    # 2. Fetch the current post
    try:
        post_actual = await Post.objects.select_related('author').aget(pk=pk)
    except Post.DoesNotExist:
        return render(request, '404.html', status=404)

    print(post_actual.author.username)

    # 3. Handle Form Submissions (POST)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        is_valid = await sync_to_async(form.is_valid)()

        if is_valid:
            comment = await sync_to_async(form.save)(commit=False)
            comment.post = post_actual
            comment.author = user_authenticated
            await comment.asave()
            return redirect('comment-add', pk=pk)
    else:
        form = CommentForm()

    # ===================================================================
    # NEW PERFORMANCE STRATEGY: NO PAGINATION & SINGLE DATABASE QUERY
    # ===================================================================
    # 1. Query the database using a DESCENDING sort and slice strictly to 3 items
    # Behind the scenes: SELECT ... ORDER BY date_commented DESC LIMIT 3;
    latest_comments_queryset = Comment.objects.filter(post_id=pk).select_related('author').order_by('-date_commented')[
        :3]

    # 2. Evaluate the optimized query asynchronously into a list
    comments = [c async for c in latest_comments_queryset]

    # 3. Flip the 3 items back to chronological order (oldest to newest) for template display
    comments.reverse()

    # Optional: Get total count if your template needs to show the comment count badge
    count = await Comment.objects.filter(post_id=pk).acount()

    # Pass the variables directly. No page dictionaries required!
    context = {
        'form': form,
        'post_actual': post_actual,
        'comments': comments,  # Your loop {% for comment in comments %} runs directly on this list
        'count_comments': count,
    }

    return await sync_to_async(render)(request, 'blog/post_add_comment.html', context)



class CommentDeleteView(LoginRequiredMixin, UserPassesTestMixin,
                         DeleteView):
    model = Comment
    success_url = '/'

    def test_func(self):
        comment = self.get_object()
        if self.request.user == comment.author:
            return True
        return False

@login_required(login_url='/login/')
async def post_comment_delete_view_async(request, pk):
    user_authenticated = await request.auser()
    comment = await aget_object_or_404(Comment, pk=pk)
    await comment.adelete()
    return redirect(comment.get_absolute_url())

async def about(request):
    return render(request, 'blog/about.html', {'title': 'About'})





