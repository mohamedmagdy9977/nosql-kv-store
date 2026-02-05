## FastAPI + MongoDB + Cassandra (Docker) Example

Simple FastAPI backend that provides CRUD operations for posts and users stored in **MongoDB and Cassandra** (dual-write). Posts also support adding comments and comment counts.

### 1. Install dependencies

In the project directory (`/home/magdy/magdy/NoSql`):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Run MongoDB + Cassandra (Docker)

This repo includes `docker-compose.yml` for MongoDB + Cassandra:

```bash
docker compose up -d
```

Mongo auth in compose:
- Username: `admin`
- Password: `admin123`

Set the Mongo URI in `app/database.py`, e.g.:

```
mongodb://admin:admin123@localhost:27017/?authSource=admin
```

Cassandra is exposed on `127.0.0.1:9042` and keyspace/tables are auto-created at app startup.

### 3. Start the FastAPI server

From the project directory:

```bash
uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

Open the interactive Swagger docs in your browser:

- `http://127.0.0.1:8000/docs`

### 4. Example endpoints

**Posts**
- Create post: `POST /posts/`
- List posts: `GET /posts/`
- Get post: `GET /posts/{post_id}`
- Update post: `PUT /posts/{post_id}`
- Delete post: `DELETE /posts/{post_id}`
- Add comment: `POST /posts/{post_id}/comments`

**Users**
- Create user: `POST /users/`
- List users: `GET /users/`
- Get user: `GET /users/{user_id}`
- Update user: `PUT /users/{user_id}`
- Delete user: `DELETE /users/{user_id}`

**Admin**
- Migrate existing Mongo data into Cassandra: `POST /migrate`

Use `http://127.0.0.1:8000/docs` to try them interactively.

