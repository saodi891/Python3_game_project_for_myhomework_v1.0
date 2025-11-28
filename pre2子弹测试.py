import pygame
import sys
import random

pygame.init()

screen_width, screen_height = 1800, 1200
screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption("金属腐蚀与防护")
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
GREEN = (0, 255, 0)

LEVEL_MESSAGE_EVENT = pygame.USEREVENT + 1

def display_level_message(duration=2000):
    font = pygame.font.Font(None, 74)
    text = font.render(f"Level {current_level}.{sub_level}", True, WHITE)
    text_rect = text.get_rect(center=(screen_width // 2, screen_height // 2))
    screen.blit(text, text_rect)
    pygame.time.set_timer(LEVEL_MESSAGE_EVENT, duration)
    return True  # 消息可见性标志

# 初始化音频模块
pygame.mixer.init()

# 加载背景图像
backgrounds = [pygame.image.load(f"background_1_{i+1}.png").convert_alpha() for i in range(9)]
backgrounds = [pygame.transform.scale(bg, (screen_width, screen_height)) for bg in backgrounds]

# 加载角色、敌人和武器图像
character_images = [pygame.image.load(f"player{i+1}.png").convert_alpha() for i in range(4)]

# 假设每个敌人有多个动画帧
enemy_animations = [
    [pygame.image.load(f"enemy1_{i+1}.png").convert_alpha() for i in range(4)],  # 敌人1动画
    [pygame.image.load(f"enemy2_{i+1}.png").convert_alpha() for i in range(4)],  # 敌人2动画
    [pygame.image.load(f"enemy3_{i+1}.png").convert_alpha() for i in range(4)],  # 敌人3动画
    [pygame.image.load(f"enemy4_{i+1}.png").convert_alpha() for i in range(4)]   # 敌人4动画（BOSS）
]

weapon_images = [
    pygame.image.load("weapon1.png").convert_alpha(),
    pygame.image.load("weapon2.png").convert_alpha(),
    pygame.image.load("weapon3.png").convert_alpha()
]
bullet_image = pygame.image.load("bullet.png").convert_alpha()
bullet0_image = pygame.image.load("bullet0.png").convert_alpha()  # 新增子弹0图像

# 调整子弹大小为原来的1/2
bullet_image = pygame.transform.scale(bullet_image, (bullet_image.get_width() // 2, bullet_image.get_height() // 2))
bullet0_image = pygame.transform.scale(bullet0_image, (bullet0_image.get_width() // 2, bullet0_image.get_height() // 2))

# 加载音效
jump_sound = pygame.mixer.Sound("jump.wav")
hurt_sound = pygame.mixer.Sound("hurt.wav")
boss_spawn_sound = pygame.mixer.Sound("boss_spawn.wav")
down_sound = pygame.mixer.Sound("down.wav")
dash_sound = pygame.mixer.Sound("dash.wav")
swing_sound = pygame.mixer.Sound("swing.wav")
swing0_sound = pygame.mixer.Sound("swing0.wav")  # 新增右挥动音效
shoot_sound = pygame.mixer.Sound("shoot.wav")
die_sound = pygame.mixer.Sound("die.wav")
abc_sound = pygame.mixer.Sound("abc.wav")  # 新增敌人三死亡音效
cdwell_sound = pygame.mixer.Sound("cdwell.wav")  # 新增冷却完成音效

# 定义角色和敌人的属性
class Character(pygame.sprite.Sprite):
    def __init__(self, images, x, y, health):
        super().__init__()
        self.images = images
        self.current_image = 0
        self.image = self.images[self.current_image]
        self.rect = self.image.get_rect(topleft=(x, y))
        self.visible = True  # 添加一个可见性属性
        self.health = health  # 添加血量属性
        self.hurt_time = 0  # 受伤时间计数器
        self.last_frame_time = 0  # 上一帧的时间戳
        self.flipped = False  # 是否翻转图像

    def update_hurt(self, current_time):
        if self.hurt_time > 0 and current_time - self.hurt_time < 500:
            self.image.fill(RED, special_flags=pygame.BLEND_RGB_ADD)
        else:
            self.image.fill(WHITE, special_flags=pygame.BLEND_RGB_SUB)

    def animate(self, current_time):
        frame_delay = 250  # 每个帧持续的时间（毫秒）
        if current_time - self.last_frame_time > frame_delay:
            self.current_image = (self.current_image + 1) % len(self.images)
            self.image = self.images[self.current_image]
            self.last_frame_time = current_time

    def flip_image(self, should_flip):
        if should_flip != self.flipped:
            self.image = pygame.transform.flip(self.image, True, False)
            self.flipped = should_flip

class Enemy(Character):
    def __init__(self, images, x, y, speed_x, speed_y, health, enemy_type):
        super().__init__(images, x, y, health)
        self.speed_x = speed_x
        self.speed_y = speed_y
        self.velocity_y = 0
        self.spawn_time = None
        self.teleport_times = []
        self.player_pos = None
        self.enemy_type = enemy_type  # 添加敌人类型属性
        self.target_pos = None  # 目标位置
        self.moving_towards_target = False  # 是否正在朝目标移动
        self.on_ground = False
        self.jump_count = 0

    def update(self, player_pos=None, current_time=None):
        self.animate(current_time)
        
        if self.enemy_type == 3:  # 敌人三：向目标位置移动
            if self.moving_towards_target and self.target_pos:
                dx = self.target_pos[0] - self.rect.centerx
                dy = self.target_pos[1] - self.rect.centery
                
                distance = max(abs(dx), abs(dy))
                if distance > 0:
                    step_x = self.speed_x * dx / distance
                    step_y = self.speed_y * dy / distance
                    
                    new_rect = self.rect.move(step_x, step_y)
                    
                    # 确保敌人不会移出屏幕边界
                    if 0 <= new_rect.left <= screen_width - new_rect.width and 0 <= new_rect.top <= screen_height - new_rect.height:
                        self.rect = new_rect
                    else:
                        abc_sound.play()  # 播放敌人三死亡音效
                        self.kill()
            
        elif self.speed_x != 0 or self.speed_y != 0:
            if player_pos:
                self.player_pos = player_pos

            if self.player_pos:
                if self.player_pos[0] < self.rect.centerx:
                    self.speed_x = -abs(self.speed_x)
                else:
                    self.speed_x = abs(self.speed_x)

                if self.player_pos[1] < self.rect.y and self.on_ground and self.enemy_type == 0 and self.jump_count < 2:
                    self.velocity_y = -12
                    self.on_ground = False
                    self.jump_count += 1
                    jump_sound.play()
                self.velocity_y += gravity
                self.rect.y += self.velocity_y

                if self.rect.bottom >= 1000:
                    self.rect.bottom = 1000
                    self.velocity_y = 0
                    self.on_ground = True
                    self.jump_count = 0
                    if not self.on_ground:
                        down_sound.play()
                        self.on_ground = True

            self.rect.x += self.speed_x

            if self.rect.right < 0:
                self.rect.x = screen_width

        elif self.spawn_time is not None:
            current_time = pygame.time.get_ticks()
            if current_time - self.spawn_time >= 5000:  # 5 seconds after spawn
                self.teleport_to_corner()
                self.spawn_time = None
            elif current_time - self.spawn_time < 5000:
                self.rect.topleft = (screen_width // 2 - self.rect.width // 2, screen_height // 2 - self.rect.height // 2)

        elif self.teleport_times:
            current_time = pygame.time.get_ticks()
            while self.teleport_times and current_time - self.teleport_times[0] >= 9000:  # 9 seconds interval
                self.teleport_to_corner()
                del self.teleport_times[0]

        # 镜像绘制敌人
        self.flip_image(self.speed_x < 0)

    def teleport_to_corner(self):
        corners = [(0, 0), (screen_width - self.rect.width, 0),
                   (0, screen_height - self.rect.height), (screen_width - self.rect.width, screen_height - self.rect.height)]
        corner = random.choice(corners)
        self.rect.topleft = corner
        self.teleport_times.append(pygame.time.get_ticks())

class Player(Character):
    def __init__(self, images, x, y, health):
        super().__init__(images, x, y, health)
        self.velocity = [0, 0]
        self.on_ground = False
        self.jump_count = 0
        self.weapon = None
        self.last_attack_time = 0
        self.last_sprint_time = 0
        self.sprinting = False
        self.invulnerable = False  # 无敌状态
        self.last_invulnerable_time = 0
        self.last_jump_time = 0  # 上一次跳跃的时间戳
        self.jumping = False
        self.dash_cooldown = 0  # 冲刺冷却时间

    def update(self, keys, current_time):
        self.animate(current_time)
        sprint_speed_multiplier = 1.5 if self.sprinting else 1
        base_speed = player_speed * sprint_speed_multiplier
        
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            if self.rect.left < 0:
                self.velocity[0] = 0
            else:
                self.velocity[0] = -base_speed
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            if sub_level == 6 and self.rect.right >= screen_width:
                self.velocity[0] = 0
            else:
                self.velocity[0] = base_speed
        elif self.on_ground:
            self.velocity[0] = 0

        if keys[pygame.K_SPACE]:
            if self.on_ground and current_time - self.last_jump_time > 500:
                self.velocity[1] = jump_speed
                self.on_ground = False
                self.jump_count = 1
                self.jumping = True
                self.last_jump_time = current_time
                jump_sound.play()  # 播放跳跃音效
        if (keys[pygame.K_UP] or keys[pygame.K_w]) and self.jump_count == 1:
            self.velocity[1] = jump_speed2
            jump_sound.play()
            self.jump_count = 0

        self.velocity[1] += gravity
        self.rect.x += self.velocity[0]
        self.rect.y += self.velocity[1]

        if self.rect.bottom >= 1000:
            self.rect.bottom = 1000
            self.velocity[1] = 0
            self.on_ground = True
            self.jump_count = 0
            if self.jumping:
                down_sound.play()
                self.jumping = False

        # 处理冲刺逻辑
        if keys[pygame.K_LSHIFT] and keys[pygame.K_LEFT]:
            if current_time - self.last_sprint_time > 3000:
                self.rect.x -= 100  # 修改冲刺距离为100像素
                self.invulnerable = True
                self.last_invulnerable_time = current_time
                dash_sound.play()
                self.last_sprint_time = current_time
                cdwell_sound.play()  # 播放冷却完成音效
        elif keys[pygame.K_LSHIFT]:
            if current_time - self.last_sprint_time > 3000:
                self.rect.x += 100  # 修改冲刺距离为100像素
                self.invulnerable = True
                self.last_invulnerable_time = current_time
                dash_sound.play()
                self.last_sprint_time = current_time
                cdwell_sound.play()  # 播放冷却完成音效
        else:
            if self.invulnerable and current_time - self.last_invulnerable_time > 1000:
                self.invulnerable = False

    def attack(self, weapon_id, mouse_pos):
        current_time = pygame.time.get_ticks()
        if weapon_id == 0:
            if current_time - self.last_attack_time > 100:
                angle = -90 if mouse_pos[0] < self.rect.centerx else 90
                self.swing_weapon(angle)
                self.last_attack_time = current_time
        elif weapon_id == 1:
            if current_time - self.last_attack_time > 2000:
                direction = [-1, 1][mouse_pos[0] > self.rect.centerx]
                self.attack_forward(direction)
                self.last_attack_time = current_time
        elif weapon_id == 2:
            if current_time - self.last_attack_time > 100:
                if mouse_pos[0] < self.rect.centerx:  # 左键点击且鼠标在角色左边
                    self.shoot_bullet_left()
                else:
                    direction = [-1, 1][mouse_pos[0] > self.rect.centerx]
                    self.shoot_bullet(direction)
                self.last_attack_time = current_time

    def swing_weapon(self, angle):
        if angle == -90:
            swing_sound.play()
        elif angle == 90:
            swing0_sound.play()

    def attack_forward(self, direction):
        hitbox = pygame.Rect(self.rect.centerx + direction * 50, self.rect.centery - 50, 100, 100)
        for enemy in enemies:
            if hitbox.colliderect(enemy.rect):
                enemy.health -= 1
                hurt_sound.play()

    def shoot_bullet(self, direction):
        bullet = Bullet(bullet_image, self.rect.centerx, self.rect.centery, direction * bullet_speed)
        all_sprites.add(bullet)
        bullets.add(bullet)
        shoot_sound.play()

    def shoot_bullet_left(self):
        bullet = Bullet(bullet0_image, self.rect.centerx, self.rect.centery, -bullet_speed)  # 发射向左的子弹
        all_sprites.add(bullet)
        bullets.add(bullet)
        shoot_sound.play()

class Bullet(pygame.sprite.Sprite):
    def __init__(self, image, x, y, velocity_x):
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(center=(x, y))
        self.velocity_x = velocity_x

    def update(self):
        self.rect.x += self.velocity_x
        if self.rect.right < 0 or self.rect.left > screen_width:
            self.kill()

class Weapon(pygame.sprite.Sprite):
    def __init__(self, image, x, y):
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(center=(x, y))

# 创建精灵组
all_sprites = pygame.sprite.Group()
enemies = pygame.sprite.Group()
bullets = pygame.sprite.Group()
weapons = pygame.sprite.Group()

# 创建角色，并设置不同的血量
characters = [Player(character_images, x, screen_height // 2 - 50, health) for x, health in zip(range(800, 1600, 200), [5, 7, 3, 4])]
for char in characters:
    all_sprites.add(char)

player = None
selected_character_index = -1  # 添加一个变量来存储被选择的角色索引
gravity = 0.5
jump_speed = -20
jump_speed2 = -18
player_speed = 7
sprint_speed = 15
bullet_speed = 10

current_level = 1
sub_level = 1
message_visible = False
level_text = None

running = True
clock = pygame.time.Clock()
font = pygame.font.Font(None, 36)  # 用于显示血量的字体
small_font = pygame.font.Font(None, 24)  # 用于显示敌人头顶血量的字体

collision_start_time = {}
boss_spawned = False
last_summon_time = 0
last_teleport_time = 0
boss = None  # 全局变量保存BOSS实例

def spawn_enemies(level, sub_level):
    global boss
    enemies.empty()
    weapons.empty()
    enemy_combinations = []

    if level == 1 and sub_level == 2:
        # 在关卡二生成三种武器
        weapon_positions = [
            (screen_width // 2, screen_height // 2),
            (screen_width // 3, screen_height // 2),
            (2 * screen_width // 3, screen_height // 2)
        ]
        for pos, img in zip(weapon_positions, weapon_images[:3]):  # 确保只使用前三种武器
            weapon = Weapon(img, pos[0], pos[1])
            weapons.add(weapon)
            all_sprites.add(weapon)

    if level == 1 and sub_level == 3:
        enemy_combinations = [(enemy_animations[0], -7, 0, 10, 0)] * 3  # 三只敌人一
    elif level == 1 and sub_level == 4:
        enemy_combinations = [(enemy_animations[0], -7, 0, 10, 0)] * 2 + [(enemy_animations[1], -4, 0, 5, 1)]  # 两只敌人一和一只敌人二
    elif level == 1 and sub_level == 5:
        enemy_combinations = [(enemy_animations[0], -7, 0, 10, 0)] * 3 + [(enemy_animations[1], -4, 0, 5, 1)] * 2  # 三只敌人一和两只敌人二
    elif level == 1 and sub_level == 6:
        global boss_spawned
        boss_spawned = True
        boss = Enemy(enemy_animations[3], screen_width // 2, screen_height // 2, 0, 0, 100, 4)
        boss.spawn_time = pygame.time.get_ticks()
        enemies.add(boss)
        all_sprites.add(boss)
        boss_spawn_sound.play()  # 播放BOSS出现音效
        return
    
    y_positions = [50, 150, 250, 350, 450, 550]
    for idx, (imgs, spdx, spdy, hp, etype) in enumerate(enemy_combinations):
        enemy = Enemy(imgs, screen_width, y_positions[idx % len(y_positions)], spdx, spdy, hp, etype)
        enemies.add(enemy)
        all_sprites.add(enemy)

def summon_enemy_three(position, target_position):
    enemy_three = Enemy(enemy_animations[2], position[0], position[1], 5, 5, 1, 3)  # 血量改为1
    enemy_three.target_pos = target_position
    enemy_three.moving_towards_target = True
    enemies.add(enemy_three)
    all_sprites.add(enemy_three)

# 初始生成敌人
spawn_enemies(current_level, sub_level)

# 全局变量来跟踪选中的武器
selected_weapon_index = -1

while running:
    current_time = pygame.time.get_ticks()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = pygame.mouse.get_pos()
            if not player:
                for i, char in enumerate(characters):
                    if char.rect.collidepoint(mouse_pos):
                        player = char
                        selected_character_index = i 
                        for j, c in enumerate(characters):
                            if j != i:
                                c.visible = False 
                                characters[j].kill()  
                        player.rect.topleft = (100, screen_height // 2 - 50)  
                        break
            elif weapons:
                for weapon in weapons:
                    if weapon.rect.collidepoint(mouse_pos):
                        # 获取武器在列表中的索引
                        selected_weapon_index = weapons.sprites().index(weapon)
                        player.weapon = selected_weapon_index
                        weapon.kill()  # 移除选定的武器
                        # 清空剩余的武器
                        for w in weapons:
                            w.kill()
                        break
        elif event.type == LEVEL_MESSAGE_EVENT:
            message_visible = False

    keys = pygame.key.get_pressed()
    if player:
        player.update(keys, current_time)
        player.sprinting = keys[pygame.K_LSHIFT]  # 设置冲刺状态
        mouse_buttons = pygame.mouse.get_pressed()
        mouse_pos = pygame.mouse.get_pos()
        if mouse_buttons[0]: 
            player.attack(player.weapon, mouse_pos)
        elif mouse_buttons[2]: 
            player.attack(player.weapon, mouse_pos)

        # 碰撞检测
        for enemy in enemies:
            if player.rect.colliderect(enemy.rect) and not player.invulnerable:
                collision_key = id(enemy)
                if collision_key not in collision_start_time:
                    collision_start_time[collision_key] = current_time
                elif current_time - collision_start_time[collision_key] >= 1000:
                    player.health -= 1
                    player.hurt_time = current_time
                    player.rect.x += 50 * (-1 if player.rect.centerx < enemy.rect.centerx else 1)
                    player.rect.y += 50 * (-1 if player.rect.centery < enemy.rect.centery else 1)
                    hurt_sound.play()
                    if enemy.enemy_type == 3:  # 敌人三接触即死亡并攻击玩家
                        abc_sound.play()  # 播放敌人三死亡音效
                        enemy.kill()
                        enemy.health -= 1  # 自身也受到一点伤害
                    elif enemy.enemy_type != 4:  # 不是BOSS
                        enemy.health -= 1
                    collision_start_time.pop(collision_key)
            else:
                collision_start_time.pop(id(enemy), None)

        if player.rect.right >= screen_width and sub_level < 6:
            sub_level += 1
            player.rect.topleft = (110, screen_height // 2 - 50)  # 复位到屏幕左侧边缘
            message_visible = display_level_message()
            spawn_enemies(current_level, sub_level)

        # 如果玩家的生命值为0或更低，播放死亡音效并结束游戏
        if player.health <= 0:
            die_sound.play()
            pygame.time.wait(2000)  # 等待2秒后退出
            running = False

    # BOSS召唤敌人三逻辑
    if sub_level == 6 and boss_spawned:
        current_time = pygame.time.get_ticks()
        if current_time - last_summon_time >= 3000:  # 每隔3秒召唤一只敌人三
            last_summon_time = current_time
            if player and boss:
                summon_enemy_three(boss.rect.center, player.rect.center)

        if current_time - last_teleport_time >= 9000:  # 每隔9秒传送一次
            last_teleport_time = current_time
            if boss:
                boss.teleport_to_corner()

    enemies.update(player.rect.topleft if player else None, current_time)
    bullets.update()

    # 子弹与敌人碰撞检测
    for bullet in bullets:
        for enemy in enemies:
            if bullet.rect.colliderect(enemy.rect):
                enemy.health -= 1
                hurt_sound.play()
                bullet.kill()
                if enemy.health <= 0:
                    if enemy.enemy_type == 3:
                        abc_sound.play()  # 播放敌人三死亡音效
                    enemy.kill()

    # 绘制
    screen.blit(backgrounds[sub_level - 1], (0, 0))

    if message_visible:
        text = font.render(f"Level {current_level}.{sub_level}", True, WHITE)
        text_rect = text.get_rect(center=(screen_width // 2, screen_height // 2))
        screen.blit(text, text_rect)

    # 显示血量
    if player:
        player.update_hurt(current_time)
        health_text = font.render(f"Health: {player.health}", True, WHITE)
        health_rect = health_text.get_rect(topleft=(100, 100))
        screen.blit(health_text, health_rect)

    # 显示敌人血量（仅敌人1和敌人2）
    for enemy in enemies:
        if enemy.health > 0 and enemy.enemy_type not in [3, 4]:
            health_text = small_font.render(f"HP: {enemy.health}", True, WHITE)
            health_rect = health_text.get_rect(topleft=(enemy.rect.topright))
            health_rect.x -= health_rect.width + 10  # 稍微偏移到敌人头顶
            health_rect.y -= health_rect.height // 2  # 垂直居中
            screen.blit(health_text, health_rect)

    # 特别处理关卡6的BOSS血量显示
    if sub_level == 6 and boss_spawned and boss:
        boss_health_text = font.render(f"Boss HP: {boss.health}", True, RED)
        boss_health_rect = boss_health_text.get_rect(center=(screen_width // 2, 50))
        screen.blit(boss_health_text, boss_health_rect)

    # 只绘制可见的角色和敌人
    for sprite in all_sprites:
        if isinstance(sprite, Character) and (sprite == player or sprite.visible):
            screen.blit(sprite.image, sprite.rect)
        elif isinstance(sprite, Enemy):
            if sprite.enemy_type == 4 and sprite.rect.centerx > screen_width // 2:
                flipped_image = pygame.transform.flip(sprite.image, True, False)
                screen.blit(flipped_image, sprite.rect)
            else:
                screen.blit(sprite.image, sprite.rect)
        elif isinstance(sprite, Bullet):
            screen.blit(sprite.image, sprite.rect)

    # 最后绘制武器，确保它们总是在最高图层
    for weapon in weapons:
        if player and player.weapon is not None and weapon == weapons.sprites()[player.weapon]:
            # 根据武器ID决定武器的位置
            if player.weapon == 0:  # weapon1
                weapon_offset = (0, -player.rect.height // 2)  # 武器在玩家头顶
            elif player.weapon == 1:  # weapon2
                weapon_offset = (0, 0)  # 武器在玩家身体上
            elif player.weapon == 2:  # weapon3
                weapon_offset = (player.rect.width // 2, 0)  # 武器在玩家右边
            screen.blit(weapon.image, (player.rect.centerx + weapon_offset[0], player.rect.centery + weapon_offset[1]))

    pygame.display.flip()
    clock.tick(120)  # 控制帧率为120fps

pygame.quit()
sys.exit()



