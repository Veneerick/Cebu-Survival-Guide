from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.community.models import Comment, CommunityNote, Like, NoteRating, Post


class Command(BaseCommand):
    help = 'Optional: add demo users (no login) and sample posts with likes, comments and a community note.'

    @transaction.atomic
    def handle(self, *args, **opts):
        User = get_user_model()
        users = []
        for name in ['demo_maria', 'demo_juan', 'demo_ana', 'demo_ben', 'demo_carl']:
            u, created = User.objects.get_or_create(username=name)
            if created:
                u.set_unusable_password()
                u.save()
            users.append(u)
        maria, juan, ana, ben, carl = users

        p1, _ = Post.objects.get_or_create(
            author=maria, title='Carbon Market is great before 8 AM',
            defaults=dict(category='recommendation',
                          body='Went at 7 AM and everything was fresh and cheaper than the malls. Bring small bills and a bag.'))
        p2, _ = Post.objects.get_or_create(
            author=juan, title='Taxis in Cebu never use the meter',
            defaults=dict(category='warning',
                          body='Every taxi I took refused the meter and asked for a flat rate. Do not bother asking, just agree on a price.'))
        p3, _ = Post.objects.get_or_create(
            author=ana, title='Anyone know the best way from the airport to IT Park?',
            defaults=dict(category='question',
                          body='Landing at Mactan late afternoon with two bags. What is the safest and cheapest way to IT Park?'))

        for u in (juan, ana, ben):
            Like.objects.get_or_create(post=p1, user=u)
        Like.objects.get_or_create(post=p2, user=maria)
        Comment.objects.get_or_create(post=p1, author=juan, body='Agree, the dried fish section is worth a visit too.')
        Comment.objects.get_or_create(post=p3, author=ben, body='Booking a ride through an app worked for me. Ask for the plate number first.')

        note, _ = CommunityNote.objects.get_or_create(
            post=p2, author=ana,
            defaults=dict(body='This is overgeneralised. Some drivers do use the meter if you ask politely, and booking through a ride app gives you an upfront price. (Demo note.)'))
        for u, val in [(maria, True), (ben, True), (carl, True), (juan, False)]:
            NoteRating.objects.get_or_create(note=note, user=u, defaults=dict(helpful=val))
        self.stdout.write(self.style.SUCCESS('Demo community content added.'))
