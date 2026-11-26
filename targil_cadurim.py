import random
import sys
import threading
import time
import pygame
import requests

OLLAMA_API_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "gemma2"
CHECK_INTERVAL_SEC = 1.5

# Gets amount of balls to draw
while True:
    user_input = input("How many balls/threads to create? ")
    if user_input.isdigit():
        amount_of_balls = int(user_input)
        break
    print("Invalid input. Please enter a valid integer.")

# Initialize Pygame
pygame.init()

screen_width = 800
screen_height = 600
screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption("cadurim koftsim")

# Shared state
balls = []
balls_lock = threading.Lock()
stop_event = threading.Event()

seen_green_ball_ids = set()
total_green_balls_lock = threading.Lock()

ai_state_lock = threading.Lock()
ai_green_count = 0


def is_green_rgb(rgb):
    """
    check if ball is in green color range
    :param rgb:
    :return:
    """
    r, g, b = rgb
    return g >= 110 and (g - r) >= 30 and (g - b) >= 30


def describe_color(rgb):
    """
    tells the ball what color it is
    :param rgb:
    :return:
    """
    r, g, b = rgb
    if g >= 110 and (g - r) >= 30 and (g - b) >= 30:
        return "GREEN"
    return "OTHER"


def query_ollama_green_balls(snapshot):
    """sends current state of balls to ollama agent that checks the balls and returns the answer to the question"""

    lines = []
    for b in snapshot:
        r, g, b_val = b["color"]
        label = describe_color(b["color"])
        lines.append(
            f"- Ball #{b['id']}: pos=({int(b['x'])}, {int(b['y'])}), "
            f"RGB=({r}, {g}, {b_val}), approximate_color={label}"
        )

    system_prompt = (
        "You count how many balls on screen are GREEN. "
        "A ball counts as GREEN if its approximate_color is GREEN or its RGB has Green "
        "dominant: G >= 110, G - R >= 30, and G - B >= 30. "
        "Reply with ONLY a single integer (0 or greater). No words, no punctuation."
    )
    user_prompt = (
        f"There are currently {len(snapshot)} active balls on screen:\n"
        + "\n".join(lines)
        + "\nHow many GREEN balls are currently on screen?"
    )

    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "options": {"temperature": 0.0},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    resp = requests.post(OLLAMA_API_URL, json=payload, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    raw_reply = data.get("message", {}).get("content", "").strip()
    try:
        count = int(raw_reply)
    except ValueError:
        return None, f"Could not parse integer from reply: {raw_reply!r}"
    return count, None


def ai_checker_worker():
    """Background thread that periodically asks Ollama how many green balls are on screen."""
    global ai_green_count

    while not stop_event.is_set():
        with balls_lock:
            snapshot = [
                {
                    "id": b["id"],
                    "x": b["x"],
                    "y": b["y"],
                    "color": b["color"],
                }
                for b in balls
            ]

        try:
            count, err = query_ollama_green_balls(snapshot)

            if err is None:
                with ai_state_lock:
                    ai_green_count = count
                print(f"[AI] Green balls on screen: {count}")
            else:
                print(f"[AI] {err}")
        except requests.RequestException as exc:
            print(f"[AI] Request failed: {exc}")

        stop_event.wait(CHECK_INTERVAL_SEC)


# Each thread waits its turn, spawns a ball, teleports it, and stops when done
def ball_worker(ball_id):
    time.sleep(ball_id * 0.4)

    color = (
        random.randint(0, 255),
        random.randint(0, 255),
        random.randint(0, 255),
    )

    if is_green_rgb(color):
        with total_green_balls_lock:
            seen_green_ball_ids.add(ball_id)

    ball = {
        "id": ball_id,
        "x": random.randint(50, screen_width - 50),
        "y": random.randint(50, screen_height - 50),
        "color": color,
        "hops": random.randint(5, 15),
        "radius": 25,
    }

    with balls_lock:
        balls.append(ball)
        active_now = len(balls)
    print(f"Ball {ball_id} added. Active balls: {active_now}")

    for _ in range(ball["hops"]):
        if stop_event.is_set():
            return
        time.sleep(0.8)
        with balls_lock:
            ball["x"] = random.randint(50, screen_width - 50)
            ball["y"] = random.randint(50, screen_height - 50)

    with balls_lock:
        if ball in balls:
            balls.remove(ball)
        active_now = len(balls)
    print(f"Ball {ball_id} finished its hops and stopped. Active balls: {active_now}")


# Start AI thread and ball threads
ai_thread = threading.Thread(target=ai_checker_worker, daemon=True)
ai_thread.start()

threads = []
for i in range(amount_of_balls):
    t = threading.Thread(target=ball_worker, args=(i,))
    threads.append(t)
    t.start()

# Main Pygame Game Loop
clock = pygame.time.Clock()
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill((0, 0, 0))

    with balls_lock:
        balls_copy = [dict(b) for b in balls]

    for ball in balls_copy:
        pygame.draw.circle(
            screen,
            ball["color"],
            (int(ball["x"]), int(ball["y"])),
            ball["radius"],
        )

    pygame.display.flip()
    clock.tick(60)

    if not balls_copy:
        running = False

stop_event.set()

for t in threads:
    t.join()
ai_thread.join(timeout=2)

pygame.quit()

with total_green_balls_lock:
    total_green = len(seen_green_ball_ids)

print(f"\nTotal green balls in total: {total_green}")
sys.exit()