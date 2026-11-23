from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .models import (Comment, CommunityNote, Like, ModerationLog, NoteRating, Post, Report)


class CommunityBase(TestCase):
    def setUp(self):
        self.author = User.objects.create_user('author', password='x')
        self.other = User.objects.create_user('other', password='x')
        self.mod = User.objects.create_user('mod', password='x')
        self.mod.groups.add(Group.objects.create(name='Moderators'))
        self.post = Post.objects.create(author=self.author, title='A post title', body='x' * 30)

    def login(self, user):
        self.client.force_login(user)


class AccessTests(CommunityBase):
    def test_feed_and_detail_public(self):
        self.assertEqual(self.client.get(reverse('community:feed')).status_code, 200)
        self.assertEqual(self.client.get(self.post.get_absolute_url()).status_code, 200)

    def test_actions_require_login_and_post(self):
        r = self.client.post(reverse('community:like', args=[self.post.pk]))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Like.objects.count(), 0)
        self.login(self.other)
        self.assertEqual(self.client.get(reverse('community:like', args=[self.post.pk])).status_code, 405)

    def test_create_post(self):
        self.login(self.other)
        r = self.client.post(reverse('community:create'), {'category': 'question', 'title': 'Hello there', 'body': 'y' * 25})
        self.assertEqual(Post.objects.filter(author=self.other).count(), 1)
        self.assertEqual(r.status_code, 302)
        r = self.client.post(reverse('community:create'), {'category': 'question', 'title': 'Hi', 'body': 'short'})
        self.assertEqual(r.status_code, 200)  # validation errors, nothing saved
        self.assertEqual(Post.objects.filter(author=self.other).count(), 1)

    def test_html_is_escaped(self):
        Post.objects.create(author=self.author, title='<script>alert(1)</script>', body='<b>bold</b>' * 5)
        html = self.client.get(reverse('community:feed')).content.decode()
        self.assertNotIn('<script>alert(1)</script>', html)


class LikeCommentTests(CommunityBase):
    def test_like_toggle_and_count(self):
        self.login(self.other)
        url = reverse('community:like', args=[self.post.pk])
        self.client.post(url)
        self.assertEqual(self.post.likes.count(), 1)
        self.client.post(url)
        self.assertEqual(self.post.likes.count(), 0)

    def test_comment(self):
        self.login(self.other)
        self.client.post(reverse('community:comment', args=[self.post.pk]), {'body': 'Nice'})
        self.assertEqual(Comment.objects.count(), 1)
        self.client.post(reverse('community:comment', args=[self.post.pk]), {'body': '   '})
        self.assertEqual(Comment.objects.count(), 1)


class NoteTests(CommunityBase):
    def make_note(self):
        return CommunityNote.objects.create(post=self.post, author=self.other, body='Context that is long enough.')

    def rate(self, note, n_helpful, n_not):
        for i in range(n_helpful + n_not):
            u = User.objects.create_user(f'rater{User.objects.count()}')
            NoteRating.objects.create(note=note, user=u, helpful=i < n_helpful)

    def test_status_thresholds(self):
        n = self.make_note()
        self.assertEqual(n.compute(), 'pending')
        self.rate(n, 2, 0)
        self.assertEqual(n.compute(), 'pending')            # fewer than 3 ratings
        self.rate(n, 1, 0)
        self.assertEqual(n.compute(), 'helpful')            # 3/3
        n2 = CommunityNote.objects.create(post=self.post, author=self.mod, body='Another long enough note.')
        self.rate(n2, 1, 2)
        self.assertEqual(n2.compute(), 'not_helpful')       # 1/3 helpful

    def test_only_helpful_note_is_shown(self):
        n = self.make_note()
        self.assertIsNone(self.post.shown_note())
        self.rate(n, 3, 0)
        self.assertEqual(self.post.shown_note().pk, n.pk)
        html = self.client.get(self.post.get_absolute_url()).content.decode()
        self.assertIn('Readers added context', html)

    def test_cannot_note_or_rate_own(self):
        self.login(self.author)
        self.client.post(reverse('community:note', args=[self.post.pk]), {'body': 'My own note here...', 'source_url': ''})
        self.assertEqual(CommunityNote.objects.count(), 0)
        n = self.make_note()
        self.login(self.other)
        self.client.post(reverse('community:rate_note', args=[n.pk]), {'value': 'helpful'})
        self.assertEqual(NoteRating.objects.count(), 0)

    def test_one_note_and_rating_changes(self):
        self.login(self.other)
        url = reverse('community:note', args=[self.post.pk])
        self.client.post(url, {'body': 'A properly long note text.', 'source_url': 'https://example.org/a'})
        self.client.post(url, {'body': 'A second long note attempt.', 'source_url': ''})
        self.assertEqual(CommunityNote.objects.count(), 1)
        note = CommunityNote.objects.get()
        self.login(self.mod)
        rate = reverse('community:rate_note', args=[note.pk])
        self.client.post(rate, {'value': 'helpful'})
        self.client.post(rate, {'value': 'not_helpful'})  # changes vote, not a second vote
        self.assertEqual(NoteRating.objects.count(), 1)
        self.assertFalse(NoteRating.objects.get().helpful)
        self.assertEqual(self.client.post(rate, {'value': 'bogus'}).status_code, 403)


