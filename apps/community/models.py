from django.conf import settings
from django.db import models
from django.urls import reverse

User = settings.AUTH_USER_MODEL

# A community note becomes visible on the post once enough readers have rated it
# and a clear majority found it helpful (a simplified take on X/Twitter's notes).
NOTE_MIN_RATINGS = 3
NOTE_HELPFUL_RATIO = 0.6


class Post(models.Model):
    CATEGORIES = [('experience', 'Experience'), ('question', 'Question'), ('warning', 'Warning / Alert'),
                  ('deal', 'Deal / Price'), ('recommendation', 'Recommendation'), ('other', 'Other')]

    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='community_posts')
    title = models.CharField(max_length=140)
    body = models.TextField(max_length=3000)
    category = models.CharField(max_length=15, choices=CATEGORIES, default='experience')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('community:detail', args=[self.pk])

    # --- community notes (uses prefetched notes__ratings when available) ---
    def notes_with_status(self):
        notes = list(self.notes.all())
        for n in notes:
            n.compute()
        return notes

    def shown_note(self):
        """The best note that readers rated helpful, or None."""
        helpful = [n for n in self.notes_with_status() if n.status == 'helpful']
        return max(helpful, key=lambda n: (n.helpful_votes, n.pk), default=None)

    def pending_note_count(self):
        return sum(1 for n in self.notes_with_status() if n.status == 'pending')


class Like(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='community_likes')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('post', 'user')]


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='community_comments')
    body = models.TextField(max_length=1000)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created']


class CommunityNote(models.Model):
    """Reader-written fact check / extra context attached to a post."""
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='notes')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='community_notes')
    body = models.TextField(max_length=800)
    source_url = models.URLField(blank=True, help_text='Link to a source that supports this note.')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created']
        unique_together = [('post', 'author')]  # one note per person per post

    def compute(self):
        ratings = list(self.ratings.all())
        self.total_votes = len(ratings)
        self.helpful_votes = sum(1 for r in ratings if r.helpful)
        self.unhelpful_votes = self.total_votes - self.helpful_votes
        if self.total_votes < NOTE_MIN_RATINGS:
            self.status = 'pending'
        elif self.helpful_votes / self.total_votes >= NOTE_HELPFUL_RATIO:
            self.status = 'helpful'
        else:
            self.status = 'not_helpful'
        return self.status


class NoteRating(models.Model):
    note = models.ForeignKey(CommunityNote, on_delete=models.CASCADE, related_name='ratings')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='community_note_ratings')
    helpful = models.BooleanField()

    class Meta:
        unique_together = [('note', 'user')]  # one rating per person per note


class Report(models.Model):
    """A user flagging a post for moderators."""
    REASONS = [('false', 'False or misleading'), ('spam', 'Spam or advertising'),
               ('abuse', 'Abusive or hateful'), ('danger', 'Unsafe advice'), ('other', 'Other')]
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='reports')
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='community_reports')
    reason = models.CharField(max_length=10, choices=REASONS)
    details = models.CharField(max_length=300, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created']
        unique_together = [('post', 'reporter')]


class ModerationLog(models.Model):
    """Permanent record of removals (kept even after the content is deleted)."""
    moderator = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='moderation_actions')
    action = models.CharField(max_length=40)
    target = models.CharField(max_length=200)
    target_author = models.CharField(max_length=150, blank=True)
    reason = models.CharField(max_length=300)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']
