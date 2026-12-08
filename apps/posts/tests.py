from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.posts.models import Post, PostComment, PostCommentLike, PostLike
from apps.posts.services import PostService
from apps.users.models import User


class PostTestMixin:
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(
            email='wall@example.com',
            password='Str0ngPassw0rd!',
            first_name='Wall',
            last_name='Owner',
            is_email_verified=True,
        )
        self.other = User.objects.create_user(
            email='guest@example.com',
            password='Str0ngPassw0rd!',
            first_name='Guest',
            last_name='User',
            is_email_verified=True,
        )

    def make_post(self, user=None, content='Hello'):
        return Post.objects.create(user=user or self.owner, author=user or self.owner, content=content)


class PostServiceTests(PostTestMixin, TestCase):
    def test_create_post(self):
        post = PostService.create_post(self.other, {'content': 'New post'}, self.owner.id)
        self.assertEqual(post.author, self.other)
        self.assertEqual(post.user, self.owner)
        self.assertEqual(post.content, 'New post')

    def test_guest_can_post_on_another_wall(self):
        self.client.force_login(self.other)
        response = self.client.post(
            reverse('posts:post_create', kwargs={'username': self.owner.username}),
            {'content': 'Guest post', 'user_id': self.owner.id},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        post = Post.objects.get(content='Guest post')
        self.assertEqual(post.author, self.other)
        self.assertEqual(post.user, self.owner)

    def test_create_post_own_wall(self):
        post = PostService.create_post(self.owner, {'content': 'Own wall'})
        self.assertEqual(post.user, self.owner)
        self.assertEqual(post.author, self.owner)

    def test_create_post_empty_content(self):
        with self.assertRaises(ValidationError):
            PostService.create_post(self.owner, {'content': ''})

    def test_update_post(self):
        post = self.make_post()
        updated = PostService.update_post(post.id, self.owner, 'Edited')
        self.assertEqual(updated.content, 'Edited')

    def test_update_foreign_post(self):
        post = self.make_post()
        with self.assertRaises(ValidationError):
            PostService.update_post(post.id, self.other, 'Hacked')

    def test_delete_own_post(self):
        post = self.make_post()
        self.assertTrue(PostService.delete_post(post.id, self.owner))
        self.assertFalse(Post.objects.filter(pk=post.pk).exists())

    def test_wall_owner_can_delete_post(self):
        post = Post.objects.create(user=self.owner, author=self.other, content='On wall')
        self.assertTrue(PostService.delete_post(post.id, self.owner))

    def test_stranger_cannot_delete_post(self):
        stranger = User.objects.create_user(
            email='stranger-post@example.com',
            password='Str0ngPassw0rd!',
            first_name='Stranger',
            last_name='User',
        )
        post = self.make_post()
        with self.assertRaises(PermissionDenied):
            PostService.delete_post(post.id, stranger)

    def test_delete_missing_post(self):
        with self.assertRaises(ValidationError):
            PostService.delete_post(999999, self.owner)

    def test_delete_all_posts(self):
        self.make_post(content='One')
        self.make_post(content='Two')
        deleted = PostService.delete_all_user_posts(self.owner)
        self.assertGreaterEqual(deleted, 2)
        self.assertEqual(Post.objects.filter(user=self.owner).count(), 0)

    def test_toggle_like(self):
        post = self.make_post()
        first = PostService.toggle_post_like(post.id, self.other)
        self.assertTrue(first['liked'])
        self.assertEqual(first['likes_count'], 1)
        self.assertTrue(PostLike.objects.filter(post=post, user=self.other).exists())

        second = PostService.toggle_post_like(post.id, self.other)
        self.assertFalse(second['liked'])
        self.assertEqual(second['likes_count'], 0)

    def test_long_content_is_allowed(self):
        long_text = 'word ' * 200
        post = PostService.create_post(self.owner, {'content': long_text})
        self.assertEqual(post.content, long_text.strip())
        comment = PostService.create_comment(post.id, self.other, {'content': long_text})
        self.assertEqual(comment.content, long_text.strip())

    def test_comment_flow(self):
        post = self.make_post()
        comment = PostService.create_comment(post.id, self.other, {'content': 'Nice'})
        self.assertEqual(comment.author, self.other)

        updated = PostService.update_comment(comment.id, self.other, {'content': 'Updated'})
        self.assertEqual(updated.content, 'Updated')
        self.assertTrue(updated.is_edit)

        with self.assertRaises(ValidationError):
            PostService.update_comment(comment.id, self.owner, {'content': 'Nope'})

        self.assertTrue(PostService.delete_comment(comment.id, self.owner))

    def test_comment_delete_by_stranger(self):
        stranger = User.objects.create_user(
            email='stranger-comment@example.com',
            password='Str0ngPassw0rd!',
            first_name='Stranger',
            last_name='User',
        )
        post = self.make_post()
        comment = PostService.create_comment(post.id, self.other, {'content': 'Nice'})
        with self.assertRaises(PermissionDenied):
            PostService.delete_comment(comment.id, stranger)

    def test_toggle_comment_like(self):
        post = self.make_post()
        comment = PostService.create_comment(post.id, self.other, {'content': 'Nice'})
        result = PostService.toggle_comment_like(comment.id, self.owner)
        self.assertTrue(result['liked'])
        self.assertTrue(PostCommentLike.objects.filter(comment=comment, user=self.owner).exists())

    def test_optimized_posts_annotations(self):
        post = self.make_post()
        PostService.toggle_post_like(post.id, self.other)
        posts = list(PostService.get_user_posts_with_optimization(self.owner, self.other))
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0].like_count, 1)
        self.assertTrue(posts[0].is_liked)

    def test_get_post_with_comments(self):
        post = self.make_post()
        PostService.create_comment(post.id, self.other, {'content': 'Nice'})
        found, comments = PostService.get_post_with_comments(post.id, self.owner.id, self.owner)
        self.assertEqual(found.id, post.id)
        self.assertEqual(comments.count(), 1)

    def test_get_post_with_comments_missing(self):
        with self.assertRaises(ValidationError):
            PostService.get_post_with_comments(999999, self.owner.id, self.owner)


