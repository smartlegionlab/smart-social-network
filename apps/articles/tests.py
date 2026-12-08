from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.articles.models import Article, ArticleComment
from apps.articles.services import ArticleService
from apps.users.models import User


class ArticleTestMixin:
    def setUp(self):
        cache.clear()
        self.author = User.objects.create_superuser(
            email='article-author@example.com',
            password='Str0ngPassw0rd!',
            first_name='Article',
            last_name='Author',
            is_email_verified=True,
        )
        self.reader = User.objects.create_user(
            email='article-reader@example.com',
            password='Str0ngPassw0rd!',
            first_name='Article',
            last_name='Reader',
            is_email_verified=True,
        )

    def make_article(self, status='published', **kwargs):
        article = Article(title=kwargs.pop('title', 'Test article'), content='<p>Body</p>', status=status, **kwargs)
        article.save()
        return article


class ArticleModelTests(ArticleTestMixin, TestCase):
    def test_slug_generated(self):
        article = self.make_article()
        self.assertTrue(article.slug)
        self.assertIn(str(article.id), article.slug)

    def test_published_at_set(self):
        article = self.make_article(status='published')
        self.assertIsNotNone(article.published_at)

    def test_draft_has_no_published_at(self):
        article = self.make_article(status='draft')
        self.assertIsNone(article.published_at)

    def test_publish_and_unpublish(self):
        article = self.make_article(status='draft')
        article.publish()
        self.assertIsNotNone(article.published_at)
        article.unpublish()
        self.assertEqual(article.status, 'draft')

    def test_visible_manager(self):
        self.make_article(status='published', title='Visible')
        self.make_article(status='draft', title='Hidden')
        self.assertEqual(Article.objects.visible().count(), 1)


class ArticleServiceTests(ArticleTestMixin, TestCase):
    def test_get_visible_articles(self):
        self.make_article()
        articles = ArticleService.get_visible_articles(self.reader)
        self.assertEqual(articles.count(), 1)

    def test_get_article_with_comments(self):
        article = self.make_article()
        ArticleComment.objects.create(article=article, author=self.reader, content='Nice')
        found, comments = ArticleService.get_article_with_comments(article.slug, self.reader)
        self.assertEqual(found.id, article.id)
        self.assertEqual(comments.count(), 1)

    def test_draft_is_hidden_from_regular_user(self):
        article = self.make_article(status='draft')
        with self.assertRaises(PermissionDenied):
            ArticleService.get_article_with_comments(article.slug, self.reader)

    def test_draft_is_visible_to_staff(self):
        article = self.make_article(status='draft')
        found, _ = ArticleService.get_article_with_comments(article.slug, self.author)
        self.assertEqual(found.id, article.id)

    def test_missing_article(self):
        with self.assertRaises(ValidationError):
            ArticleService.get_article_with_comments('missing-slug', self.reader)

    def test_increment_views(self):
        article = self.make_article()
        ArticleService.increment_article_views(article, self.reader)
        article.refresh_from_db()
        self.assertEqual(article.total_views, 1)
        self.assertEqual(article.readers.count(), 1)

    def test_toggle_like(self):
        article = self.make_article()
        first = ArticleService.toggle_article_like(article.id, self.reader)
        self.assertTrue(first['liked'])
        self.assertEqual(first['likes_count'], 1)
        second = ArticleService.toggle_article_like(article.id, self.reader)
        self.assertFalse(second['liked'])

    def test_comment_flow(self):
        article = self.make_article()
        comment = ArticleService.create_comment(article.id, self.reader, {'content': 'First'})
        self.assertEqual(comment.author, self.reader)

        updated = ArticleService.update_comment(comment.id, self.reader, {'content': 'Edited'})
        self.assertEqual(updated.content, 'Edited')

        with self.assertRaises(ValidationError):
            ArticleService.update_comment(comment.id, self.author, {'content': 'Nope'})

        liked = ArticleService.toggle_comment_like(comment.id, self.author)
        self.assertTrue(liked['liked'])

        self.assertTrue(ArticleService.delete_comment(comment.id, self.reader))


class ArticleViewTests(ArticleTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.reader)

    def test_article_list(self):
        self.make_article()
        response = self.client.get(reverse('articles:article_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test article')

    def test_article_detail(self):
        article = self.make_article()
        response = self.client.get(reverse('articles:article_detail', kwargs={'slug': article.slug}))
        self.assertEqual(response.status_code, 200)

    def test_like_toggle_view(self):
        article = self.make_article()
        response = self.client.post(reverse('articles:article_like_toggle'), {'article_id': article.id})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['liked'])

    def test_like_toggle_without_id(self):
        response = self.client.post(reverse('articles:article_like_toggle'), {})
        self.assertEqual(response.status_code, 400)

    def test_comment_create_view(self):
        article = self.make_article()
        response = self.client.post(
            reverse('articles:article_comment_create', kwargs={'article_id': article.id}),
            {'content': 'View comment'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])

    def test_comment_delete_view(self):
        article = self.make_article()
        comment = ArticleComment.objects.create(article=article, author=self.reader, content='Bye')
        response = self.client.post(
            reverse('articles:article_comment_delete', kwargs={'comment_id': comment.id}),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(ArticleComment.objects.filter(pk=comment.pk).exists())
