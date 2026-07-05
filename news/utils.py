# news/utils.py - Enhanced version with real-time news and on-demand summarization

import requests
from bs4 import BeautifulSoup
from gtts import gTTS
from django.core.files.base import ContentFile
from django.conf import settings
import os
import tempfile
import time
from .models import Article, Category
import re
from datetime import datetime, timedelta
import feedparser
from urllib.parse import urljoin, urlparse
import io
import json

def fetch_real_news():
    """Fetch real-time news from multiple sources"""
    try:
        # Clear existing sample/old data
        Article.objects.filter(source_url__contains='example.com').delete()
        
        # Create categories if they don't exist
        categories = create_categories()
        
        # Multiple real news sources
        news_sources = [
            {
                'type': 'rss',
                'url': 'https://feeds.bbci.co.uk/news/technology/rss.xml',
                'category': categories['technology'],
                'name': 'BBC Technology'
            },
            {
                'type': 'rss', 
                'url': 'https://feeds.bbci.co.uk/news/world/rss.xml',
                'category': categories['world'],
                'name': 'BBC World News'
            },
            {
                'type': 'rss',
                'url': 'https://feeds.bbci.co.uk/news/business/rss.xml', 
                'category': categories['business'],
                'name': 'BBC Business'
            },
            {
                'type': 'rss',
                'url': 'https://feeds.bbci.co.uk/news/science_and_environment/rss.xml',
                'category': categories['science'],
                'name': 'BBC Science'
            },
            {
                'type': 'rss',
                'url': 'https://feeds.bbci.co.uk/news/health/rss.xml',
                'category': categories['health'], 
                'name': 'BBC Health'
            },
            {
                'type': 'newsapi',
                'category': categories['technology'],
                'query': 'technology OR artificial intelligence OR tech',
                'name': 'Tech News'
            },
            {
                'type': 'newsapi',
                'category': categories['business'],
                'query': 'business OR economy OR finance',
                'name': 'Business News'
            }
        ]
        
        articles_created = 0
        
        for source in news_sources:
            try:
                print(f"🔄 Fetching from {source['name']}...")
                
                if source['type'] == 'rss':
                    count = fetch_from_rss(source)
                elif source['type'] == 'newsapi':
                    count = fetch_from_newsapi(source)
                else:
                    count = 0
                
                articles_created += count
                print(f"✅ Added {count} articles from {source['name']}")
                
                # Be respectful to servers
                time.sleep(2)
                
            except Exception as e:
                print(f"❌ Error fetching from {source['name']}: {e}")
                continue
        
        print(f"🎉 Total articles created: {articles_created}")
        return articles_created
        
    except Exception as e:
        print(f"❌ Error in fetch_real_news: {e}")
        return 0

def create_categories():
    """Create and return news categories"""
    categories = {}
    
    category_data = [
        ('technology', 'Technology', 'Latest technology news and innovations'),
        ('world', 'World', 'Global news and current events'),
        ('business', 'Business', 'Business and economic news'),
        ('science', 'Science', 'Science and research news'),
        ('health', 'Health', 'Health and medical news'),
        ('sports', 'Sports', 'Sports news and updates')
    ]
    
    for key, name, description in category_data:
        category, _ = Category.objects.get_or_create(
            name=name,
            defaults={'description': description}
        )
        categories[key] = category
    
    return categories

