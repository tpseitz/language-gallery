from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import FileInfo, MediaTag, MimeType


class GalleryPaginationTests(TestCase):
  @classmethod
  def setUpTestData(cls):
    cls.url = reverse('languagegallery:list_upload')
    cls.owner = get_user_model().objects.create_user(username='owner')
    mime = MimeType.objects.create(identifier='jpeg', mimetype='image/jpeg', extension='jpg')
    for i in range(26):
      image = FileInfo.objects.create(
          creator=cls.owner, mimetype=mime, sha256=bytes([i]) * 32,
          basename='image.jpg', title=f'Image {i}', is_public=i != 0)
    image.tags.add(MediaTag.objects.create(creator=cls.owner, name='Last tag'))

  def test_gallery_pages(self):
    first = self.client.get(self.url)
    second = self.client.get(self.url, {'page': 2})
    self.assertContains(first, 'class="image_frame"', count=24)
    self.assertContains(second, 'class="image_frame"', count=1)
    self.assertContains(first, 'href="?page=2"')
    self.assertContains(second, 'href="?page=1"')
    self.assertEqual([f.title for f in second.context['file_list']], ['Image 25'])

  def test_list_keeps_display_mode_and_tags(self):
    response = self.client.get(self.url, {'display': 'list', 'page': 2})
    self.assertContains(response, 'href="?display=list&amp;page=1"')
    self.assertContains(response, 'Last tag')
    self.assertNotContains(response, 'Image 24')

  @override_settings(SESSION_ENGINE='django.contrib.sessions.backends.db')
  def test_owner_sees_private_images_before_pagination(self):
    self.client.force_login(self.owner)
    response = self.client.get(self.url, {'page': 2})
    self.assertEqual([f.title for f in response.context['file_list']], ['Image 24', 'Image 25'])

  def test_invalid_page_and_single_page(self):
    response = self.client.get(self.url, {'page': 'bad'})
    self.assertContains(response, 'class="image_frame"', count=24)
    response = self.client.get(self.url, {'page': 100})
    self.assertContains(response, 'class="image_frame"', count=1)
    FileInfo.objects.all().delete()
    self.assertNotContains(self.client.get(self.url), 'rel="next"')

  def test_json_still_returns_all_visible_files(self):
    response = self.client.get(self.url, CONTENT_TYPE='application/json')
    self.assertEqual(len(response.json()['items']), 25)
