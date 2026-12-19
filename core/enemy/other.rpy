# -*- coding: utf-8 -*-
# core/enemy/other.rpy
init -4 python in v1FNaSR:
    import collections as _collections
    import random as _random
    import threading as _threading
    import weakref as _weakref

    class EnemyContext(DebugContext):
        __slots__ = ("_enemy", "_memory",)

        def __init__(self, enemy):
            if not isinstance(enemy, BaseEnemy):
                raise FNaSRTypeError("'enemy' должен быть 'BaseEnemy', получено: {}".format(type(enemy)))

            super(EnemyContext, self).__init__()
            native_object.__setattr__(self, "_enemy", _weakref.ref(enemy))
            native_object.__setattr__(self, "_memory", set())

        @property
        def enemy(self):
            return self._enemy()

        def remember(self, key, value):
            self.set(key, value)
            self._memory.add(key)

        def reset(self):
            for k in iter_keys(dict(self._data)):
                if k not in self._memory:
                    del self._data[k]

        def clear(self):
            super(EnemyContext, self).clear()
            self._memory.clear()

        def __setattr__(self, name, value):
            if name in ("_enemy", "_memory",):
                raise FNaSRAttributeError("Attribute '{}' is an internal attribute.".format(name))
            super(EnemyContext, self).__setattr__(name, value)

        def __delattr__(self, name):
            super(EnemyContext, self).__delattr__(name)
            self._memory.discard(name)

    class PathGenerator(native_object):
        _location_system = None
        _player_manager = None

        @classmethod
        def clear_cache(cls):
            cls._location_system = None
            cls._player_manager = None

        @classmethod
        def _get_location_system(cls):
            if cls._location_system is None:
                cls._location_system = get_system("location")

            return cls._location_system

        @classmethod
        def _get_player_manager(cls):
            if cls._player_manager is None:
                cls._player_manager = get_system("player")

            return cls._player_manager

        @staticmethod
        def _snapshot_graph(locations):
            """Создаёт снимок графа: {location_id: ((neighbor_id, direction), ...)}."""
            return dict(
                (location_id, tuple(location.connections))
                for location_id, location in iter_items(locations)
            )

        @classmethod
        def generate_path(cls, start_location_id=None, end_location_id=None):
            """
            Строит путь от заданной локации до цели.

            Если start_location_id не указан, выбирает случайную точку
            появления и строит путь от неё до цели.

            Если end_location_id не указан, целью становится текущая
            локация игрока.

            Возвращает список ID локаций или None, если путь не найден.
            """
            if start_location_id is None:
                return cls.generate_spawn_path(end_location_id)

            location_system = cls._get_location_system()
            start_location_id = LocationTools.normalize_id(start_location_id)

            if end_location_id is None:
                player_manager = cls._get_player_manager()
                end_location_id = player_manager.current_player.current_location.id

            end_location_id = LocationTools.normalize_id(end_location_id)

            with _LOCATION_LOCK:
                location_system.require_location(start_location_id)
                location_system.require_location(end_location_id)

                locations = location_system.locations
                graph = cls._snapshot_graph(locations)

            return cls.find_path(
                start_location_id,
                end_location_id,
                graph
            )

        @classmethod
        def generate_spawn_path(cls, end_location_id=None, distance_group_count=3):
            """
            Выбирает случайную точку из нескольких самых дальних групп
            расстояний и строит путь до целевой локации.

            Если цель не указана, используется текущая локация игрока.

            Возвращает список ID локаций или None, если нет подходящей точки.
            """
            if not is_strict_integer(distance_group_count) or distance_group_count < 1:
                raise FNaSRValueError("'distance_group_count' должен быть положительным int.")

            location_system = cls._get_location_system()

            if end_location_id is None:
                player_manager = cls._get_player_manager()
                end_location_id = player_manager.current_player.current_location.id

            end_location_id = LocationTools.normalize_id(end_location_id)

            with _LOCATION_LOCK:
                location_system.require_location(end_location_id)

                locations = location_system.locations
                graph = cls._snapshot_graph(locations)

            distances = cls.location_distances(end_location_id, graph)
            distance_groups = cls.group_by_distance(distances)

            farthest_distances = sorted(
                distance_groups.keys(),
                reverse=True
            )[:distance_group_count]

            spawn_candidates = []

            for distance in farthest_distances:
                for location_id in distance_groups[distance]:
                    if location_id != end_location_id:
                        spawn_candidates.append(location_id)

            if not spawn_candidates:
                return None

            spawn_location_id = _random.choice(spawn_candidates)

            return cls.find_path(
                spawn_location_id,
                end_location_id,
                graph
            )

        @staticmethod
        def find_path(start_id, target_id, graph):
            """BFS. Возвращает кратчайший путь по числу переходов или None."""
            if start_id not in graph or target_id not in graph:
                return None

            if start_id == target_id:
                return [start_id]

            previous = {start_id: None}
            queue = _collections.deque([start_id])

            while queue:
                current = queue.popleft()

                for next_id, _ in graph[current]:
                    # Пропускаем отсутствующие вершины и уже посещённые.
                    if next_id not in graph or next_id in previous:
                        continue

                    previous[next_id] = current

                    if next_id == target_id:
                        path = []
                        node = target_id

                        while node is not None:
                            path.append(node)
                            node = previous[node]

                        path.reverse()
                        return path

                    queue.append(next_id)

            return None

        @staticmethod
        def location_distances(start_id, graph):
            """Возвращает {location_id: расстояние от start_id}."""
            if start_id not in graph:
                return {}

            distances = {start_id: 0}
            queue = _collections.deque([start_id])

            while queue:
                current = queue.popleft()
                next_distance = distances[current] + 1

                for next_id, _ in graph[current]:
                    if next_id not in graph or next_id in distances:
                        continue

                    distances[next_id] = next_distance
                    queue.append(next_id)

            return distances

        @staticmethod
        def group_by_distance(distances):
            """Группирует ID локаций по расстоянию."""
            grouped = {}

            for location_id, distance in iter_items(distances):
                grouped.setdefault(distance, []).append(location_id)

            return grouped

        @classmethod
        def generate_nearest_element_path(cls, start_location_id, element_locations):
            """
            Строит кратчайший путь от текущей локации до ближайшего элемента.

            element_locations — список ID локаций или объектов Location,
            содержащих нужные элементы.

            Возвращает список ID локаций или None, если путь не найден.
            """
            if element_locations is None:
                return None

            start_location_id = LocationTools.normalize_id(start_location_id)

            target_ids = set(
                LocationTools.normalize_id(getattr(location, "id", location))
                for location in element_locations
            )

            if not target_ids:
                return None

            location_system = cls._get_location_system()

            with _LOCATION_LOCK:
                location_system.require_location(start_location_id)

                graph = cls._snapshot_graph(location_system.locations)

            target_ids.intersection_update(graph)

            if not target_ids:
                return None

            return cls.find_nearest_path(
                start_location_id,
                target_ids,
                graph
            )

        @staticmethod
        def find_nearest_path(start_id, target_ids, graph):
            """
            BFS. Ищет кратчайший путь до любой локации из target_ids.

            Возвращает список ID локаций или None, если путь не найден.
            """
            if start_id not in graph or not target_ids:
                return None

            if start_id in target_ids:
                return [start_id]

            previous = {start_id: None}
            queue = _collections.deque([start_id])

            while queue:
                current = queue.popleft()

                for next_id, _ in graph[current]:
                    if next_id not in graph or next_id in previous:
                        continue

                    previous[next_id] = current

                    # Нашли ближайшую целевую локацию.
                    if next_id in target_ids:
                        path = []
                        node = next_id

                        while node is not None:
                            path.append(node)
                            node = previous[node]

                        path.reverse()
                        return path

                    queue.append(next_id)

            return None

        @classmethod
        def generate_location_distances(cls, start_location_id):
            location_system = cls._get_location_system()
            start_location_id = LocationTools.normalize_id(start_location_id)

            with _LOCATION_LOCK:
                location_system.require_location(start_location_id)
                graph = cls._snapshot_graph(location_system.locations)

            return cls.location_distances(start_location_id, graph)


    class EnemyScreamer(native_object):
        __slots__ = (
            "_sprite", "_sound_screamer", "_screamer_t",
            "_camera_t", "_bg_t", "_is_screen_t", "_is_black_fade",
        )

        _CAMERA_LAYER = "master"
        _OVERLAY_LAYER = "screens"
        _SOUND_CHANNEL = "screamer"

        _FADE_NAME = "v1_black_fade_FNaSR"
        _FADE_ZORDER = 49
        _SPRITE_ZORDER = 50

        _SCREAMER_DURATION = 2
        _BLACKOUT_DURATION = 1

        def __init__(
            self,
            sprite,
            sound_screamer=None,
            screamer_t=None,
            camera_t=None,
            bg_t=None,
            is_screen_t=False,
            is_black_fade=False
        ):
            if sound_screamer is None:
                sound_screamer = resources.sounds.sfx["enemy_screamer_1"]

            if screamer_t is None:
                screamer_t = renpy.store.v1_slavya_screamer_t_FNaSR

            if camera_t is None:
                camera_t = renpy.store.v1_general_screamer_camera_t_FNaSR

            if bg_t is None:
                bg_t = renpy.store.v1_fading_t_FNaSR(0.8, 0.0, 0.85, renpy.store._warper.easein_quad)

            self._sprite = sprite
            self._sound_screamer = sound_screamer

            self._screamer_t = screamer_t
            self._camera_t = camera_t
            self._bg_t = bg_t
            self._is_screen_t = bool(is_screen_t)
            self._is_black_fade = bool(is_black_fade)

        @main_thread_only
        def __call__(self):
            image_name = "v1_animation_enemy_screamer_FNaSR"

            self._play_sound_screamer()

            try:
                self._show_effects(image_name)
                renpy.block_rollback()
                renpy.pause(self._SCREAMER_DURATION, hard=True)
            finally:
                self._hide_effects(image_name)

            self._show_blackout()

        def _show_effects(self, image_name):
            if self._is_black_fade:
                renpy.show(
                    name=self._FADE_NAME,
                    at_list=[self._bg_t()],
                    layer=self._OVERLAY_LAYER,
                    what=renpy.store.Solid("#000"),
                    zorder=self._FADE_ZORDER
                )

            renpy.show(
                name=image_name,
                at_list=[self._screamer_t],
                layer=self._OVERLAY_LAYER,
                what=self._sprite,
                zorder=self._SPRITE_ZORDER
            )

            self._set_camera([self._camera_t])

        def _hide_effects(self, image_name):
            if self._is_black_fade:
                renpy.hide(self._FADE_NAME, self._OVERLAY_LAYER)

            renpy.hide(image_name, self._OVERLAY_LAYER)

            self._set_camera([])

        def _set_camera(self, at_list):
            renpy.show_layer_at(
                at_list=at_list,
                layer=self._CAMERA_LAYER,
                reset=False,
                camera=True
            )

            if self._is_screen_t:
                renpy.show_layer_at(
                    at_list=at_list,
                    layer=self._OVERLAY_LAYER,
                    reset=False,
                    camera=True
                )

        def _show_blackout(self):
            renpy.show("black")
            renpy.block_rollback()
            renpy.pause(self._BLACKOUT_DURATION, hard=True)

        def _play_sound_screamer(self, **kwargs):
            audio.play(self._sound_screamer, self._SOUND_CHANNEL, **kwargs)

        def _stop_sound_screamer(self, **kwargs):
            audio.stop(self._SOUND_CHANNEL, **kwargs)

    class EnemySimpleScreamer(EnemyScreamer):
        @main_thread_only
        def __call__(self):
            image_name = "v1_animation_enemy_screamer_FNaSR"

            self._play_sound_screamer()

            renpy.show(
                name=image_name,
                layer=self._OVERLAY_LAYER,
                what=self._sprite,
                zorder=self._SPRITE_ZORDER
            )
            renpy.block_rollback()
            renpy.pause(self._SCREAMER_DURATION, hard=True)

            self._show_blackout()

    class EnemyRandomScreamer(EnemyScreamer):
        __slots__ = ("_screamer_list",)

        def __init__(self, screamer_list, **kwargs):
            super(EnemyRandomScreamer, self).__init__(**kwargs)
            
            check.expect_type(
                screamer_list,
                lambda value: isinstance(value, (list, tuple)),
                "screamer_list",
                "списком или кортежем"
            )
            check.expect_value(
                screamer_list,
                lambda value: len(value) >= 1,
                "screamer_list",
                "содержащим минимум один элемент"
            )

            total_chance = 0
            variants = []

            for index, data in enumerate(screamer_list):
                name = "screamer_list[{}]".format(index)

                check.expect_type(data, lambda value: isinstance(value, (list, tuple)), name, "списком или кортежем")
                check.expect_value(data, lambda value: len(value) == 2, name, "состоящим из двух элементов")

                screamer, chance = data

                check.expect_type(screamer, lambda value: isinstance(value, EnemyScreamer), name + "[0]", "объектом EnemyScreamer")
                check.expect_type(chance, is_strict_integer, name + "[1]", "целым числом")
                check.expect_value(chance, lambda value: 0 <= value <= 100, name + "[1]", "значением от 0 до 100")

                total_chance += chance
                variants.append((screamer, chance))

            check.expect_value(total_chance, lambda value: value == 100, "total_chance", "равным 100")

            self._screamer_list = tuple(variants)

        @main_thread_only
        def __call__(self):
            return self._choose_screamer()()

        def _choose_screamer(self):
            roll = renpy.random.random() * 100.0
            cumulative_chance = 0

            for screamer, chance in self._screamer_list:
                cumulative_chance += chance

                if roll < cumulative_chance:
                    return screamer

            raise FNaSRException("Не удалось выбрать случайный скример.") # Фактически недостижимо, но мало ли

    class SilentImageVariant(native_object):
        __slots__ = ("light_image", "dark_image", "chance",)

        def __init__(self, light_image, dark_image, chance=100):
            if light_image is None and dark_image is None:
                raise FNaSRValueError("Хотя бы одно изображение должно быть задано.")

            if light_image is None:
                light_image = dark_image
            elif dark_image is None:
                dark_image = light_image

            if not is_strict_integer(chance):
                raise FNaSRTypeError("Шанс должен быть целым числом, получено: {!r}".format(chance))

            if chance < 0 or chance > 100:
                raise FNaSRValueError("Шанс должен находиться в диапазоне 0–100, получено: {}".format(chance))

            self.light_image = light_image
            self.dark_image = dark_image
            self.chance = chance

        def __repr__(self):
            return "{}(light_image={}, dark_image={}, chance={})".format(type(self).__name__, self.light_image, self.dark_image, self.chance)

    class Generator(GameObject):
        _instance = None
        _initialized = False
        _lock = _threading.RLock()

        def __new__(cls):
            if cls._instance is not None:
                return cls._instance
            with cls._lock:
                if cls._instance is None:
                    cls._instance = native_object.__new__(cls)
            return cls._instance

        @classmethod
        def create_if_absent(cls):
            if cls._instance is not None:
                return
            with cls._lock:
                if cls._instance is None:
                    cycle = require_system("cycle")
                    generator = cls()
                    if not cycle.is_registered(generator):
                        cycle.register(generator)

        @classmethod
        def is_created(cls):
            with cls._lock:
                return cls._instance is not None

        @classmethod
        def disable(cls, blocker):
            with cls._lock:
                generator = cls._instance
                if generator is None:
                    return
                generator._blockers.block(blocker)
                if generator._player is not None:
                    if generator._player.has_bulb and generator._player.current_location.bulb.is_on:
                        generator._player.current_location.bulb.switch_off()
                    generator._player.get_element(PlayerElement.BULB).block("generator")
                    update_ui()

        @classmethod
        def enable(cls, blocker):
            with cls._lock:
                generator = cls._instance
                if generator is None:
                    return
                generator._blockers.unblock(blocker)
                if cls.is_enable():
                    if generator._player is not None:
                        generator._player.get_element(PlayerElement.BULB).unblock("generator")
                        update_ui()

        @classmethod
        def is_enable(cls):
            with cls._lock:
                generator = cls._instance
                if generator is None:
                    return False
                return not generator._blockers.blocked

        def __init__(self):
            if Generator._initialized:
                return
            with Generator._lock:
                if Generator._initialized:
                    return

                super(Generator, self).__init__()
                self._setattr("_tm", None)
                self._setattr("_player", None)
                self._blockers = MultiLock()
                Generator._initialized = True

        def start(self):
            self._tm = require_system("tablet")
            self._player = require_system("player").current_player

        def update(self, dt):
            self._accumulated_time += dt
            while self.interval():
                if not self._blockers.blocked:
                    for tablet in self._tm.tablets:
                        tablet.safe_discharge(2)

        def reset(self):
            super(Generator, self).reset()
            self._blockers.clear()

    class EnemyElementTrigger(native_object):
        def __init__(self, element_name, condition_fn, handler_fn):
            if not is_string(element_name):
                raise FNaSRTypeError("'element_name' должен быть строкой, получено: {}".format(type(element_name)))

            if not callable(condition_fn):
                raise FNaSRTypeError("'condition_fn' должен быть вызываемым, получено: {}".format(type(condition_fn)))

            if not callable(handler_fn):
                raise FNaSRTypeError("'handler_fn' должен быть вызываемым, получено: {}".format(type(handler_fn)))

            self._element_name = element_name
            self._condition_fn = condition_fn
            self._handler_fn = handler_fn

        @property
        def name(self):
            return self._element_name

        def condition(self, module, context, location):
            if location is None:
                return False

            return bool(self._condition_fn(module, context, location))

        def handle(self, module, context, location):
            if location is None:
                return

            result = self._handler_fn(module, context, location)
            if self.condition(module, context, location):
                raise FNaSRException("{}.handler был вызван но условие обработчика все ещё верно.".format(repr(self)))

            return result

        def __repr__(self):
            return "{}({})".format(type(self).__name__, self._element_name)


        @staticmethod
        def bulb_condition_fn(module, context, location):
            if location is None:
                return False
            if location.bulb is None:
                return False
            return location.bulb.is_on

        @staticmethod
        def bulb_handler_fn(module, context, location):
            if location is None:
                return
            if location.bulb is None:
                return
            location.bulb.switch()


        @staticmethod
        def tablet_condition_fn(module, context, location):
            if location is None:
                return False
            if location.tablet is None:
                return False
            return location.tablet.is_open

        @staticmethod
        def tablet_handler_fn(module, context, location):
            if location is None:
                return
            if location.tablet is None:
                return
            player = context.player_manager.current_player
            if player.is_open_tablet:
                player.close_tablet()


    class PathGenerateError(FNaSRException):
        def __init__(self, start_location_id, end_location_id):
            self.start_location_id = start_location_id
            self.end_location_id = end_location_id

            msg = "{}-{}".format(start_location_id, end_location_id)
            super(PathGenerateError, self).__init__(msg)
    
    def create_button(image, size_button, action, w_scale=1.25, h_scale=2.0):
        button_width = int(size_button[0] * w_scale)
        button_height = int(size_button[1] * h_scale)

        child = renpy.display.layout.Fixed(
            xsize=button_width,
            ysize=button_height
        )

        child.add(renpy.display.transform.Transform(
            image,
            xalign=0.5,
            yalign=0.5
        ))

        return renpy.display.behavior.Button(
            child=child,
            action=action,
            style="button",
            background=None,
            xsize=button_width,
            ysize=button_height,
            xpadding=0,
            ypadding=0,
            xmargin=0,
            ymargin=0
        )

init python in v1FNaSR:
    audio.register_channel("screamer", "sound", loop=False)
    audio.register_channel("signal", "sound", loop=True)