def fetch_from_rss(source):
    """Fetch news from RSS feeds"""
    try:
        feed = feedparser.parse(source['url'])
        
        if not feed.entries:
            print(f"No entries in RSS feed: {source['url']}")
            return 0
        
        articles_created = 0
        
        for entry in feed.entries[:5]:  # Limit to 5 per source
            try:
                # Skip if article already exists
                if Article.objects.filter(source_url=entry.link).exists():
                    continue
                
                # Get publication date
                pub_date = datetime.now()
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    pub_date = datetime(*entry.published_parsed[:6])
                
                # Get article description from RSS
                description = ""
                if hasattr(entry, 'summary'):
                    description = clean_html_text(entry.summary)
                elif hasattr(entry, 'description'):
                    description = clean_html_text(entry.description)
                
                # For real-time news, we'll store the description and fetch full content on-demand
                # This makes the initial load faster
                article_content = description or f"Read the full article at: {entry.link}"
                
                if len(article_content) > 50:
                    article = Article.objects.create(
                        title=clean_html_text(entry.title)[:200],
                        content=article_content,
                        source_url=entry.link,
                        category=source['category'],
                        published_date=pub_date,
                        summary=""  # Summary will be generated on-demand
                    )
                    
                    articles_created += 1
                    
            except Exception as e:
                print(f"❌ Error processing RSS entry: {e}")
                continue
        
        return articles_created
        
    except Exception as e:
        print(f"❌ Error fetching RSS: {e}")
        return 0

def fetch_from_newsapi(source):
    """Fetch news from NewsAPI (free tier)"""
    try:
        # NewsAPI endpoint (you can get free API key from newsapi.org)
        # For demo purposes, we'll use a fallback RSS approach
        
        # Alternative free news sources
        alternative_sources = [
            'https://rss.cnn.com/rss/edition.rss',
            'https://feeds.reuters.com/reuters/topNews',
            'https://feeds.npr.org/1001/rss.xml'
        ]
        
        # Use RSS as fallback for NewsAPI
        rss_source = {
            'url': alternative_sources[0],  # CNN RSS
            'category': source['category'],
            'name': source['name']
        }
        
        return fetch_from_rss(rss_source)
        
    except Exception as e:
        print(f"❌ Error with NewsAPI: {e}")
        return 0

