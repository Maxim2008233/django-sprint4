from django import forms
from django.contrib.auth import get_user_model

from .models import Comment, Post

User = get_user_model()


class PostForm(forms.ModelForm):
    """Форма создания и редактирования публикации."""

    class Meta:
        """Все поля поста, кроме автора."""

        model = Post
        exclude = ('author',)
        widgets = {
            'pub_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class CommentForm(forms.ModelForm):
    """Форма комментария."""

    class Meta:
        """В форме только текст комментария."""

        model = Comment
        fields = ('text',)


class ProfileForm(forms.ModelForm):
    """Форма редактирования профиля."""

    class Meta:
        """Поля пользователя, которые можно менять."""

        model = User
        fields = ('first_name', 'last_name', 'username', 'email')
