import pygame
import math
import sys

pygame.init()

WIDTH, HEIGHT = 800, 450
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Paper Plane")

clock = pygame.time.Clock()
font = pygame.font.SysFont("meiryo", 18)

STATE_SET_ANGLE = 0
STATE_SET_POWER = 1
STATE_FLY = 2
state = STATE_SET_ANGLE

# 少し低めに投げる設定
angle_min = 25
angle_max = 60
angle_deg = 38
angle_dir = 1
power = 0
power_dir = 1

plane_x = 80
plane_y = 300
vel_x = 0
vel_y = 0

camera_x = 0
camera_y = 0

# --- 微調整ここから ---
g = 0.20              # 少しだけ軽く
air_drag_x = 0.0014   # 横抵抗を緩めて伸びる
air_drag_y = 0.0028   # 縦はそのまま
lift_factor = 0.025   # 揚力を少し強める
wind_x = 0.02         # 追い風は前回と同じ
# --- 微調整ここまで ---

ground_y = HEIGHT - 60
max_distance = 0.0
distance = 0.0


def draw_background(offset_x, offset_y):
    # 空グラデーション
    for i in range(HEIGHT):
        r, gcol, b = 190, 220, 255
        t = i / HEIGHT
        rr = int(r + (255 - r) * t * 0.5)
        gg = int(gcol + (255 - gcol) * t * 0.5)
        bb = int(b + (255 - b) * t * 0.5)
        pygame.draw.line(screen, (rr, gg, bb), (0, i), (WIDTH, i))

    base_y = ground_y - offset_y

    # 遠景の山
    pygame.draw.polygon(screen, (200, 225, 245),
        [(-300 - offset_x * 0.1, base_y),
         (200 - offset_x * 0.1, base_y - 100),
         (800 - offset_x * 0.1, base_y)])
    pygame.draw.polygon(screen, (180, 210, 235),
        [(100 - offset_x * 0.15, base_y),
         (500 - offset_x * 0.15, base_y - 70),
         (900 - offset_x * 0.15, base_y)])

    # 近景の山
    pygame.draw.polygon(screen, (160, 200, 230),
        [(-200 - offset_x * 0.25, base_y),
         (250 - offset_x * 0.25, base_y - 60),
         (700 - offset_x * 0.25, base_y)])
    pygame.draw.polygon(screen, (170, 210, 240),
        [(300 - offset_x * 0.3, base_y),
         (700 - offset_x * 0.3, base_y - 50),
         (1000 - offset_x * 0.3, base_y)])

    # 地面
    pygame.draw.rect(screen, (215, 245, 220), (0, base_y, WIDTH, HEIGHT - base_y))

    # 花・草
    for fx in range(0, WIDTH, 70):
        col = (255, 200 + fx % 30, 220)
        pygame.draw.circle(screen, col, (fx + int(offset_x * -0.4) % 70, base_y + 15), 3)
        pygame.draw.circle(screen, (180, 230, 180), (fx + 20 + int(offset_x * -0.3) % 70, base_y + 17), 2)

    # 雲
    clouds = [
        (100 - offset_x * 0.25 % 900, 60 - offset_y * 0.1, 120, 45),
        (400 - offset_x * 0.35 % 900, 30 - offset_y * 0.1, 160, 55),
        (650 - offset_x * 0.4 % 900, 80 - offset_y * 0.1, 200, 60),
    ]
    for cx, cy, w, h in clouds:
        pygame.draw.ellipse(screen, (255, 255, 255), (cx, cy, w, h))


def draw_plane(x, y, angle, cam_x, cam_y):
    body_len = 65
    wing = 24
    tail_len = 12
    rad = math.radians(angle)

    nose = (x - cam_x, y - cam_y)
    tail = (nose[0] - math.cos(rad) * body_len,
            nose[1] + math.sin(rad) * body_len)
    wing_pt = (tail[0] - math.sin(rad) * wing,
               tail[1] - math.cos(rad) * wing)
    tail_tip = (tail[0] - math.cos(rad) * tail_len,
                tail[1] + math.sin(rad) * tail_len)

    pygame.draw.polygon(screen, (255, 255, 255), [nose, tail, wing_pt])
    pygame.draw.line(screen, (255, 150, 190), nose, tail, 3)
    pygame.draw.line(screen, (255, 180, 200), tail, tail_tip, 2)
    pygame.draw.circle(screen, (255, 230, 240), nose, 3)


