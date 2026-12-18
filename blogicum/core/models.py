from django.db import models


# Модель можно вынести в приложение Core либо оставить в приложении Blog.
class PublishedAndCreatedAt(models.Model):
    """Абстрактная модель с флагом публикации и датой создания."""

    is_published = models.BooleanField(
        'Опубликовано',
        default=True,
        help_text='Снимите галочку, чтобы скрыть публикацию.'
    )
    created_at = models.DateTimeField('Добавлено', auto_now_add=True,)

    class Meta:
        """Модель абстрактная, таблица для неё не создаётся."""

        abstract = True
        ordering = ('created_at', )
