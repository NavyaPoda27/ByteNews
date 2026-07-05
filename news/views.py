# news/views.py - Corrected with proper on-demand summarization

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.views.decorators.http import require_http_methods
import json
import logging

from .models import Article, Category, UserPreference, ReadingHistory
from .utils import (
    fetch_real_news, generate_summary_on_demand, generate_audio_from_summary,
    delete_old_sample_data
)

# Set up logging
logger = logging.getLogger(__name__)

def home(request):
    """Home page with latest real news"""
    articles = Article.objects.all()[:6]
    categories = Category.objects.all()
    
    # Check for sample data
    sample_count = Article.objects.filter(source_url__contains='example.com').count()
    
    # Get personalized articles if user is logged in
    if request.user.is_authenticated:
        try:
            user_pref = UserPreference.objects.get(user=request.user)
            if user_pref.preferred_categories.exists():
                articles = Article.objects.filter(
                    category__in=user_pref.preferred_categories.all()
                )[:6]
        except UserPreference.DoesNotExist:
            pass
    
    return render(request, 'news/home.html', {
        'articles': articles,
        'categories': categories,
        'sample_count': sample_count,
        'total_articles': Article.objects.count()
    })

def article_list(request):
    """List all articles with pagination"""
    category_id = request.GET.get('category')
    articles = Article.objects.all()
    
    if category_id:
        articles = articles.filter(category_id=category_id)
    
    paginator = Paginator(articles, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    categories = Category.objects.all()
    
    return render(request, 'news/article_list.html', {
        'page_obj': page_obj,
        'categories': categories,
        'selected_category': category_id
    })

def article_detail(request, pk):
    """Article detail with on-demand summarization only"""
    article = get_object_or_404(Article, pk=pk)
    
    # Record reading history if user is logged in
    if request.user.is_authenticated:
        ReadingHistory.objects.get_or_create(
            user=request.user,
            article=article
        )
    
    # Check if this is a real news article (not sample)
    is_real_news = 'example.com' not in article.source_url
    
    # DO NOT auto-generate summary - only show existing summary if it exists
    return render(request, 'news/article_detail.html', {
        'article': article,
        'is_real_news': is_real_news
    })

@require_http_methods(["POST"])
def generate_summary(request, pk):
    """Generate summary on-demand when user clicks the button"""
    try:
        article = get_object_or_404(Article, pk=pk)
        
        print(f"📝 User requested summary for: {article.title}")
        
        # Generate summary on-demand
        summary = generate_summary_on_demand(article)
        
        if summary:
            return JsonResponse({
                'success': True,
                'summary': summary,
                'message': 'Summary generated successfully!',
                'can_generate_audio': True
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Failed to generate summary. The article content might not be accessible.'
            })
            
    except Exception as e:
        logger.error(f"Error generating summary for article {pk}: {e}")
        return JsonResponse({
            'success': False,
            'error': f'Error generating summary: {str(e)}'
        })



@login_required
def fetch_latest_news(request):
    """Fetch latest real news (staff only)"""
    if request.user.is_staff:
        try:
            print("🔄 Starting real news fetch...")
            
            # Delete old sample data first
            deleted_count = delete_old_sample_data()
            
            # Fetch real news
            articles_count = fetch_real_news()
            
            if articles_count > 0:
                messages.success(
                    request,
                    f'🎉 Successfully fetched {articles_count} real news articles! '
                    f'Removed {deleted_count} sample articles.'
                )
            else:
                messages.warning(
                    request,
                    'No new articles found. All current articles may already exist, '
                    'or news sources might be temporarily unavailable.'
                )
                
        except Exception as e:
            logger.error(f"Error fetching news: {e}")
            messages.error(request, f'❌ Error fetching news: {str(e)}')
    else:
        messages.error(request, '❌ Permission denied. Only staff can fetch news.')
    
    return redirect('home')

@require_http_methods(["POST"])
def regenerate_summary(request, pk):
    """Regenerate summary for an article"""
    try:
        article = get_object_or_404(Article, pk=pk)
        
        print(f"🔄 Regenerating summary for: {article.title}")
        
        # Clear existing summary and regenerate
        article.summary = ""
        article.audio_file = ""  # Also clear audio since summary changed
        article.save()
        
        summary = generate_summary_on_demand(article)
        
        if summary:
            return JsonResponse({
                'success': True,
                'summary': summary,
                'message': 'Summary regenerated successfully!'
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Failed to regenerate summary'
            })
            
    except Exception as e:
        logger.error(f"Error regenerating summary for article {pk}: {e}")
        return JsonResponse({
            'success': False,
            'error': f'Error: {str(e)}'
        })

@login_required
def preferences(request):
    """User preferences page"""
    user_pref, created = UserPreference.objects.get_or_create(user=request.user)
    categories = Category.objects.all()
    
    if request.method == 'POST':
        selected_categories = request.POST.getlist('categories')
        user_pref.preferred_categories.set(selected_categories)
        messages.success(request, 'Preferences updated successfully!')
        return redirect('preferences')
    
    return render(request, 'news/preferences.html', {
        'user_pref': user_pref,
        'categories': categories
    })

def news_status(request):
    """Check news status - useful for debugging"""
    total_articles = Article.objects.count()
    sample_articles = Article.objects.filter(source_url__contains='example.com').count()
    real_articles = total_articles - sample_articles
    articles_with_summary = Article.objects.exclude(summary="").count()
    articles_with_audio = Article.objects.exclude(audio_file="").count()
    
    return JsonResponse({
        'total_articles': total_articles,
        'sample_articles': sample_articles,
        'real_articles': real_articles,
        'articles_with_summary': articles_with_summary,
        'articles_with_audio': articles_with_audio,
        'latest_articles': [
            {
                'title': article.title,
                'source': article.source_url,
                'has_summary': bool(article.summary),
                'has_audio': bool(article.audio_file)
            }
            for article in Article.objects.all()[:5]
        ]
    })

@login_required
def delete_sample_data_view(request):
    """Delete sample data manually"""
    if request.user.is_staff:
        try:
            deleted_count = delete_old_sample_data()
            if deleted_count > 0:
                messages.success(request, f'🗑️ Deleted {deleted_count} sample articles')
            else:
                messages.info(request, 'No sample data found')
        except Exception as e:
            messages.error(request, f'❌ Error: {str(e)}')
    else:
        messages.error(request, '❌ Permission denied')
    
    return redirect('home')

def check_article_status(request, pk):
    """Check if article has summary/audio"""
    try:
        article = get_object_or_404(Article, pk=pk)
        
        return JsonResponse({
            'has_summary': bool(article.summary),
            'has_audio': bool(article.audio_file),
            'audio_url': article.audio_file.url if article.audio_file else None,
            'summary_length': len(article.summary) if article.summary else 0,
            'is_real_news': 'example.com' not in article.source_url
        })
        
    except Exception as e:
        return JsonResponse({
            'error': str(e)
        })