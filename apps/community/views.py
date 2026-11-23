from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CommentForm, DeleteReasonForm, NoteForm, PostForm, ReportForm
from .models import Comment, CommunityNote, Like, ModerationLog, NoteRating, Post, Report
from .permissions import can_delete, is_moderator, moderator_required


def _back(request, fallback):
    nxt = request.POST.get('next') or request.GET.get('next')
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect(fallback)


def feed(request):
    """Forum feed: search, category filter, sort by newest or most liked."""
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', 'all')
    sort = request.GET.get('sort', 'new')
    posts = (Post.objects.select_related('author')
             .annotate(like_count=Count('likes', distinct=True), comment_count=Count('comments', distinct=True))
             .prefetch_related('notes__ratings'))
    if category in dict(Post.CATEGORIES):
        posts = posts.filter(category=category)
    else:
        category = 'all'
    if q:
        posts = posts.filter(Q(title__icontains=q) | Q(body__icontains=q))
    posts = posts.order_by('-like_count', '-created') if sort == 'top' else posts.order_by('-created')

    page = Paginator(posts, 10).get_page(request.GET.get('page'))
    liked = set()
    if request.user.is_authenticated:
        liked = set(Like.objects.filter(user=request.user, post__in=list(page)).values_list('post_id', flat=True))
    for p in page:
        p.liked = p.pk in liked
        p.note = p.shown_note()
        p.pending = p.pending_note_count()
    return render(request, 'community/feed.html', {
        'page': page, 'q': q, 'category': category, 'sort': 'top' if sort == 'top' else 'new',
        'categories': Post.CATEGORIES,
    })


def post_detail(request, pk):
    post = get_object_or_404(
        Post.objects.select_related('author').annotate(
            like_count=Count('likes', distinct=True), comment_count=Count('comments', distinct=True)), pk=pk)
    user = request.user
    notes = [n for n in post.notes_with_status()]
    my_ratings = {}
    if user.is_authenticated:
        my_ratings = {r.note_id: r.helpful for r in NoteRating.objects.filter(user=user, note__post=post)}
    for n in notes:
        n.my_rating = my_ratings.get(n.pk)
    shown = max((n for n in notes if n.status == 'helpful'), key=lambda n: (n.helpful_votes, n.pk), default=None)
    return render(request, 'community/post_detail.html', {
        'post': post, 'comments': post.comments.select_related('author'), 'notes': notes, 'shown_note': shown,
        'liked': user.is_authenticated and post.likes.filter(user=user).exists(),
        'has_note': user.is_authenticated and any(n.author_id == user.id for n in notes),
        'comment_form': CommentForm(), 'note_form': NoteForm(),
    })


@login_required
def create_post(request):
    form = PostForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        messages.success(request, 'Your post is live.')
        return redirect(post)
    return render(request, 'community/post_form.html', {'form': form})


@login_required
@require_POST
def toggle_like(request, pk):
    post = get_object_or_404(Post, pk=pk)
    like, created = Like.objects.get_or_create(post=post, user=request.user)
    if not created:
        like.delete()
    return _back(request, post)


@login_required
@require_POST
def add_comment(request, pk):
    post = get_object_or_404(Post, pk=pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        c = form.save(commit=False)
        c.post, c.author = post, request.user
        c.save()
        messages.success(request, 'Comment added.')
    else:
        messages.error(request, 'Comment could not be saved: ' + ' '.join(form.errors.get('body', [])))
    return redirect(post)


@login_required
@require_POST
def add_note(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author_id == request.user.id:
        messages.error(request, 'You cannot add a community note to your own post.')
        return redirect(post)
    if CommunityNote.objects.filter(post=post, author=request.user).exists():
        messages.error(request, 'You already added a note to this post.')
        return redirect(post)
    form = NoteForm(request.POST)
    if form.is_valid():
        n = form.save(commit=False)
        n.post, n.author = post, request.user
        n.save()
        messages.success(request, 'Note submitted. It appears on the post once enough readers rate it helpful.')
    else:
        messages.error(request, 'Note could not be saved: ' + ' '.join(sum(form.errors.values(), [])))
    return redirect(post)


@login_required
@require_POST
def rate_note(request, pk):
    note = get_object_or_404(CommunityNote, pk=pk)
    if note.author_id == request.user.id:
        messages.error(request, 'You cannot rate your own note.')
    else:
        value = request.POST.get('value')
        if value not in ('helpful', 'not_helpful'):
            raise PermissionDenied
        NoteRating.objects.update_or_create(note=note, user=request.user, defaults={'helpful': value == 'helpful'})
        messages.success(request, 'Thanks for rating this note.')
    return redirect(note.post)


@login_required
def report_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author_id == request.user.id:
        messages.error(request, 'You cannot report your own post.')
        return redirect(post)
    if Report.objects.filter(post=post, reporter=request.user).exists():
        messages.info(request, 'You already reported this post. Moderators will review it.')
        return redirect(post)
    form = ReportForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        r = form.save(commit=False)
        r.post, r.reporter = post, request.user
        r.save()
        messages.success(request, 'Thanks. A moderator will review this post.')
        return redirect(post)
    return render(request, 'community/report_form.html', {'form': form, 'post': post})


def _delete_view(request, obj, label, redirect_to, action):
    """Shared confirm-and-delete flow. Moderators removing others' content must give a reason."""
    if not can_delete(request.user, obj):
        raise PermissionDenied
    mod_removal = obj.author_id != request.user.id
    form = DeleteReasonForm(request.POST or None) if mod_removal else None
    if request.method == 'POST' and (form is None or form.is_valid()):
        if mod_removal:
            ModerationLog.objects.create(
                moderator=request.user, action=action, target=str(label)[:200],
                target_author=obj.author.get_username(), reason=form.cleaned_data['reason'])
        obj.delete()
        messages.success(request, 'Removed.')
        return redirect(redirect_to)
    return render(request, 'community/confirm_delete.html', {'obj': obj, 'label': label, 'form': form, 'mod_removal': mod_removal})


@login_required
def delete_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    return _delete_view(request, post, post.title, 'community:feed', 'Deleted post')


@login_required
def delete_comment(request, pk):
    c = get_object_or_404(Comment, pk=pk)
    return _delete_view(request, c, c.body[:80], c.post, 'Deleted comment')


@login_required
def delete_note(request, pk):
    n = get_object_or_404(CommunityNote, pk=pk)
    return _delete_view(request, n, n.body[:80], n.post, 'Deleted note')


@moderator_required
def moderation(request):
    """Moderator dashboard: open reports (most reported first) and the removal log."""
    reports = (Report.objects.filter(resolved=False).select_related('post', 'post__author', 'reporter'))
    flagged = {}
    for r in reports:
        flagged.setdefault(r.post_id, {'post': r.post, 'reports': []})['reports'].append(r)
    items = sorted(flagged.values(), key=lambda i: -len(i['reports']))
    return render(request, 'community/moderation.html', {
        'items': items, 'log': ModerationLog.objects.select_related('moderator')[:30],
        'post_count': Post.objects.count(),
    })


@moderator_required
@require_POST
def dismiss_report(request, pk):
    """Mark all open reports on a post as reviewed (post stays up)."""
    Report.objects.filter(post_id=pk, resolved=False).update(resolved=True)
    messages.success(request, 'Reports dismissed.')
    return redirect('community:moderation')
