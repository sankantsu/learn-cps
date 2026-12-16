# 02 — You already know CPS: callbacks, futures, async/await — solutions (written by Claude; my own solution was in the removed JavaScript version)
# Run the tests: python3 test.py --solution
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
#
# Write these (test.py checks them):
#
#   fetch_comments_k(post, k)
#       Like fetch_posts_k: after 0.1 s, call
#       k([f"{post}: comment 1", f"{post}: comment 2"]).
#   fetch_comments(post)
#       The same as a Future, like fetch_posts.
#
# and three ways to get the comments on the user's FIRST post, e.g. for uid 1:
# ["Ada's post 1: comment 1", "Ada's post 1: comment 2"]
#
#   first_comments_callbacks(uid, k)    style 1: only the *_k functions; call k(comments)
#   first_comments_futures(uid, k)      style 2: futures + add_done_callback; call k(comments)
#   first_comments_await(uid)           style 3: an `async def` that returns the comments

def fetch_comments_k(post, k):
    asyncio.get_running_loop().call_later(0.1, k, [f"{post}: comment 1", f"{post}: comment 2"])

def fetch_comments(post):
    fut = asyncio.get_running_loop().create_future()
    fetch_comments_k(post, fut.set_result)
    return fut

def first_comments_callbacks(uid, k):
    fetch_user_k(uid, lambda user:
        fetch_posts_k(user, lambda posts:
            fetch_comments_k(posts[0], k)))       # one level deeper for every step

def first_comments_futures(uid, k):
    fetch_user(uid).add_done_callback(lambda f:
        fetch_posts(f.result()).add_done_callback(lambda f2:
            fetch_comments(f2.result()[0]).add_done_callback(lambda f3:
                k(f3.result()))))

async def first_comments_await(uid):
    user = await fetch_user(uid)
    posts = await fetch_posts(user)
    return await fetch_comments(posts[0])         # stays flat