class ModerationTests(CommunityBase):
    def test_moderator_can_delete_with_reason_and_is_logged(self):
        self.login(self.mod)
        url = reverse('community:delete_post', args=[self.post.pk])
        r = self.client.post(url, {'reason': ''})
        self.assertEqual(r.status_code, 200)                 # reason required
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())
        self.client.post(url, {'reason': 'Misleading safety advice'})
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())
        log = ModerationLog.objects.get()
        self.assertEqual((log.moderator, log.target_author, log.reason), (self.mod, 'author', 'Misleading safety advice'))

    def test_regular_user_cannot_delete_others_content(self):
        self.login(self.other)
        self.assertEqual(self.client.post(reverse('community:delete_post', args=[self.post.pk]), {'reason': 'x'}).status_code, 403)
        c = Comment.objects.create(post=self.post, author=self.author, body='hi')
        self.assertEqual(self.client.post(reverse('community:delete_comment', args=[c.pk]), {'reason': 'x'}).status_code, 403)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_author_can_delete_own_without_log(self):
        self.login(self.author)
        self.client.post(reverse('community:delete_post', args=[self.post.pk]))
        self.assertFalse(Post.objects.exists())
        self.assertEqual(ModerationLog.objects.count(), 0)

    def test_moderator_can_delete_comment_and_note(self):
        c = Comment.objects.create(post=self.post, author=self.other, body='spam')
        n = CommunityNote.objects.create(post=self.post, author=self.other, body='bad note text here')
        self.login(self.mod)
        self.client.post(reverse('community:delete_comment', args=[c.pk]), {'reason': 'spam'})
        self.client.post(reverse('community:delete_note', args=[n.pk]), {'reason': 'wrong'})
        self.assertEqual((Comment.objects.count(), CommunityNote.objects.count(), ModerationLog.objects.count()), (0, 0, 2))

    def test_moderation_page_access(self):
        url = reverse('community:moderation')
        self.assertEqual(self.client.get(url).status_code, 302)      # anonymous -> login
        self.login(self.other)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.login(self.mod)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_report_flow(self):
        self.login(self.other)
        url = reverse('community:report', args=[self.post.pk])
        self.client.post(url, {'reason': 'false', 'details': 'not true'})
        self.client.post(url, {'reason': 'spam', 'details': ''})      # duplicate ignored
        self.assertEqual(Report.objects.count(), 1)
        self.login(self.mod)
        self.assertContains(self.client.get(reverse('community:moderation')), 'A post title')
        self.client.post(reverse('community:dismiss_report', args=[self.post.pk]))
        self.assertTrue(Report.objects.get().resolved)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_cannot_report_own_post(self):
        self.login(self.author)
        self.client.post(reverse('community:report', args=[self.post.pk]), {'reason': 'spam'})
        self.assertEqual(Report.objects.count(), 0)

    def test_open_redirect_blocked(self):
        self.login(self.other)
        r = self.client.post(reverse('community:like', args=[self.post.pk]), {'next': 'https://evil.example/'})
        self.assertEqual(r['Location'], self.post.get_absolute_url())