class PostViewTests(PostTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def test_create_post_view(self):
        response = self.client.post(
            reverse('posts:post_create', kwargs={'username': self.owner.username}),
            {'content': 'From view'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertTrue(Post.objects.filter(content='From view').exists())

    def test_create_multiple_posts_without_limit(self):
        url = reverse('posts:post_create', kwargs={'username': self.owner.username})
        first = self.client.post(url, {'content': 'First'})
        second = self.client.post(url, {'content': 'Second'})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertTrue(second.json()['success'])
        self.assertEqual(Post.objects.filter(content__in=['First', 'Second']).count(), 2)

    def test_like_view(self):
        post = self.make_post()
        response = self.client.post(reverse('posts:post_like_toggle'), {'post_id': post.id})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['liked'])

    def test_like_view_without_id(self):
        response = self.client.post(reverse('posts:post_like_toggle'), {})
        self.assertEqual(response.status_code, 400)

    def test_comment_create_view(self):
        post = self.make_post()
        response = self.client.post(
            reverse('posts:post_comment_create', kwargs={'post_id': post.id}),
            {'content': 'Comment'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])

    def test_update_view(self):
        post = self.make_post()
        response = self.client.post(
            reverse('posts:post_update'),
            {'post_id': post.id, 'content': 'Edited in view'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['content'], 'Edited in view')

    def test_delete_view(self):
        post = self.make_post()
        response = self.client.post(reverse('posts:post_delete'), {'post_id': post.id})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Post.objects.filter(pk=post.pk).exists())

    def test_delete_all_view(self):
        self.make_post()
        response = self.client.post(reverse('posts:post_delete_all'))
        self.assertIn(response.status_code, (200, 302))
        self.assertEqual(Post.objects.filter(user=self.owner).count(), 0)

    def test_comment_delete_view(self):
        post = self.make_post()
        comment = PostComment.objects.create(post=post, author=self.other, content='Bye')
        response = self.client.post(
            reverse('posts:post_comment_delete', kwargs={'comment_id': comment.id}),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(PostComment.objects.filter(pk=comment.pk).exists())

    def test_comment_like_view(self):
        post = self.make_post()
        comment = PostComment.objects.create(post=post, author=self.other, content='Like me')
        response = self.client.post(
            reverse('posts:post_comment_like_toggle'),
            {'comment_id': comment.id},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['liked'])

    def test_requires_login(self):
        self.client.logout()
        response = self.client.post(reverse('posts:post_delete'), {'post_id': 1})
        self.assertEqual(response.status_code, 302)
