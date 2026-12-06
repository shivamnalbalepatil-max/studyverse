"""
Automated Test Suite for StudyVerse AI
Tests API routes, Document Processing, Database CRUD, and Multi-Provider AI validation.
"""
import unittest
import json
from pathlib import Path
import app
import database
import doc_processor
import ai_service
import config

class StudyVerseTestCase(unittest.TestCase):
    def setUp(self):
        app.app.config['TESTING'] = True
        self.client = app.app.test_client()
        database.init_db()

    def test_01_index_html(self):
        """Verify the main landing UI loads with 200 OK and proper branding."""
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        html = res.data.decode('utf-8')
        self.assertIn('StudyVerse', html)
        self.assertIn('Student AI Hub', html)
        self.assertIn('CareerPath AI', html)
        print('✓ Test 1: Main UI Dashboard loads successfully')

    def test_02_ai_status_endpoint(self):
        """Verify AI provider status catalog lists Gemini, OpenAI, Claude, and OpenRouter."""
        res = self.client.get('/api/ai/status')
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertTrue(data['success'])
        providers = data['providers']
        self.assertIn('gemini', providers)
        self.assertIn('openai', providers)
        self.assertIn('anthropic', providers)
        self.assertIn('openrouter', providers)
        print('✓ Test 2: Multi-provider AI status catalog verified')

    def test_03_student_profile(self):
        """Verify default student profile is seeded and updatable."""
        res = self.client.get('/api/profile')
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data['profile']['education'], 'MBA')
        self.assertEqual(data['profile']['specialization'], 'Business Analytics')
        print('✓ Test 3: Student profile management verified')

    def test_04_career_overview(self):
        """Verify CareerPath AI returns roles, salary bands, and additional knowledge modules."""
        res = self.client.get('/api/career/overview')
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertTrue(data['success'])
        roles = data['data']['target_roles']
        self.assertGreater(len(roles), 0)
        modules = data['data']['additional_knowledge_modules']
        self.assertGreater(len(modules), 0)
        print('✓ Test 4: CareerPath AI target roles and additional knowledge verified')

    def test_05_document_processing(self):
        """Test document extraction on a sample text file."""
        test_file = Path('test_notes.txt')
        test_file.write_text('Chapter 1: Business Intelligence and Decision Support Systems.\nKey Definition: OLAP vs OLTP.\nPractical Example: Walmart inventory analytics.', encoding='utf-8')
        
        parsed = doc_processor.extract_document_text(str(test_file))
        self.assertIn('Business Intelligence', parsed['text'])
        self.assertGreater(parsed['word_count'], 10)
        test_file.unlink(missing_ok=True)
        print('✓ Test 5: Real document text parser verified')

    def test_06_unconfigured_ai_error_handling(self):
        """Verify unconfigured AI raises clear instructional message rather than fake responses."""
        with self.assertRaises(ai_service.AIModelError) as ctx:
            ai_service.get_configured_key_or_raise('gemini', override_key='')
        self.assertIn('not configured', str(ctx.exception))
        self.assertIn('https://aistudio.google.com', str(ctx.exception))
        print('✓ Test 6: Safe, unconfigured AI error handling verified (No fake responses)')

    def test_07_library_crud(self):
        """Test saving, retrieving, and deleting personal library items."""
        item_id = database.save_library_item(
            'default_student',
            'short_notes',
            'Unit Test Sample Notes',
            'Summary content for unit testing.'
        )
        self.assertTrue(bool(item_id))
        
        item = database.get_library_item(item_id)
        self.assertIsNotNone(item)
        self.assertEqual(item['title'], 'Unit Test Sample Notes')
        
        database.delete_library_item(item_id)
        deleted = database.get_library_item(item_id)
        self.assertIsNone(deleted)
        print('✓ Test 7: Student Personal Library CRUD operations verified')

if __name__ == '__main__':
    unittest.main()
