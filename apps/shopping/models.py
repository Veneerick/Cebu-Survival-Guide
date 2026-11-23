from django.db import models


class ShopPlace(models.Model):
    KINDS = [('mall', 'Malls'), ('market', 'Public markets'), ('souvenir', 'Souvenirs & pasalubong'),
             ('ukay', 'Thrift (ukay-ukay)'), ('grocery', 'Groceries')]
    PRICE = [('$', 'Budget'), ('$$', 'Mid-range'), ('$$$', 'Premium')]

    name = models.CharField(max_length=120)
    kind = models.CharField(max_length=10, choices=KINDS)
    area = models.CharField(max_length=80)
    description = models.TextField()
    best_for = models.CharField(max_length=160)
    price_range = models.CharField(max_length=3, choices=PRICE, default='$$')
    haggling_ok = models.BooleanField(default=False, help_text='Is bargaining normal here?')
    best_time = models.CharField(max_length=120, blank=True)
    insider_tip = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['kind', 'name']

    def __str__(self):
        return self.name


class Souvenir(models.Model):
    """What to buy. `place` is the foreign key to the shop/market that sells it."""
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255)
    typical_price = models.CharField(max_length=60, help_text='Approximate; confirm on the spot.')
    place = models.ForeignKey(ShopPlace, on_delete=models.SET_NULL, null=True, blank=True, related_name='souvenirs')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class ShopTip(models.Model):
    TOPICS = [('bargain', 'Bargaining'), ('pay', 'Payment & money'), ('scam', 'Avoiding scams'),
              ('quality', 'Checking quality'), ('logistics', 'Getting around & carrying goods')]
    topic = models.CharField(max_length=10, choices=TOPICS)
    title = models.CharField(max_length=120)
    body = models.TextField()
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['topic', 'order']

    def __str__(self):
        return self.title
