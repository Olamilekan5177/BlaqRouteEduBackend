# Admin signup & login + blog & scholarship FastAPI endpoints

import os
from uuid import uuid4

from asgiref.sync import sync_to_async
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core import signing
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from fastapi import FastAPI, Header, HTTPException, APIRouter, File, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from django.utils.text import slugify
from typing import List, Optional
from django.utils import timezone

from .portal.models import BlogPost, ScholarshipUpdate

# -------------------------------
# Payloads / Schemas
# -------------------------------

from pydantic import BaseModel

class AdminSignupPayload(BaseModel):
    username: str
    email: str
    password: str
    access_code: str

class AdminLoginPayload(BaseModel):
    username: str
    password: str

class BlogPostCreatePayload(BaseModel):
    title: str
    slug: Optional[str] = None
    content: str
    is_published: Optional[bool] = None

class BlogPostResponse(BaseModel):
    id: int
    title: str
    slug: str
    content: str
    is_published: bool 
    published_at: Optional[str] = None
    created_at: str
    updated_at: str

    class Config:
        orm_mode = True

class ScholarshipCreatePayload(BaseModel):
    title: str
    summary: str
    application_link: Optional[str] = None
    deadline: Optional[str] = None  # ISO date string
    is_published: Optional[bool] = None
    published_at: Optional[str] = None

class ScholarshipUpdateResponse(BaseModel):
    id: int
    title: str
    slug: str
    summary: str
    application_link: Optional[str] = None
    deadline: Optional[str] = None
    is_published: Optional[bool] = None
    published_at: Optional[str] = None
    created_at: str
    updated_at: str

    class Config:
        orm_mode = True

# -------------------------------
# Admin auth utilities
# -------------------------------

def create_admin_token(username: str) -> str:
    signer = signing.TimestampSigner(salt='blaqrouteedu-admin-auth')
    return signer.sign(username)

def get_admin_from_token(authorization: Optional[str]):
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=401, detail='Missing or invalid Authorization header')

    token = authorization.replace('Bearer ', '', 1).strip()
    signer = signing.TimestampSigner(salt='blaqrouteedu-admin-auth')
    try:
        username = signer.unsign(token, max_age=60 * 60 * 24)
    except signing.BadSignature as exc:
        raise HTTPException(status_code=401, detail='Invalid or expired token') from exc

    user_model = get_user_model()
    try:
        user = user_model.objects.get(username=username, is_staff=True, is_active=True)
    except user_model.DoesNotExist as exc:
        raise HTTPException(status_code=401, detail='Admin user not found') from exc

    return user

# -------------------------------
# FastAPI app & router
# -------------------------------

router = APIRouter()

