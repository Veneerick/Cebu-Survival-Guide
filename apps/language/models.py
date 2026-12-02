from django.db import models


class Word(models.Model):
    """One entry of the small Cebuano - English - Korean phrasebook dictionary."""
    CATEGORIES = [
        ('greetings', 'Greetings & courtesy'), ('questions', 'Question words'), ('directions', 'Directions'),
        ('transport', 'Transport & tickets'), ('shopping', 'Shopping & money'), ('food', 'Food & drink'),
        ('emergency', 'Emergency & health'), ('numbers', 'Numbers'), ('time', 'Time'), ('general', 'Everyday words'),
    ]

    cebuano = models.CharField(max_length=80)
    english = models.CharField(max_length=120)
    korean = models.CharField(max_length=80, help_text='Hangul, polite form')
    romanization = models.CharField(max_length=120, blank=True, help_text='Korean in Latin letters (Revised Romanization)')
    category = models.CharField(max_length=12, choices=CATEGORIES, default='general')
    part_of_speech = models.CharField(max_length=20, blank=True, help_text='noun, verb, phrase...')
    meaning = models.TextField(help_text='What it means and how it is used')
    example = models.CharField(max_length=160, blank=True, help_text='Example sentence in Cebuano')
    example_en = models.CharField(max_length=160, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'cebuano']
        unique_together = [('cebuano', 'english')]

    def __str__(self):
        return f'{self.cebuano} = {self.english} / {self.korean}'
