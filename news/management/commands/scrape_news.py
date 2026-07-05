from django.core.management.base import BaseCommand
from django.utils import timezone
from news.utils import scrape_news, delete_sample_data

class Command(BaseCommand):
    help = 'Scrape latest news from RSS feeds and replace sample data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--delete-sample',
            action='store_true',
            help='Delete sample data before scraping',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🚀 Starting ByteNews scraper...')
        )
        
        # Delete sample data if requested
        if options['delete_sample']:
            self.stdout.write('🗑️ Deleting sample data...')
            deleted_count = delete_sample_data()
            self.stdout.write(
                self.style.WARNING(f'Deleted {deleted_count} sample articles')
            )
        
        # Scrape real news
        self.stdout.write('📰 Scraping real news from RSS feeds...')
        
        try:
            articles_count = scrape_news()
            
            if articles_count > 0:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✅ Successfully scraped {articles_count} real news articles!'
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        '⚠️ No new articles found. Sources might be unavailable or all articles already exist.'
                    )
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error scraping news: {e}')
            )