import json
from datetime import date

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from .models import BlogPost, ScholarshipUpdate


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
	def test_func(self):
		return self.request.user.is_staff


@method_decorator(csrf_exempt, name='dispatch')
class JsonAPIView(View):
	def parse_body(self, request):
		if not request.body:
			return {}
		try:
			return json.loads(request.body)
		except json.JSONDecodeError:
			return None


@method_decorator(csrf_exempt, name='dispatch')
class AdminSignupView(JsonAPIView):
	def post(self, request):
		payload = self.parse_body(request)
		if payload is None:
			return JsonResponse({'detail': 'Invalid JSON body'}, status=400)

		username = payload.get('username', '').strip()
		email = payload.get('email', '').strip()
		password = payload.get('password', '')
		access_code = payload.get('access_code', '')

		if not username or not password:
			return JsonResponse({'detail': 'username and password are required'}, status=400)

		if access_code != settings.ADMIN_SIGNUP_CODE:
			return JsonResponse({'detail': 'Invalid admin signup code'}, status=403)

		user_model = get_user_model()
		if user_model.objects.filter(username=username).exists():
			return JsonResponse({'detail': 'Username already exists'}, status=409)

		user = user_model.objects.create_user(
			username=username,
			email=email,
			password=password,
			is_staff=True,
		)

		return JsonResponse({'id': user.id, 'username': user.username}, status=201)


@method_decorator(csrf_exempt, name='dispatch')
class AdminLoginView(JsonAPIView):
	def post(self, request):
		payload = self.parse_body(request)
		if payload is None:
			return JsonResponse({'detail': 'Invalid JSON body'}, status=400)

		username = payload.get('username', '').strip()
		password = payload.get('password', '')
		user = authenticate(request, username=username, password=password)

		if user is None or not user.is_staff or not user.is_active:
			return JsonResponse({'detail': 'Invalid admin credentials'}, status=401)

		login(request, user)
		return JsonResponse(
			{
				'id': user.id,
				'username': user.username,
				'email': user.email,
				'is_staff': user.is_staff,
			}
		)


@method_decorator(csrf_exempt, name='dispatch')
class AdminLogoutView(View):
	def post(self, request):
		logout(request)
		return JsonResponse({'detail': 'Logged out'})


class DashboardView(StaffRequiredMixin, View):
	def get(self, request):
		return JsonResponse(
			{
				'detail': 'Portal API dashboard',
				'blog_post_count': BlogPost.objects.count(),
				'scholarship_update_count': ScholarshipUpdate.objects.count(),
			}
		)


def serialize_blog_post(post):
	return {
		'id': post.id,
		'title': post.title,
		'slug': post.slug,
		'content': post.content,
		'is_published': post.is_published,
		'published_at': post.published_at.isoformat() if post.published_at else None,
		'author_id': post.author_id,
		'created_at': post.created_at.isoformat(),
		'updated_at': post.updated_at.isoformat(),
	}


def serialize_scholarship_update(update):
	return {
		'id': update.id,
		'title': update.title,
		'slug': update.slug,
		'summary': update.summary,
		'application_link': update.application_link,
		'deadline': update.deadline.isoformat() if update.deadline else None,
		'is_published': update.is_published,
		'published_at': update.published_at.isoformat() if update.published_at else None,
		'author_id': update.author_id,
		'created_at': update.created_at.isoformat(),
		'updated_at': update.updated_at.isoformat(),
	}


@method_decorator(csrf_exempt, name='dispatch')
class BlogPostCollectionAPIView(StaffRequiredMixin, JsonAPIView):
	def get(self, request):
		posts = BlogPost.objects.all().order_by('-created_at')
		return JsonResponse([serialize_blog_post(post) for post in posts], safe=False)

	def post(self, request):
		payload = self.parse_body(request)
		if payload is None:
			return JsonResponse({'detail': 'Invalid JSON body'}, status=400)

		title = payload.get('title', '').strip()
		content = payload.get('content', '')
		is_published = bool(payload.get('is_published', False))

		if not title or not content:
			return JsonResponse({'detail': 'title and content are required'}, status=400)

		post = BlogPost.objects.create(
			title=title,
			content=content,
			is_published=is_published,
			author=request.user,
		)
		return JsonResponse(serialize_blog_post(post), status=201)


