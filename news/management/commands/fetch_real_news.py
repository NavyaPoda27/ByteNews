from django.core.management.base import BaseCommand
from django.utils import timezone
from news.utils import fetch_real_news, delete_old_sample_data

class Command(BaseCommand):
    help = 'Fetch real-time news from various sources and replace sample data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--keep-sample',
            action='store_true',
            help='Keep sample data (do not delete)',
        )
        parser.add_argument(
            '--sources',
            type=str,
            default='all',
            help='Specify news sources: all, bbc, rss (default: all)',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🚀 Starting real-time news fetch...')
        )
        
        # Delete sample data unless explicitly told to keep it
        if not options['keep_sample']:
            self.stdout.write('🗑️ Removing sample data...')
            deleted_count = delete_old_sample_data()
            if deleted_count > 0:
                self.stdout.write(
                    self.style.WARNING(f'Removed {deleted_count} sample articles')
                )
            else:
                self.stdout.write('No sample data found to remove')
        
        # Fetch real news
        self.stdout.write('📰 Fetching real-time news...')
        self.stdout.write('Sources: BBC, CNN, Reuters RSS feeds')
        
        try:
            articles_count = fetch_real_news()
            
            if articles_count > 0:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✅ Successfully fetched {articles_count} real news articles!'
                    )
                )
                self.stdout.write('')
                self.stdout.write('📋 Next steps:')
                self.stdout.write('1. Visit your ByteNews app')
                self.stdout.write('2. Click on any article')
                self.stdout.write('3. Click "Generate Summary" to create summary')
                self.stdout.write('4. Click "Generate Audio Summary" to hear it')
                
            else:
                self.stdout.write(
                    self.style.WARNING(
                        '⚠️ No new articles found.'
                    )
                )
                self.stdout.write('This might mean:')
                self.stdout.write('- All current articles already exist in database')
                self.stdout.write('- News sources are temporarily unavailable')
                self.stdout.write('- Network connectivity issues')
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error fetching news: {e}')
            )
            self.stdout.write('')
            self.stdout.write('💡 Troubleshooting:')
            self.stdout.write('- Check internet connection')
            self.stdout.write('- Verify RSS feeds are accessible')
            self.stdout.write('- Run with --verbosity=2 for more details')