app = FastAPI(title="BlaqRouteEdu API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Test endpoint
@app.get("/test-api/")
def test_api():
    return {"message": "FastAPI is working inside Django"}

# -------------------------------
# Admin endpoints
# -------------------------------

@router.post('/admin/signup')
def admin_signup(payload: AdminSignupPayload):
    if payload.access_code != settings.ADMIN_SIGNUP_CODE:
        raise HTTPException(status_code=403, detail='Invalid admin signup code')

    user_model = get_user_model()
    if user_model.objects.filter(username=payload.username).exists():
        raise HTTPException(status_code=409, detail='Username already exists')

    user = user_model.objects.create_user(
        username=payload.username,
        email=payload.email,
        password=payload.password,
        is_staff=True,
    )

    return {
        'message': 'Admin account created successfully',
        'username': user.username,
    }

@router.post('/admin/login')
def admin_login(payload: AdminLoginPayload):
    user = authenticate(username=payload.username, password=payload.password)
    if user is None or not user.is_staff or not user.is_active:
        raise HTTPException(status_code=401, detail='Invalid admin credentials')

    token = create_admin_token(user.username)
    return {
        'access_token': token,
        'token_type': 'bearer',
        'username': user.username,
    }

@router.get('/admin/me')
def admin_me(authorization: Optional[str] = Header(default=None)):
    user = get_admin_from_token(authorization)
    return {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'is_staff': user.is_staff,
    }


@router.post('/editor-images/', status_code=201)
async def upload_editor_image(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    authorization: Optional[str] = Header(default=None),
):
    try:
        await sync_to_async(get_admin_from_token, thread_sensitive=True)(authorization)
    except HTTPException as exc:
        return JSONResponse(status_code=exc.status_code, content={'message': str(exc.detail)})

    if file is None:
        return JSONResponse(status_code=400, content={'message': 'Missing file upload. Use form field "file".'})

    allowed_mime_types = {
        'image/jpeg': '.jpg',
        'image/png': '.png',
        'image/webp': '.webp',
        'image/gif': '.gif',
    }

    if file.content_type not in allowed_mime_types:
        return JSONResponse(
            status_code=400,
            content={
                'message': 'Invalid file type. Allowed: image/jpeg, image/png, image/webp, image/gif.'
            },
        )

    max_file_size = getattr(settings, 'EDITOR_IMAGE_MAX_SIZE', 5 * 1024 * 1024)

    extension = os.path.splitext(file.filename or '')[1].lower() if file.filename else ''
    if not extension:
        extension = allowed_mime_types[file.content_type]

    file_name = f'editor-images/{uuid4().hex}{extension}'

    bytes_read = 0
    chunks = []
    chunk_size = 1024 * 1024

    try:
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            bytes_read += len(chunk)
            if bytes_read > max_file_size:
                return JSONResponse(
                    status_code=413,
                    content={'message': f'File too large. Max allowed size is {max_file_size} bytes.'},
                )
            chunks.append(chunk)

        if bytes_read == 0:
            return JSONResponse(status_code=400, content={'message': 'Uploaded file is empty.'})

        saved_name = await sync_to_async(default_storage.save, thread_sensitive=True)(
            file_name,
            ContentFile(b''.join(chunks)),
        )
        media_url = await sync_to_async(default_storage.url, thread_sensitive=True)(saved_name)

        if media_url.startswith('http://') or media_url.startswith('https://'):
            public_url = media_url
        else:
            base_url = str(request.base_url).rstrip('/')
            if not media_url.startswith('/'):
                media_url = f'/{media_url}'
            public_url = f'{base_url}{media_url}'

        return JSONResponse(
            status_code=201,
            content={
                'location': public_url,
                'url': public_url,
                'image_url': public_url,
                'imageUrl': public_url,
            },
        )
    except Exception:
        return JSONResponse(status_code=500, content={'message': 'Failed to upload image due to server error.'})
    finally:
        await file.close()

# -------------------------------
# Blog endpoints
# -------------------------------

@router.get('/blog-posts/', response_model=List[BlogPostResponse])
def list_blog_posts():
    posts = BlogPost.objects.filter(is_published=True).order_by('-created_at')

    return [
        BlogPostResponse(
            id=post.id,
            title=post.title,
            slug=post.slug,
            content=post.content,
            is_published=post.is_published,
            published_at=post.published_at.isoformat() if post.published_at else None,
            created_at=post.created_at.isoformat(),
            updated_at=post.updated_at.isoformat(),
        )
        for post in posts
    ]

@router.get('/all-blog-posts/', response_model=List[BlogPostResponse])
def admin_list_blog_posts(authorization: Optional[str] = Header(default=None)):

    # verify admin
    user = get_admin_from_token(authorization)

    posts = BlogPost.objects.all().order_by('-created_at')

    return [
        BlogPostResponse(
            id=post.id,
            title=post.title,
            slug=post.slug,
            content=post.content,
            is_published=post.is_published,
            published_at=post.published_at.isoformat() if post.published_at else None,
            created_at=post.created_at.isoformat(),
            updated_at=post.updated_at.isoformat(),
        )
        for post in posts
    ]

# @router.get('/blog-posts/', response_model=List[BlogPostResponse])
# def admin_list_blog_posts():
    
#     posts = BlogPost.objects.all()
#     return [
#         BlogPostResponse(
#             id=post.id,
#             title=post.title,
#             slug=post.slug,
#             content=post.content,
#             published_at=post.published_at.isoformat() if post.published_at else None,
#             created_at=post.created_at.isoformat(),
#             updated_at=post.updated_at.isoformat(),
#         )
#         for post in posts
#     ]
@router.post('/blog-posts/', response_model=BlogPostResponse)
def create_blog_post(
    payload: BlogPostCreatePayload,
    authorization: Optional[str] = Header(default=None)
):
    user = get_admin_from_token(authorization)

    slug = payload.slug or slugify(payload.title)
    counter = 1
    unique_slug = slug

    while BlogPost.objects.filter(slug=unique_slug).exists():
        unique_slug = f"{slug}-{counter}"
        counter += 1

    # IMPORTANT FIX
    published_time = timezone.now() if payload.is_published else None

    post = BlogPost.objects.create(
        title=payload.title,
        slug=unique_slug,
        content=payload.content,
        is_published=payload.is_published,
        published_at=published_time,
        author=user,
    )

    return BlogPostResponse(
        id=post.id,
        title=post.title,
        slug=post.slug,
        content=post.content,
        published_at=post.published_at.isoformat() if post.published_at else None,
        is_published=post.is_published,
        created_at=post.created_at.isoformat(),
        updated_at=post.updated_at.isoformat(),
    )
    
# @router.put('/blog-posts/{post_id}', response_model=BlogPostResponse)
# def update_blog_post(
#     post_id: int,
#     payload: BlogPostCreatePayload,
#     authorization: Optional[str] = Header(default=None)
# ):
#     user = get_admin_from_token(authorization)

#     try:
#         post = BlogPost.objects.get(id=post_id)

#         post.title = payload.title
#         post.content = payload.content
#         post.slug = payload.slug or post.slug
#         post.is_published = payload.is_published

#         # IMPORTANT FIX
#         if payload.is_published and post.published_at is None:
#             from django.utils import timezone
#             post.published_at = timezone.now()

#         if not payload.is_published:
#             post.published_at = None

#         post.save()

#         return BlogPostResponse(
#             id=post.id,
#             title=post.title,
#             slug=post.slug,
#             content=post.content,
#             published_at=post.published_at.isoformat() if post.published_at else None,
#             created_at=post.created_at.isoformat(),
#             updated_at=post.updated_at.isoformat(),
#         )

#     except BlogPost.DoesNotExist:
#         raise HTTPException(status_code=404, detail="Blog post not found")

@router.put('/blog-posts/{post_id}', response_model=BlogPostResponse)
def update_blog_post(
    post_id: int,
    payload: BlogPostCreatePayload,
    authorization: Optional[str] = Header(default=None)
):
    user = get_admin_from_token(authorization)

    try:
        post = BlogPost.objects.get(id=post_id)

        post.title = payload.title
        post.content = payload.content

        if payload.slug:
            post.slug = payload.slug

        if payload.is_published is not None:
            post.is_published = payload.is_published

            if payload.is_published and post.published_at is None:
                post.published_at = timezone.now()

            if not payload.is_published:
                post.published_at = None

        post.save()

        return BlogPostResponse(
            id=post.id,
            title=post.title,
            slug=post.slug,
            content=post.content,
            is_published=post.is_published,
            published_at=post.published_at.isoformat() if post.published_at else None,
            created_at=post.created_at.isoformat(),
            updated_at=post.updated_at.isoformat(),
        )

    except BlogPost.DoesNotExist:
        raise HTTPException(status_code=404, detail="Blog post not found")

from fastapi import Path

@router.get('/blog-posts/{post_id}', response_model=BlogPostResponse)
def get_blog_post(post_id: int):
    try:
        post = BlogPost.objects.get(id=post_id)
        return BlogPostResponse(
            id=post.id,
            title=post.title,
            slug=post.slug,
            content=post.content,
            is_published=post.is_published,
            published_at=post.published_at.isoformat() if post.published_at else None,
            created_at=post.created_at.isoformat(),
            updated_at=post.updated_at.isoformat(),
        )
    except BlogPost.DoesNotExist:
        raise HTTPException(status_code=404, detail="Post not found")

# -------------------------------
# Scholarship endpoints
# -------------------------------

@router.get('/scholarships/', response_model=List[ScholarshipUpdateResponse])
def list_scholarships():
    updates = ScholarshipUpdate.objects.filter(is_published=True).order_by('-created_at')

    return [
        ScholarshipUpdateResponse(
            id=update.id,
            title=update.title,
            slug=update.slug,
            summary=update.summary,
            application_link=update.application_link,
            deadline=update.deadline.isoformat() if update.deadline else None,
            is_published=update.is_published,
            published_at=update.published_at.isoformat() if update.published_at else None,
            created_at=update.created_at.isoformat(),
            updated_at=update.updated_at.isoformat(),
        )
        for update in updates
    ]


@router.post('/scholarships/', response_model=ScholarshipUpdateResponse)
def create_scholarship(
    payload: ScholarshipCreatePayload,
    authorization: Optional[str] = Header(default=None)
):
    user = get_admin_from_token(authorization)

    deadline = None
    if payload.deadline:
        from datetime import datetime
        try:
            deadline = datetime.fromisoformat(payload.deadline).date()
        except ValueError:
            raise HTTPException(status_code=400, detail='Invalid deadline format. Use YYYY-MM-DD.')

    is_published_value = payload.is_published if payload.is_published is not None else False
    published_time = timezone.now() if is_published_value else None

    update = ScholarshipUpdate.objects.create(
        title=payload.title,
        summary=payload.summary,
        application_link=payload.application_link,
        deadline=deadline,
        is_published=is_published_value,
        published_at=published_time,
        author=user,
    )

    return ScholarshipUpdateResponse(
        id=update.id,
        title=update.title,
        slug=update.slug,
        summary=update.summary,
        application_link=update.application_link,
        deadline=update.deadline.isoformat() if update.deadline else None,
        is_published=update.is_published,
        published_at=update.published_at.isoformat() if update.published_at else None,
        created_at=update.created_at.isoformat(),
        updated_at=update.updated_at.isoformat(),
    )

@router.get('/all-scholarships/', response_model=List[ScholarshipUpdateResponse])
def admin_list_scholarships(
    authorization: Optional[str] = Header(default=None)
):
    user = get_admin_from_token(authorization)

    updates = ScholarshipUpdate.objects.all().order_by('-created_at')

    return [
        ScholarshipUpdateResponse(
            id=update.id,
            title=update.title,
            slug=update.slug,
            summary=update.summary,
            application_link=update.application_link,
            deadline=update.deadline.isoformat() if update.deadline else None,
            is_published=update.is_published,
            published_at=update.published_at.isoformat() if update.published_at else None,
            created_at=update.created_at.isoformat(),
            updated_at=update.updated_at.isoformat(),
        )
        for update in updates
    ]

@router.get('/scholarships/{scholarship_id}', response_model=ScholarshipUpdateResponse)
def get_scholarship(scholarship_id: int):
    try:
        update = ScholarshipUpdate.objects.get(id=scholarship_id)

        return ScholarshipUpdateResponse(
            id=update.id,
            title=update.title,
            slug=update.slug,
            summary=update.summary,
            application_link=update.application_link,
            deadline=update.deadline.isoformat() if update.deadline else None,
            is_published=update.is_published,
            published_at=update.published_at.isoformat() if update.published_at else None,
            created_at=update.created_at.isoformat(),
            updated_at=update.updated_at.isoformat(),
        )

    except ScholarshipUpdate.DoesNotExist:
        raise HTTPException(status_code=404, detail="Scholarship not found")
    
@router.put('/scholarships/{scholarship_id}', response_model=ScholarshipUpdateResponse)
def update_scholarship(
    scholarship_id: int,
    payload: ScholarshipCreatePayload,
    authorization: Optional[str] = Header(default=None)
):
    user = get_admin_from_token(authorization)

    try:
        update = ScholarshipUpdate.objects.get(id=scholarship_id)

        update.title = payload.title
        update.summary = payload.summary
        update.application_link = payload.application_link

        if payload.deadline:
            from datetime import datetime
            update.deadline = datetime.fromisoformat(payload.deadline).date()

        if payload.is_published is not None:
            update.is_published = payload.is_published

            if payload.is_published and update.published_at is None:
                update.published_at = timezone.now()

            if not payload.is_published:
                update.published_at = None

        update.save()

        return ScholarshipUpdateResponse(
            id=update.id,
            title=update.title,
            slug=update.slug,
            summary=update.summary,
            application_link=update.application_link,
            deadline=update.deadline.isoformat() if update.deadline else None,
            is_published=update.is_published,
            published_at=update.published_at.isoformat() if update.published_at else None,
            created_at=update.created_at.isoformat(),
            updated_at=update.updated_at.isoformat(),
        )

    except ScholarshipUpdate.DoesNotExist:
        raise HTTPException(status_code=404, detail="Scholarship not found")