@method_decorator(csrf_exempt, name='dispatch')
class BlogPostDetailAPIView(StaffRequiredMixin, JsonAPIView):
	def get(self, request, pk):
		try:
			post = BlogPost.objects.get(pk=pk)
		except BlogPost.DoesNotExist:
			return JsonResponse({'detail': 'Blog post not found'}, status=404)
		return JsonResponse(serialize_blog_post(post))

	def post(self, request, pk):
		return self.put(request, pk)

	def put(self, request, pk):
		payload = self.parse_body(request)
		if payload is None:
			return JsonResponse({'detail': 'Invalid JSON body'}, status=400)

		try:
			post = BlogPost.objects.get(pk=pk)
		except BlogPost.DoesNotExist:
			return JsonResponse({'detail': 'Blog post not found'}, status=404)

		if 'title' in payload:
			post.title = payload['title']
		if 'content' in payload:
			post.content = payload['content']
		if 'is_published' in payload:
			post.is_published = bool(payload['is_published'])

		post.save()
		return JsonResponse(serialize_blog_post(post))

	def delete(self, request, pk):
		deleted_count, _ = BlogPost.objects.filter(pk=pk).delete()
		if deleted_count == 0:
			return JsonResponse({'detail': 'Blog post not found'}, status=404)
		return JsonResponse({'detail': 'Blog post deleted'})


@method_decorator(csrf_exempt, name='dispatch')
class ScholarshipCollectionAPIView(StaffRequiredMixin, JsonAPIView):
	def get(self, request):
		updates = ScholarshipUpdate.objects.all().order_by('-created_at')
		return JsonResponse([serialize_scholarship_update(update) for update in updates], safe=False)

	def post(self, request):
		payload = self.parse_body(request)
		if payload is None:
			return JsonResponse({'detail': 'Invalid JSON body'}, status=400)

		title = payload.get('title', '').strip()
		summary = payload.get('summary', '').strip()
		application_link = payload.get('application_link', '').strip()
		deadline_text = payload.get('deadline')
		is_published = bool(payload.get('is_published', False))

		if not title or not summary:
			return JsonResponse({'detail': 'title and summary are required'}, status=400)

		deadline = None
		if deadline_text:
			try:
				deadline = date.fromisoformat(deadline_text)
			except ValueError:
				return JsonResponse({'detail': 'deadline must be YYYY-MM-DD'}, status=400)

		update = ScholarshipUpdate.objects.create(
			title=title,
			summary=summary,
			application_link=application_link,
			deadline=deadline,
			is_published=is_published,
			author=request.user,
		)
		return JsonResponse(serialize_scholarship_update(update), status=201)


@method_decorator(csrf_exempt, name='dispatch')
class ScholarshipDetailAPIView(StaffRequiredMixin, JsonAPIView):
	def get(self, request, pk):
		try:
			update = ScholarshipUpdate.objects.get(pk=pk)
		except ScholarshipUpdate.DoesNotExist:
			return JsonResponse({'detail': 'Scholarship update not found'}, status=404)
		return JsonResponse(serialize_scholarship_update(update))

	def post(self, request, pk):
		return self.put(request, pk)

	def put(self, request, pk):
		payload = self.parse_body(request)
		if payload is None:
			return JsonResponse({'detail': 'Invalid JSON body'}, status=400)

		try:
			update = ScholarshipUpdate.objects.get(pk=pk)
		except ScholarshipUpdate.DoesNotExist:
			return JsonResponse({'detail': 'Scholarship update not found'}, status=404)

		if 'title' in payload:
			update.title = payload['title']
		if 'summary' in payload:
			update.summary = payload['summary']
		if 'application_link' in payload:
			update.application_link = payload['application_link']
		if 'deadline' in payload:
			deadline_text = payload['deadline']
			if deadline_text:
				try:
					update.deadline = date.fromisoformat(deadline_text)
				except ValueError:
					return JsonResponse({'detail': 'deadline must be YYYY-MM-DD'}, status=400)
			else:
				update.deadline = None
		if 'is_published' in payload:
			update.is_published = bool(payload['is_published'])

		update.save()
		return JsonResponse(serialize_scholarship_update(update))

	def delete(self, request, pk):
		deleted_count, _ = ScholarshipUpdate.objects.filter(pk=pk).delete()
		if deleted_count == 0:
			return JsonResponse({'detail': 'Scholarship update not found'}, status=404)
		return JsonResponse({'detail': 'Scholarship update deleted'})

