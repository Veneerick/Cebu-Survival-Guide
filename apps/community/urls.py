from django.urls import path
from . import views

app_name = 'community'

urlpatterns = [
    path('', views.feed, name='feed'),
    path('new/', views.create_post, name='create'),
    path('moderation/', views.moderation, name='moderation'),
    path('moderation/post/<int:pk>/dismiss/', views.dismiss_report, name='dismiss_report'),
    path('post/<int:pk>/', views.post_detail, name='detail'),
    path('post/<int:pk>/like/', views.toggle_like, name='like'),
    path('post/<int:pk>/comment/', views.add_comment, name='comment'),
    path('post/<int:pk>/note/', views.add_note, name='note'),
    path('post/<int:pk>/report/', views.report_post, name='report'),
    path('post/<int:pk>/delete/', views.delete_post, name='delete_post'),
    path('comment/<int:pk>/delete/', views.delete_comment, name='delete_comment'),
    path('note/<int:pk>/delete/', views.delete_note, name='delete_note'),
    path('note/<int:pk>/rate/', views.rate_note, name='rate_note'),
]