def draw_angle_gauge(current_angle):
    txt = font.render("角度", True, (80, 80, 80))
    screen.blit(txt, (20, 20))
    pygame.draw.rect(screen, (255, 240, 250), (20, 45, 140, 14), border_radius=7)
    ratio = (current_angle - angle_min) / (angle_max - angle_min)
    pygame.draw.rect(screen, (255, 150, 190), (22, 47, int(136 * ratio), 10), border_radius=5)
    val = font.render(f"{int(current_angle)}°", True, (120, 80, 100))
    screen.blit(val, (170, 42))


def draw_power_gauge(current_power):
    txt = font.render("力", True, (80, 80, 80))
    screen.blit(txt, (20, 70))
    pygame.draw.rect(screen, (240, 255, 250), (20, 95, 140, 14), border_radius=7)
    ratio = current_power / 100
    pygame.draw.rect(screen, (150, 220, 220), (22, 97, int(136 * ratio), 10), border_radius=5)
    val = font.render(f"{int(current_power)}%", True, (80, 120, 120))
    screen.blit(val, (170, 92))


def draw_distance(dist, best):
    txt = font.render(f"距離: {dist:.1f} m", True, (70, 70, 70))
    screen.blit(txt, (20, 130))
    txt2 = font.render(f"ベスト: {best:.1f} m", True, (120, 90, 90))
    screen.blit(txt2, (20, 155))
    if state != STATE_FLY:
        guide = font.render("スペースで決定", True, (120, 120, 120))
    else:
        guide = font.render("Rでやりなおし", True, (120, 120, 120))
    screen.blit(guide, (20, 180))


running = True

while running:
    dt = clock.tick(60)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                if state == STATE_SET_ANGLE:
                    state = STATE_SET_POWER
                elif state == STATE_SET_POWER:
                    state = STATE_FLY
                    speed = 5 + power * 0.25
                    rad = math.radians(angle_deg)
                    vel_x = math.cos(rad) * speed
                    vel_y = -math.sin(rad) * speed
                    plane_x = 80
                    plane_y = ground_y - 10
                    camera_x = 0
                    camera_y = 0
                    distance = 0.0
            if event.key == pygame.K_r:
                state = STATE_SET_ANGLE
                angle_deg = 38
                power = 0
                vel_x = 0
                vel_y = 0
                plane_x = 80
                plane_y = ground_y - 10
                camera_x = 0
                camera_y = 0

    if state == STATE_SET_ANGLE:
        angle_deg += angle_dir * 0.4 * (dt / 16)
        if angle_deg > angle_max:
            angle_deg = angle_max
            angle_dir = -1
        if angle_deg < angle_min:
            angle_deg = angle_min
            angle_dir = 1

    elif state == STATE_SET_POWER:
        power += power_dir * 0.6 * (dt / 16)
        if power > 100:
            power = 100
            power_dir = -1
        if power < 5:
            power = 5
            power_dir = 1

    elif state == STATE_FLY:
        speed = math.sqrt(vel_x**2 + vel_y**2)

        vel_x -= air_drag_x * speed * vel_x
        vel_y -= air_drag_y * speed * vel_y
        vel_y += g
        if vel_x > 0:
            vel_y -= lift_factor * vel_x
        vel_x += wind_x

        plane_x += vel_x
        plane_y += vel_y

        distance = max(0.0, plane_x - 80)
        if distance > max_distance:
            max_distance = distance

        # カメラ追従（画面を超えたら）
        right_border = camera_x + WIDTH * 0.65
        if plane_x > right_border:
            camera_x += (plane_x - right_border) * 0.2
        top_border = camera_y + HEIGHT * 0.25
        bottom_border = camera_y + HEIGHT * 0.75
        if plane_y < top_border:
            camera_y += (plane_y - top_border) * 0.2
        elif plane_y > bottom_border:
            camera_y += (plane_y - bottom_border) * 0.2

        if plane_y >= ground_y - 2:
            plane_y = ground_y - 2
            vel_x = 0
            vel_y = 0

    draw_background(camera_x, camera_y)
    draw_angle_gauge(angle_deg)
    draw_power_gauge(power if state != STATE_SET_ANGLE else 0)
    draw_distance(distance / 5.0, max_distance / 5.0)

    if state == STATE_FLY and (vel_x != 0 or vel_y != 0):
        ang = math.degrees(math.atan2(-vel_y, vel_x))
    else:
        ang = angle_deg
    draw_plane(plane_x, plane_y, ang, camera_x, camera_y)

    pygame.display.flip()

pygame.quit()
sys.exit()
