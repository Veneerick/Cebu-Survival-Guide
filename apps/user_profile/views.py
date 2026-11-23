from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def profile(request):
    """
    Profile Screen (vertical slice: user_profile).
    Displays the logged-in user's account details.
    """
    from apps.community.models import Comment, Like, Post
    stats = {
        'posts': Post.objects.filter(author=request.user).count(),
        'comments': Comment.objects.filter(author=request.user).count(),
        'likes_received': Like.objects.filter(post__author=request.user).count(),
    }
    my_posts = Post.objects.filter(author=request.user)[:5]
    return render(request, 'user_profile/profile.html', {'user': request.user, 'stats': stats, 'my_posts': my_posts})