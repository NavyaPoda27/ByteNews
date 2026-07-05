from django.core.management.base import BaseCommand
from news.utils import text_to_speech
from news.models import Article

class Command(BaseCommand):
    help = 'Test audio generation functionality'

    def handle(self, *args, **options):
        self.stdout.write('🔊 Testing audio generation...')
        
        try:
            # Test with simple text
            test_text = "This is a test of the ByteNews audio generation system. If you can hear this, audio is working correctly."
            
            audio_file = text_to_speech(test_text, 999)
            
            if audio_file:
                self.stdout.write(
                    self.style.SUCCESS('✅ Audio generation test successful!')
                )
                
                # Test with actual article if available
                article = Article.objects.first()
                if article and article.summary:
                    self.stdout.write('🎵 Testing with real article summary...')
                    audio_file2 = text_to_speech(article.summary, article.id)
                    if audio_file2:
                        self.stdout.write(
                            self.style.SUCCESS('✅ Real article audio test successful!')
                        )
                    else:
                        self.stdout.write(
                            self.style.ERROR('❌ Real article audio test failed')
                        )
            else:
                self.stdout.write(
                    self.style.ERROR('❌ Audio generation test failed')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Audio test error: {e}')
            )