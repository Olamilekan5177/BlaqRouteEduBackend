# BlaqRouteEdu API Documentation

## Base URL

```
http://127.0.0.1:8000/api
```

---

## Authentication

### 1. Admin Signup

- **POST** `/api/admin/signup`
- **Request Body:**
  ```json
  {
    "username": "adminuser",
    "email": "admin@example.com",
    "password": "yourpassword",
    "access_code": "blaqrouteedu-admin"
  }
  ```
- **Response:**
  ```json
  {
    "message": "Admin account created successfully",
    "username": "adminuser"
  }
  ```

---

### 2. Admin Login

- **POST** `/api/admin/login`
- **Request Body:**
  ```json
  {
    "username": "adminuser",
    "password": "yourpassword"
  }
  ```
- **Response:**
  ```json
  {
    "access_token": "<token>",
    "token_type": "bearer",
    "username": "adminuser"
  }
  ```

---

### 3. Get Current Admin

- **GET** `/api/admin/me`
- **Headers:**
  ```
  Authorization: Bearer <access_token>
  ```
- **Response:**
  ```json
  {
    "id": 1,
    "username": "adminuser",
    "email": "admin@example.com",
    "is_staff": true
  }
  ```

---

## Blog Posts

### 4. List Blog Posts (Public)

- **GET** `/api/blog-posts`
- **Response:**
  ```json
  [
    {
      "id": 1,
      "title": "First Blog Post",
      "slug": "first-blog-post",
      "content": "This is the content.",
      "published_at": "2026-02-26T12:00:00",
      "created_at": "2026-02-26T11:00:00",
      "updated_at": "2026-02-26T11:30:00"
    }
    // ...more posts
  ]
  ```

---

## Scholarships

### 5. Create Scholarship Update (Admin Only)

- **POST** `/api/scholarships`
- **Headers:**
  - Authorization: Bearer <access_token>
- **Request Body:**
  ```json
  {
    "title": "New Scholarship",
    "summary": "Scholarship details here.",
    "application_link": "https://example.com/apply",
    "deadline": "2026-03-15",
    "is_published": true
  }
  ```
- **Response:**
  ```json
  {
    "id": 1,
    "title": "New Scholarship",
    "slug": "new-scholarship",
    "summary": "Scholarship details here.",
    "application_link": "https://example.com/apply",
    "deadline": "2026-03-15",
    "published_at": "2026-02-26T12:00:00",
    "created_at": "2026-02-26T11:00:00",
    "updated_at": "2026-02-26T11:30:00"
  }
  ```

### 6. List Scholarships (Public)

- **GET** `/api/scholarships`
- **Response:**
  ```json
  [
    {
      "id": 1,
      "title": "Scholarship 2026",
      "slug": "scholarship-2026",
      "summary": "Details about the scholarship.",
      "application_link": "https://example.com/apply",
      "deadline": "2026-03-15",
      "published_at": "2026-02-26T12:00:00",
      "created_at": "2026-02-26T11:00:00",
      "updated_at": "2026-02-26T11:30:00"
    }
    // ...more scholarships
  ]
  ```

---

## Health Check

### 6. Health

- **GET** `/api/health`
- **Response:**
  ```json
  { "status": "ok" }
  ```

---

## Notes

- All endpoints are under `/api`.
- CORS is enabled for `http://localhost:5173` (your frontend).
- Only the admin endpoints require authentication (Bearer token).
- Blog and scholarship endpoints are public (no auth required).
- For full interactive docs, visit:  
  `http://127.0.0.1:8000/api/docs`
