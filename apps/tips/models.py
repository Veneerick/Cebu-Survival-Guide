from django.db import models


class TipCategory(models.Model):
    """MAIN table (primary key: id). One category has many tips."""
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True)
    badge = models.CharField(max_length=5, default='amb', help_text='blu / grn / amb / mag')

    class Meta:
        verbose_name_plural = 'tip categories'
        ordering = ['id']

    def __str__(self):
        return self.name


class Tip(models.Model):
    """RELATED table. Foreign key `category` -> TipCategory.id (many-to-one)."""
    category = models.ForeignKey(TipCategory, on_delete=models.CASCADE, related_name='tips')
    title = models.CharField(max_length=120)
    body = models.TextField()

    class Meta:
        ordering = ['category_id', 'id']

    def __str__(self):
        return self.title
