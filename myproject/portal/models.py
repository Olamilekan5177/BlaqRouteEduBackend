from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class BlogPost(models.Model):
	title = models.CharField(max_length=200)
	slug = models.SlugField(max_length=220, unique=True, blank=True)
	content = models.TextField()
	is_published = models.BooleanField(default=False)
	published_at = models.DateTimeField(null=True, blank=True)
	author = models.ForeignKey(
		'auth.User',
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='blog_posts',
	)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['-created_at']

	def __str__(self):
		return self.title

	def save(self, *args, **kwargs):
		if not self.slug:
			base_slug = slugify(self.title)
			slug = base_slug
			counter = 1
			while BlogPost.objects.filter(slug=slug).exclude(pk=self.pk).exists():
				slug = f'{base_slug}-{counter}'
				counter += 1
			self.slug = slug

		if self.is_published and self.published_at is None:
			self.published_at = timezone.now()

		if not self.is_published:
			self.published_at = None

		super().save(*args, **kwargs)


class ScholarshipUpdate(models.Model):
	title = models.CharField(max_length=200)
	slug = models.SlugField(max_length=220, unique=True, blank=True)
	summary = models.TextField()
	application_link = models.URLField(blank=True)
	deadline = models.DateField(null=True, blank=True)
	is_published = models.BooleanField(default=False)
	published_at = models.DateTimeField(null=True, blank=True)
	author = models.ForeignKey(
		'auth.User',
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='scholarship_updates',
	)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['-created_at']

	def __str__(self):
		return self.title

	def save(self, *args, **kwargs):
		if not self.slug:
			base_slug = slugify(self.title)
			slug = base_slug
			counter = 1
			while ScholarshipUpdate.objects.filter(slug=slug).exclude(pk=self.pk).exists():
				slug = f'{base_slug}-{counter}'
				counter += 1
			self.slug = slug

		if self.is_published and self.published_at is None:
			self.published_at = timezone.now()

		if not self.is_published:
			self.published_at = None

		super().save(*args, **kwargs)

# Create your models here.
