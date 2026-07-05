# news/urls.py - Updated with on-demand summarization endpoints

from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('articles/', views.article_list, name='article_list'),
    path('article/<int:pk>/', views.article_detail, name='article_detail'),
    path('preferences/', views.preferences, name='preferences'),
    
    # On-demand functionality
    path('generate-summary/<int:pk>/', views.generate_summary, name='generate_summary'),
    path('regenerate-summary/<int:pk>/', views.regenerate_summary, name='regenerate_summary'),
    
    # News management
    path('fetch-news/', views.fetch_latest_news, name='fetch_news'),
    path('delete-sample-data/', views.delete_sample_data_view, name='delete_sample_data'),
    
    # Status and debugging
    path('news-status/', views.news_status, name='news_status'),
    path('check-article/<int:pk>/', views.check_article_status, name='check_article_status'),
]