from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.timezone import now
from django.views.generic import CreateView, DeleteView, UpdateView

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, CommentLike, Post

User = get_user_model()
# Надо исправить:
# Вызов now() на уровне модуля недопустим.
# POSTS = Post.objects.filter(..., pub_date__lt=now(),) Так делать нельзя.
# NOW = now()


class PostMixin:
    """Общие настройки для редактирования и удаления поста."""

    model = Post
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'

    def dispatch(self, request, *args, **kwargs):
        """Пускает только автора поста, остальных - на страницу поста."""
        post = get_object_or_404(Post, pk=kwargs['post_id'])
        if post.author != request.user:
            return redirect('blog:post_detail', post_id=post.pk)
        return super().dispatch(request, *args, **kwargs)


class PostCreateView(LoginRequiredMixin, CreateView):
    """Создание публикации."""

    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'

    def form_valid(self, form):
        """Делает автором поста текущего пользователя."""
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        """Возвращает адрес профиля автора."""
        return reverse('blog:profile', args=[self.request.user.username])


class PostUpdateView(LoginRequiredMixin, PostMixin, UpdateView):
    """Редактирование публикации."""

    form_class = PostForm

    def get_success_url(self):
        """Возвращает адрес отредактированного поста."""
        return reverse('blog:post_detail', args=[self.object.pk])


class PostDeleteView(LoginRequiredMixin, PostMixin, DeleteView):
    """Удаление публикации."""

    def get_success_url(self):
        """Возвращает адрес профиля автора."""
        return reverse('blog:profile', args=[self.request.user.username])
# Надо исправить:
# Выносим повторяющийся код в функцию.
# Можно лучше:
# Можно рассказать про менеджеры моделей и queryset и вынести туда.


def filtered_select_posts(posts):
    """Оставляет опубликованные посты и считает комментарии."""
    return posts.select_related(
        'author', 'category', 'location'
    ).filter(
        is_published=True,
        pub_date__lte=now(),
        category__is_published=True,
    ).annotate(comment_count=Count('comments')).order_by('-pub_date')


def index(request):
    """Главная страница с постами по страницам."""
    posts = filtered_select_posts(Post.objects)
    return render(request, 'blog/index.html',
                  {'page_obj': get_page_obj(request, posts)})


def post_detail(request, post_id):
    """Страница поста с комментариями."""
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        post = get_object_or_404(filtered_select_posts(Post.objects),
                                 pk=post_id)
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': CommentForm(),
        'comments': get_comments_with_likes(post, request.user),
    })


def get_comments_with_likes(post, user):
    """Возвращает комментарии поста с числом лайков."""
    comments = post.comments.select_related('author').annotate(
        like_count=Count('likes')
    )
    if user.is_authenticated:
        comments = comments.annotate(liked=Exists(
            CommentLike.objects.filter(comment=OuterRef('pk'), user=user)
        ))
    return comments


@login_required
def toggle_comment_like(request, post_id, comment_id):
    """Ставит или снимает лайк с комментария."""
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if request.method == 'POST':
        like, created = CommentLike.objects.get_or_create(
            comment=comment, user=request.user
        )
        if not created:
            like.delete()
    return redirect('blog:post_detail', post_id=post_id)


def category_posts(request, category_slug):
    """Страница опубликованных постов категории."""
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )
    # Можно лучше:
    # Напоминаем, что достать посты можно из категории, используя related_name.
    post_list = filtered_select_posts(category.posts)
    # Надо исправить:
    # Фильтрация по категории должна происходить по объекту, а не по слаг.
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': get_page_obj(
            request,
            post_list,
        )
    })


def get_page_obj(request, queryset, per_page=10):
    """Возвращает нужную страницу пагинатора."""
    paginator = Paginator(queryset, per_page)
    return paginator.get_page(request.GET.get('page'))


def profile(request, username):
    """Страница профиля пользователя с его постами."""
    profile = get_object_or_404(User, username=username)
    posts = profile.posts.all()
    if request.user != profile:
        posts = filtered_select_posts(posts)
    else:
        posts = posts.select_related(
            'author', 'category', 'location'
        ).annotate(comment_count=Count('comments')).order_by('-pub_date')
    return render(request, 'blog/profile.html', {
        'profile': profile,
        'page_obj': get_page_obj(request, posts),
    })


@login_required
def add_comment(request, post_id):
    """Добавляет комментарий к посту."""
    post = get_object_or_404(Post, pk=post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
    return redirect('blog:post_detail', post_id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    """Редактирование своего комментария."""
    comment = get_object_or_404(
        Comment, pk=comment_id, post_id=post_id, author=request.user
    )
    form = CommentForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html',
                  {'form': form, 'comment': comment})


@login_required
def delete_comment(request, post_id, comment_id):
    """Удаление своего комментария."""
    comment = get_object_or_404(
        Comment, pk=comment_id, post_id=post_id, author=request.user
    )
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})


@login_required
def edit_profile(request):
    """Редактирование своего профиля."""
    form = ProfileForm(request.POST or None, instance=request.user)
    if form.is_valid():
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/user.html', {'form': form})
