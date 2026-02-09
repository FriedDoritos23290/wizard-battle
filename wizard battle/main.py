import random
import pygame as pg
import pygame_menu
from pygame import K_SPACE
from tensorflow.python.ops.gen_math_ops import xlogy

# from scipy.signal import ss2tf  <-- Удалите это, оно не нужно и требует установки scipy

# Импортируем класс жестов (файл gesture.py должен лежать рядом)
from gesture import Gesture

GESTURE_MODE = False  # Включаем режим жестов

pg.init()

FPS  = 60
SCREEN_WIDTH = 900
SCREEN_HEIGHT = 550
CHARACTER_WIDTH = 300
CHARACTER_HEIGHT = 375

font = pg.font.Font(None, 40)


def load_image(file, width, height):
    try:
        image = pg.image.load(file).convert_alpha()
        image = pg.transform.scale(image, (width, height))
        return image
    except FileNotFoundError:
        print(f"Ошибка: Файл {file} не найден. Проверьте папку images.")
        # Возвращаем пустой квадрат, чтобы игра не крашилась сразу
        surf = pg.Surface((width, height))
        surf.fill((255, 0, 255))
        return surf


def text_render(text):
    return font.render(str(text), True, "black")


class Player(pg.sprite.Sprite):
    def __init__(self, folder="fire wizard",first_player=True):
        super().__init__()

        self.folder = folder
        self.load_animations()

        if first_player:
            self.coord = (100, SCREEN_HEIGHT // 2)
            self.current_animation = self.idle_animation_right
            self.side = "right"
            self.key_right = pg.K_d
            self.key_left = pg.K_a
            self.key_down = pg.K_s
            self.key_charge = pg.K_SPACE
        else:
            self.coord = (SCREEN_WIDTH - 100,SCREEN_HEIGHT // 2)
            self.current_animation = self.idle_animation_left
            self.side = "left"
            self.key_right = pg.K_RIGHT
            self.key_left = pg.K_LEFT
            self.key_down = pg.K_DOWN
            self.key_charge = pg.K_RCTRL

        self.hp = 200

        self.image = self.idle_animation_right[0]

        self.current_image = 0

        self.current_animation = self.idle_animation_right

        self.rect = self.image.get_rect()

        self.rect.center = (100, SCREEN_HEIGHT // 2)

        self.timer = pg.time.get_ticks()

        self.interval = 300

        self.animation_mode = True

        self.charge_power = 0

        self.charge_indicator = pg.Surface((1, 10))  # fix initial width 0 bug

        self.charge_indicator.fill("red")

        self.charge_mode = False

        self.attack_mode = False

        self.attack_interval = 500

        self.fireballs = pg.sprite.Group()

    def load_animations(self):
        self.idle_animation_right = [load_image(f"images/{self.folder}/idle{i}.png", CHARACTER_WIDTH, CHARACTER_HEIGHT)
                                     for i in range(1, 4)]
        self.idle_animation_left = [pg.transform.flip(image, True, False) for image in self.idle_animation_right]
        self.move_animation_right = [load_image(f"images/{self.folder}/move{i}.png", CHARACTER_WIDTH, CHARACTER_HEIGHT)
                                     for i in range(1, 5)]
        self.move_animation_left = [pg.transform.flip(image, True, False) for image in self.move_animation_right]

        self.charge = [load_image(f"images/{self.folder}/charge.png", CHARACTER_WIDTH, CHARACTER_HEIGHT)]
        self.charge.append(pg.transform.flip(self.charge[0], True, False))
        self.attack = [load_image(f"images/{self.folder}/attack.png", CHARACTER_WIDTH, CHARACTER_HEIGHT)]
        self.attack.append(pg.transform.flip(self.attack[0], True, False))
        self.down = [load_image(f"images/{self.folder}/down.png", CHARACTER_WIDTH, CHARACTER_HEIGHT)]
        self.down.append(pg.transform.flip(self.down[0], True, False))

    # ОБНОВЛЕННЫЙ UPDATE
    def update(self, gesture):
        keys = pg.key.get_pressed()
        direction = 0

        if keys[self.key_left]:
            direction = -1
            self.side = "left"
        elif keys[self.key_right]:
            direction = 1
            self.side = "right"


        if keys[pg.K_LEFT]:
            direction = -1
            self.side = "left"
        elif keys[pg.K_RIGHT]:
            direction = 1
            self.side = "right"



        self.handle_attack_mode()
        self.handle_movement(direction, keys, gesture)
        self.handle_animation()

    def handle_attack_mode(self):
        if self.attack_mode:
            if pg.time.get_ticks() - self.timer > self.attack_interval:
                self.attack_mode = False
                self.timer = pg.time.get_ticks()

    def handle_movement(self, direction, keys, gesture):
        if self.attack_mode:
            return

        if direction != 0:
            self.animation_mode = True
            self.charge_mode = False
            self.rect.x += direction * 5  # Добавил скорость движения
            self.current_animation = self.move_animation_left if direction == -1 else self.move_animation_right

            if self.rect.right >= SCREEN_WIDTH:
                self.rect.right = SCREEN_WIDTH
            elif self.rect.left <= 0:
                self.rect.left = 0
        # ЛОГИКА ЖЕСТОВ
        elif (GESTURE_MODE and gesture == "live long") or (not GESTURE_MODE and keys[self.key_charge]):
            self.animation_mode = False
            self.image = self.charge[self.side != "right"]
            self.charge_mode = True

        elif keys[pg.K_s]:
            self.animation_mode = False
            self.charge_mode = False
            self.image = self.down[self.side != "right"]

        else:
            self.animation_mode = True
            self.charge_mode = False
            self.current_animation = self.idle_animation_left if self.side == "left" else self.idle_animation_right

    def handle_animation(self):
        if not self.charge_mode and self.charge_power > 0:
            self.attack_mode = True

        if self.animation_mode and not self.attack_mode:
            if pg.time.get_ticks() - self.timer > self.interval:
                self.current_image += 1
                if self.current_image >= len(self.current_animation):
                    self.current_image = 0
                self.image = self.current_animation[self.current_image]
                self.timer = pg.time.get_ticks()

        if self.charge_mode:
            self.charge_power += 1
            if self.charge_power > 0:
                self.charge_indicator = pg.Surface((self.charge_power, 10))
                self.charge_indicator.fill("red")
            if self.charge_power >= 100:
                self.charge_power = 100
                self.attack_mode = True

        if self.attack_mode and self.charge_power > 0:
            fireball_position = self.rect.topright if self.side == "right" else self.rect.topleft
            self.fireballs.add(Magicball(fireball_position, self.side, self.charge_power,f"{self.folder}"))
            self.charge_power = 0
            self.charge_mode = False
            self.image = self.attack[self.side != "right"]
            self.timer = pg.time.get_ticks()


class Magicball(pg.sprite.Sprite):
    def __init__(self, coord, side, power,folder):
        super().__init__()
        self.side = side
        self.power = power
        self.image = load_image(f"images/{folder}/magicball.png", 200, 150)
        if self.side == "right":
            self.image = pg.transform.flip(self.image, True,
                                           True)
        else:
            self.image = pg.transform.flip(self.image, False, True)

        self.rect = self.image.get_rect()
        self.rect.center = coord[0], coord[1] + 120

    def update(self):
        if self.side == "right":
            self.rect.x += 10
            if self.rect.left >= SCREEN_WIDTH:
                self.kill()
        else:
            self.rect.x -= 10
            if self.rect.right <= 0:
                self.kill()


class Enemy(pg.sprite.Sprite):
    def __init__(self, folder):
        super().__init__()

        self.direction = 0
        print(f"Загружаю анимации из папки {folder}")
        self.folder = folder
        print(f"self.folder = {self.folder}")
        self.load_animations()
        self.image = self.idle_animation_right[0]
        self.current_image = 0

        self.hp = 200

        self.current_animation = self.idle_animation_left
        self.rect = self.image.get_rect()
        self.rect.center = (SCREEN_WIDTH - 100, SCREEN_HEIGHT // 2)
        self.timer = pg.time.get_ticks()

        self.move_timer = pg.time.get_ticks()
        self.interval = 300
        self.move_interval = 300
        self.move_duration = random.randint(400, 1500)
        self.side = "left"
        self.animation_mode = True

        self.magic_balls = pg.sprite.Group()
        self.attack_mode = False
        self.charge_mode = False

        self.last_attack_time = 0 # Кулдаун (задержка) между выстрелами
        self.attack_start_time = 0 # Момент начала атаки
        self.attack_cooldown = 1500 # Пауза между атаками
        self.attack_delay = 500 # Задержка между выстрелами
        self.charge_power = 0


    def load_animations(self):
        # Загрузка анимации покоя (вправо)
        self.idle_animation_right = [load_image(f"images/{self.folder}/idle{i}.png", CHARACTER_WIDTH, CHARACTER_HEIGHT) for
                                     i in range(1, 4)]
        print(f"Загружено {len(self.idle_animation_right)} изображений для врага (idle_right)")
        # Загрузка анимации покоя (влево)
        self.idle_animation_left = [pg.transform.flip(image, True, False) for image in self.idle_animation_right]
        print(f"Загружено {len(self.idle_animation_left)} изображений для врага (idle_left)")
        # Загрузка анимации для ходьбы вправо
        self.move_animation_right = [load_image(f"images/{self.folder}/move{i}.png", CHARACTER_WIDTH, CHARACTER_HEIGHT) for
                                     i in range(1, 5)]
        print(f"Загружено {len(self.move_animation_right)} изображений для врага (move_right)")
        # Загрузка анимации для ходьбы влево
        self.move_animation_left = [pg.transform.flip(image, True, False) for image in self.move_animation_right]
        print(f"Загружено {len(self.move_animation_left)} изображений для врага (move_left)")
        # Загрузка анимации атаки вправо
        self.attack = [load_image(f"images/{self.folder}/attack.png", CHARACTER_WIDTH, CHARACTER_HEIGHT)]
        print(f"Загружено {len(self.attack)} изображений для врага (attack)")
        # Загрузка анимации атаки влево
        self.attack.append(pg.transform.flip(self.attack[0], True, False))
        print(f"Загружено {len(self.attack)} изображений для врага (attack - left)")


    def update(self, player):
        self.handle_attack_mode(player)
        self.handle_movement()
        self.handle_animation()

    def handle_attack_mode(self, player):
        now = pg.time.get_ticks()

        if self.attack_mode:
            return # Если атака уже идет - не атакуем по новой

        if now - self.last_attack_time < self.attack_cooldown: # Если время с последней атаки не прошло (кулдаун)
            return # Выходим из функции/метода (не даем атаковать)

        attack_probability = 1 # Начальный шанс атаки

        if player.charge_mode: # Если игрок заряжает свой удар
            attack_probability += 2 # Повышаем шанс на атаку врага


        # if not self.attack_mode and pg.time.get_ticks() - self.timer > self.attack_interval:
        if random.randint(1, 100) <= attack_probability:
            self.attack_mode = True
            self.attack_start_time = now
            self.last_attack_time = now

            self.charge_power = random.randint(1, 100)

            if player.rect.centerx < self.rect.centerx:
                self.side = "left"
            else:
                self.side = "right"

            self.animation_mode = False
            self.image = self.attack[self.side != "right"]
            self.timer = pg.time.get_ticks() # Сброс таймера

        # if self.attack_mode:
        #     if pg.time.get_ticks() - self.timer > self.attack_interval:
        #         self.attack_mode = False
        #         self.timer = pg.time.get_ticks()

    def handle_movement(self):
        if self.attack_mode:
            return

        now = pg.time.get_ticks()  # взять количество тиков

        if now - self.move_timer < self.move_duration:
            # включить режим анимации
            self.animation_mode = True
            # подвинуть по X координате на direction
            self.rect.x += self.direction

            self.current_animation = self.move_animation_left if self.direction == -1 else self.move_animation_right
        else:
            if random.randint(1, 100) == 1 and now - self.move_timer > self.move_interval:
                self.move_timer = pg.time.get_ticks()
                self.move_duration = random.randint(400,1500)  # случайное число от 400 до 1500
                self.direction = random.choice([-1, 1])
            else:
                # включить режим анимации
                self.animation_mode = True
                self.current_animation = self.idle_animation_left if self.side == "left" else self.idle_animation_right

                if self.rect.right >= SCREEN_WIDTH:
                    self.rect.right = SCREEN_WIDTH
                elif self.rect.left <= 0:
                    self.rect.left = 0



    def handle_animation(self):

        if self.animation_mode and not self.attack_mode:
            if pg.time.get_ticks() - self.timer > self.interval:
                self.current_image += 1
                if self.current_image >= len(self.current_animation):
                    self.current_image = 0
                self.image = self.current_animation[self.current_image]
                self.timer = pg.time.get_ticks()

        if self.attack_mode and self.charge_power > 0:
            if pg.time.get_ticks() - self.attack_start_time >= self.attack_delay:
                fireball_position = self.rect.topright if self.side == "right" else self.rect.topleft
                self.magic_balls.add(Magicball(fireball_position, self.side, self.charge_power, self.folder))
                self.charge_power = 0
                self.charge_mode = False
                self.attack_mode = False
                self.animation_mode = True
                self.image = self.attack[self.side != "right"]
                self.timer = pg.time.get_ticks()

class Menu:
    def __init__(self):
        self.surface = pg.display.set_mode((900,550))
        # self.menu = pygame_menu.Menu(
        #     height=550,
        #     width=900,
        #     theme=pygame_menu.themes.THEME_SOLARIZED,
        #     title="Меню"
        # )

        font = pygame_menu.font.FONT_8BIT
        pygame_menu.themes.THEME_SOLARIZED.widget_font = font
        self.menu = pygame_menu.Menu(
            height=550,
            theme=pygame_menu.themes.THEME_SOLARIZED,
            title='Меню',
            width=900,
        )

        self.menu.add.selector("One player mode:", [("Lightning wizard",1),("Earth monk", 2), ("Random",3)], onchange=self.set_enemy)

        self.menu.add.button("Play",self.start_one_player_game)

        self.menu.add.button("two player mode:")

        self.menu.add.selector("Left player:",[("Lightning wizard",1),("Earth monk", 2), ("Random",3)], onchange=self.set_enemy)

        self.menu.add.selector("Right player:",[("Lightning wizard",1),("Earth monk", 2), ("Random",3)], onchange=self.set_enemy)

        self.menu.add.button("Play", self.start_two_player_game)

        self.menu.add.button("Exit",quit)


        self.enemies = ["lightning wizard", "earth monk"]
        self.enemy = self.enemies[0]

        # Эти три строки — новые. Они нужны для хранения информации, кто за кого играет
        self.players = ["lightning wizard", "earth monk", "fire wizard"]
        self.left_player = self.players[0]
        self.right_player = self.players[0]



        self.run()


    def set_enemy(self,selected,value):
        """
        Мето для выбора врага. 
        
        Args:
            selected: Выбранный враг (например, "Lightning wizard")
            value: Переданное значение (например, 1)
        """
        if value in (1, 2): # Если переданное значение (1 или 2)
            self.enemy = self.enemies[value - 1] # Выбор врага из списка
        else: # Иначе (если 3 или любое другое)
            self.enemy = random.choice(self.enemies) # Случайный выбор врага

    def set_enemy(self, selected, value):
        if value in (1, 2):
            self.enemy = self.enemies[value - 1]
        else:
            self.enemy = random.choice(self.enemies)

    def set_left_player(self, selected, value):
        self.left_player = self.players[value - 1]

    def set_right_player(self, selected, value):
        self.right_player = self.players[value - 1]

    def start_one_player_game(self):
        Game("one player", (self.enemy))

    def start_two_player_game(self):
        Game("two players", (self.left_player, self.right_player))

    def run(self):
        self.menu.mainloop(self.surface)

    # def start_game(self):
    #     Game(self.enemy) # Передаем выбранного врага в Game

    def run(self):
        self.menu.mainloop(self.surface)

class Game:
    def __init__(self, mode, wizards):
        # Создание окна
        print(wizards)

        self.mode = mode

        self.screen = pg.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pg.display.set_caption("Битва магов")


        try:
            self.background = load_image("images/background.png", SCREEN_WIDTH, SCREEN_HEIGHT)
            self.foreground = load_image("images/foreground.png", SCREEN_WIDTH, SCREEN_HEIGHT)
        except:
            self.background = pg.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            self.foreground = pg.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            self.foreground.set_alpha(0)  # прозрачный

        if self.mode == "one player":
            self.player = Player()

            self.enemy = Enemy(wizards)
        elif self.mode == "two players":
            self.player = Player(wizards[0])
            self.enemy = Player(wizards[1],first_player=False)



        print(f"Class GAME: enemy = {self.enemy}")
        # self.enemy = Enemy(self.enemy) # Создаем экземпляр врага, передаем значение enemy в класс Enemy

        self.clock = pg.time.Clock()
        self.gesture = "None"


        global GESTURE_MODE
        if self.mode == "one player":
            print("Загрузка модуля жестов...")
            try:
                self.g = Gesture()
                print("Загрузка завершена")
            except Exception as e:
                print(f"Ошибка загрузки Gesture: {e}")
                print("Убедитесь, что файлы модели (mp_hand_gesture) находятся в папке.")
                exit()
        else:
            GESTURE_MODE = False

        self.GET_GESTURE = pg.USEREVENT + 1
        pg.time.set_timer(self.GET_GESTURE, 200)

        self.win = None


        self.is_running = True
        self.run()

    def run(self):
        while self.is_running:
            self.event()
            self.update()
            self.draw()
            self.clock.tick(FPS)

    def event(self):
        for event in pg.event.get():
            if event.type == pg.QUIT:
                # Освобождаем камеру перед выходом
                # if GESTURE_MODE and hasattr(self, 'g'):
                #     self.g.cap.release()
                if event.type == pg.QUIT:
                    self.is_running = False

            if GESTURE_MODE:
                if event.type == self.GET_GESTURE:
                    # Получаем жест в отдельном событии таймера
                    self.gesture = self.g.get_gesture()
                    # print(self.gesture) # Для отладки
            if event.type == pg.KEYDOWN and self.win is not None:
               self.is_running = False

    def update(self):
        if self.win is None:
            self.player.update(self.gesture) # Обновление логики игрока
            self.enemy.update(self.player) # Обновление логики врага (анимации, удары, ходьба)

            self.enemy.fireballs.update() # Обновление фаерболов у врага
            self.player.fireballs.update() # Обновление фаерболов у игрока

            if self.mode == "one player":
                hits = pg.sprite.spritecollide(self.enemy,self.player.fireballs,True,pg.sprite.collide_rect_ratio(0.3))
                for hit in hits:
                    self.enemy.hp  -= hit.power

            if self.player.image not in self.player.down: # Если игрок не присел
                hits = pg.sprite.spritecollide(self.player, self.enemy.fireballs, True,pg.sprite.collide_rect_ratio(0.3)) # Засчитываем попадания
                for hit in hits: # Для каждого попадания
                    self.player.hp -= hit.power # Вычитаем хп, учитывая силу удара

            if self.player.hp <= 0:
                self.win = self.enemy
            elif self.enemy.hp <= 0:
                self.win = self.player

    def draw(self):
        self.screen.blit(self.background, (0, 0))  # Отрисовка заднего фона

        self.screen.blit(self.enemy.image, self.enemy.rect)  # Отрисовка врага

        self.screen.blit(self.player.image, self.player.rect) # Отрисовка игрока
        # if self.player.charge_mode:
        #     self.screen.blit(self.player.charge_indicator,(self.player.rect.left + 120,self.player.rect.top))

        if self.mode == "two players":
            if self.enemy.charge_mode:
                self.screen.blit(self.enemy.charge_indicator,(self.enemy.rect.left + 120,self.enemy.rect.top))



        self.screen.blit(self.foreground, (0, 0)) # Отрисовка переднего фона

        # Отрисовка хп игрока
        pg.draw.rect(self.screen, pg.Color("green"), (10, 10, self.player.hp, 20))
        pg.draw.rect(self.screen,pg.Color("black"),(10,10, 100 * 2, 20),2)


        # Отрисовка хп врага
        pg.draw.rect(self.screen, pg.Color("green"), (SCREEN_WIDTH - 210,10,self.enemy.hp, 20))
        pg.draw.rect(self.screen,pg.Color("black"),(SCREEN_WIDTH - 210,10,100 * 2,20),2)

        # Отрисовка индикатора заряда у игрока
        if self.player.charge_mode:
            self.screen.blit(self.player.charge_indicator, (self.player.rect.left + 50, self.player.rect.top - 20))

        # Отрисовка индикатора заряда у врага
        if self.enemy.charge_mode:
            self.screen.blit(self.enemy.charge_indicator, (self.enemy.rect.left + 50, self.enemy.rect.top - 20))

        # Отрисовка фаерболов игрока
        self.player.fireballs.draw(self.screen)

        # Отрисовка фаерболов врага
        self.enemy.fireballs.draw(self.screen)

        if self.win == self.player:
            text = text_render("ПОБЕДА")
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            self.screen.blit(text, text_rect)
            text2 = text_render("Маг в левом углу")
            text_rect2 = text2.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
            self.screen.blit(text2, text_rect2)

        elif self.win == self.enemy:
            text = text_render("ПОБЕДА")
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            self.screen.blit(text, text_rect)
            text2 = text_render("Маг в правом углу")
            text_rect2 = text2.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
            self.screen.blit(text2, text_rect2)

        pg.display.flip()


if __name__ == "__main__":
    Menu()