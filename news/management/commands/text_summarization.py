from django.core.management.base import BaseCommand
from news.models import Article
from news.utils import generate_summary_on_demand, generate_audio_from_summary

class Command(BaseCommand):
    help = 'Test summarization and audio generation on existing articles'

    def add_arguments(self, parser):
        parser.add_argument(
            '--article-id',
            type=int,
            help='Test specific article by ID',
        )
        parser.add_argument(
            '--test-audio',
            action='store_true',
            help='Also test audio generation',
        )

    def handle(self, *args, **options):
        self.stdout.write('🧪 Testing summarization functionality...')
        
        if options['article_id']:
            # Test specific article
            try:
                article = Article.objects.get(id=options['article_id'])
                self.test_article(article, options['test_audio'])
            except Article.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Article with ID {options["article_id"]} not found')
                )
        else:
            # Test first few articles
            articles = Article.objects.all()[:3]
            
            if not articles:
                self.stdout.write(
                    self.style.WARNING('No articles found. Run "fetch_real_news" first.')
                )
                return
            
            for article in articles:
                self.test_article(article, options['test_audio'])
                self.stdout.write('')  # Empty line between articles

    def test_article(self, article, test_audio=False):
        """Test summarization on a single article"""
        self.stdout.write(f'📰 Testing article: {article.title[:50]}...')
        self.stdout.write(f'   Source: {article.source_url}')
        self.stdout.write(f'   Content length: {len(article.content)} characters')
        
        # Test summarization
        try:
            summary = generate_summary_on_demand(article)
            if summary:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Summary generated ({len(summary)} chars)')
                )
                self.stdout.write(f'   Summary: {summary[:100]}...')
                
                # Test audio if requested
                if test_audio:
                    self.stdout.write('🔊 Testing audio generation...')
                    audio_file = generate_audio_from_summary(article)
                    if audio_file:
                        self.stdout.write(
                            self.style.SUCCESS('✅ Audio generated successfully')
                        )
                    else:
                        self.stdout.write(
                            self.style.ERROR('❌ Audio generation failed')
                        )
            else:
                self.stdout.write(
                    self.style.ERROR('❌ Summary generation failed')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error testing article: {e}')
            )