def fetch_full_article_content(url):
    """Fetch full article content when needed (on-demand)"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe']):
            element.decompose()
        
        content_blocks = []
        
        # Multiple selectors for different news sites
        selectors = [
            # BBC
            '[data-component="text-block"]',
            '.ssrcss-1q0x1qg-Paragraph',
            '.story-body__inner p',
            # CNN
            '.zn-body__paragraph',
            '.el__leafmedia--sourced-paragraph',
            # Reuters  
            '.StandardArticleBody_body p',
            # General
            'article p',
            '.article-content p',
            '.entry-content p',
            '.post-content p',
            'p'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            if len(elements) >= 3:  # Need substantial content
                for element in elements:
                    text = element.get_text().strip()
                    if len(text) > 40:  # Substantial paragraphs only
                        content_blocks.append(text)
                if content_blocks:
                    break
        
        # Join and clean content
        full_content = '\n\n'.join(content_blocks[:12])  # Limit paragraphs
        full_content = clean_html_text(full_content)
        
        return full_content if len(full_content) > 200 else None
        
    except Exception as e:
        print(f"❌ Error fetching full content from {url}: {e}")
        return None

def generate_summary_on_demand(article):
    """Generate summary on-demand when user clicks summarize"""
    try:
        print(f"📝 Generating summary for article: {article.title}")
        
        # If we don't have full content, try to fetch it
        content_to_summarize = article.content
        
        # If content is short (likely just description), fetch full article
        if len(article.content) < 500:
            print("🔄 Fetching full article content...")
            full_content = fetch_full_article_content(article.source_url)
            if full_content and len(full_content) > len(article.content):
                content_to_summarize = full_content
                # Update article with full content
                article.content = full_content
                article.save()
        
        # Generate summary
        summary = extract_key_sentences(content_to_summarize)
        
        # Save summary to article
        article.summary = summary
        article.save()
        
        print(f"✅ Summary generated: {len(summary)} characters")
        return summary
        
    except Exception as e:
        print(f"❌ Error generating summary: {e}")
        return None

def extract_key_sentences(text, max_sentences=3):
    """Enhanced summarization algorithm"""
    if not text:
        return ""
    
    try:
        # Clean text
        text = clean_html_text(text)
        
        # Split into sentences
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 25]
        
        if not sentences:
            return text[:300] + "..." if len(text) > 300 else text
        
        if len(sentences) <= max_sentences:
            return '. '.join(sentences) + '.'
        
        # Score sentences based on multiple factors
        scored_sentences = []
        
        # Important keywords for news
        important_keywords = [
            'announced', 'revealed', 'confirmed', 'reported', 'said', 'according',
            'new', 'first', 'major', 'significant', 'important', 'breaking',
            'today', 'yesterday', 'will', 'plans', 'expected', 'launched'
        ]
        
        for i, sentence in enumerate(sentences):
            score = 0
            sentence_lower = sentence.lower()
            
            # Keyword scoring
            for keyword in important_keywords:
                if keyword in sentence_lower:
                    score += 2
            
            # Length scoring (prefer moderate length)
            if 60 <= len(sentence) <= 150:
                score += 3
            elif 30 <= len(sentence) <= 200:
                score += 1
            
            # Position scoring (first few sentences are important)
            if i == 0:
                score += 4  # First sentence is very important
            elif i < 3:
                score += 3
            elif i < 6:
                score += 1
            
            # Number and date scoring (news often contains important numbers/dates)
            if re.search(r'\d+', sentence):
                score += 1
            
            # Quote scoring (quotes are often important)
            if '"' in sentence or '"' in sentence:
                score += 2
            
            scored_sentences.append((sentence, score, i))
        
        # Sort by score and take top sentences
        scored_sentences.sort(key=lambda x: x[1], reverse=True)
        top_sentences = scored_sentences[:max_sentences]
        
        # Sort by original position to maintain narrative flow
        top_sentences.sort(key=lambda x: x[2])
        
        # Join sentences
        summary = '. '.join([s[0] for s in top_sentences])
        
        # Ensure proper ending
        if summary and not summary.endswith('.'):
            summary += '.'
        
        return summary
        
    except Exception as e:
        print(f"❌ Error in sentence extraction: {e}")
        # Fallback to simple approach
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        return '. '.join(sentences[:max_sentences]) + '.'

def generate_audio_from_summary(article):
    """Generate audio from article summary"""
    try:
        if not article.summary:
            return None
        
        print(f"🔊 Generating audio for: {article.title}")
        
        # Clean text for TTS
        text_for_audio = clean_text_for_speech(article.summary)
        
        # Generate TTS
        tts = gTTS(text=text_for_audio, lang='en', slow=False)
        
        # Use BytesIO to avoid file locking issues
        audio_buffer = io.BytesIO()
        tts.write_to_fp(audio_buffer)
        audio_buffer.seek(0)
        
        # Create Django file
        filename = f'article_{article.id}_summary.mp3'
        django_file = ContentFile(audio_buffer.getvalue(), name=filename)
        
        print(f"✅ Audio generated successfully")
        return django_file
        
    except Exception as e:
        print(f"❌ Error generating audio: {e}")
        return None

def clean_html_text(text):
    """Clean HTML and normalize text"""
    if not text:
        return ""
    
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Decode HTML entities
    text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    text = text.replace('&quot;', '"').replace('&#39;', "'")
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters but keep punctuation
    text = re.sub(r'[^\w\s\.,!?;:\-\'\"\(\)]', ' ', text)
    
    return text.strip()

def clean_text_for_speech(text):
    """Clean text specifically for speech synthesis"""
    if not text:
        return ""
    
    # Remove problematic characters for TTS
    text = re.sub(r'[^\w\s\.,!?-]', '', text)
    # Remove extra spaces
    text = re.sub(r'\s+', ' ', text)
    # Limit length for TTS
    if len(text) > 500:
        text = text[:500] + "."
    
    return text.strip()

def delete_old_sample_data():
    """Delete old sample data"""
    try:
        count = Article.objects.filter(source_url__contains='example.com').count()
        Article.objects.filter(source_url__contains='example.com').delete()
        print(f"🗑️ Deleted {count} sample articles")
        return count
    except Exception as e:
        print(f"❌ Error deleting sample data: {e}")
        return 0