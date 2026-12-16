# 02 — You already know CPS: callbacks, futures, async/await — exercise
# Run: python3 exercise.py   (no tests for this lesson yet)
# (The lesson itself is examples.py.)

# ---------- given: from examples.py ----------
import asyncio

def fetch_user_k(uid, k):
    asyncio.get_running_loop().call_later(0.1, k, {"id": uid, "name": "Ada"})

def fetch_posts_k(user, k):
    name = user["name"]
    asyncio.get_running_loop().call_later(0.1, k, [f"{name}'s post 1", f"{name}'s post 2"])

def fetch_user(uid):
    fut = asyncio.get_running_loop().create_future()
    fetch_user_k(uid, fut.set_result)
    return fut

def fetch_posts(user):
    fut = asyncio.get_running_loop().create_future()
    fetch_posts_k(user, fut.set_result)
    return fut


# EXERCISE: add fetch_comments_k(post, k) and fetch comments for the first
# post in all three styles. Feel how the nesting grows in style 1.
