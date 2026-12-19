# -*- coding: utf-8 -*-
# core/player/inventory.rpy
init -1 python in v1FNaSR:
    import threading as _threading
    import random as _random
    import sys as _sys

    audio.register_channel("searching", "sound", loop=True)

    class Items(native_object):
        __slots__ = ("_tag", "_name", "_use_fn", "_condition_fn",)
        def __init__(self, tag, name, use_fn, condition_fn=None):
            check.expect_type(tag, is_string, "tag", "строкой")
            check.expect_type(name, is_string, "name", "строкой")
            check.expect_type(use_fn, callable, "use_fn", "вызываемым")
            if condition_fn is not None:
                check.expect_type(condition_fn, callable, "condition_fn", "вызываемым или None")

            self._tag = tag
            self._name = name
            self._use_fn = use_fn
            self._condition_fn = condition_fn

        @property
        def tag(self):
            return self._tag

        @property
        def name(self):
            return self._name

        def use(self):
            self._use_fn()

        def use_if_condition(self):
            result, text = self.condition()
            if not result:
                return False

            self.use()
            return True

        def condition(self):
            if self._condition_fn is None:
                return True, None

            return self._condition_fn()

    class Inventory(native_object):
        __slots__ = ("_items", "_lock",)

        _created_items = dict()
        _created_items_lock = _threading.RLock()

        @classmethod
        def create_item(cls, tag, name, use_fn, condition_fn=None):
            with cls._created_items_lock:
                if tag in cls._created_items:
                    raise FNaSRException("An item with the tag '{}' already exists.".format(tag))

                item = Items(tag=tag, name=name, use_fn=use_fn, condition_fn=condition_fn)
                cls._created_items[tag] = item
                return item

        @classmethod
        def get_created_items(cls):
            with cls._created_items_lock:
                return tuple(cls._created_items.items())

        @classmethod
        def has_created_item(cls, tag):
            with cls._created_items_lock:
                return tag in cls._created_items

        @classmethod
        def get_item(cls, tag):
            with cls._created_items_lock:
                cls._item_exists(tag)
                return cls._created_items[tag]

        @classmethod
        def _item_exists(cls, tag):
            if not cls.has_created_item(tag):
                raise FNaSRKeyError("No item with the tag '{}' exists.".format(tag))

        def __init__(self):
            self._items = dict()
            self._lock = _threading.RLock()

        def add(self, tag):
            with self._lock:
                self._item_exists(tag)

                if tag not in self._items:
                    self._items[tag] = 0

                self._items[tag] += 1

        def remove(self, tag):
            with self._lock:
                self._item_exists(tag)

                if tag not in self._items:
                    return

                self._items[tag] -= 1
                if self._items[tag] <= 0:
                    del self._items[tag]

        def use(self, tag):
            with self._lock:
                self._item_exists(tag)

                if tag not in self._items:
                    raise FNaSRValueError("There is no item tagged '{}' in your inventory.".format(tag))

                self.remove(tag)
                use_fn = self.get_item(tag).use
            use_fn()

        def use_if_condition(self, tag):
            with self._lock:
                self._item_exists(tag)

                if tag not in self._items:
                    raise FNaSRValueError("There is no item tagged '{}' in your inventory.".format(tag))

                item = self.get_item(tag)
                result, _ = item.condition()

                if not result:
                    return False

                self.remove(tag)

            item.use()
            return True

        def get_items(self):
            with self._lock:
                return tuple(sorted(self._items.items()))

        def has_item(self, tag):
            with self._lock:
                return tag in self._items

        def reset(self):
            with self._lock:
                self._items.clear()

        def __iter__(self):
            with self._lock:
                return iter(tuple(self._items))

        def __len__(self):
            with self._lock:
                return len(self._items)

        def __bool__(self):
            with self._lock:
                return bool(self._items)

        __nonzero__ = __bool__

    class ItemsFns(native_object):
        @staticmethod
        def _percent_to_value(percent, min_value, max_value):
            return (max_value - min_value) * percent / 100.0

        @staticmethod
        def battery_use_fn(value):
            pm = require_system("player")
            tablet = pm.current_player.current_location.tablet
            if tablet:
                value = ItemsFns._percent_to_value(value, tablet.MIN_CHARGE, tablet.max_charge)
                tablet.safe_charge(value)

        @staticmethod
        def battery_condition_fn():
            if require_system("player").current_player.has_tablet:
                return True, None
            else:
                return False, "Требуется планшет"

    class ItemGenerator(GameObject):
        ATTEMPTS_SPAWN = 10
        SEARCH_THE_LOCATION_TIME = 5

        _items = dict()
        _debug_text = list()

        @classmethod
        def add_item(cls, item_tag, quantity=1, condition_spawn_fn=None, whitelist_spawn_location_id=None):
            if not Inventory.has_created_item(item_tag):
                raise FNaSRValueError("Предмет с тегом '{}' не существует.".format(item_tag))

            if is_strict_integer(quantity):
                check.expect_value(quantity, lambda value: value > 0, "quantity", "положительным")
            elif isinstance(quantity, (list, tuple)):
                total_chance = 0
                for i, data in enumerate(quantity):
                    check.expect_type(data, lambda value: isinstance(value, (list, tuple)), "quantity[{}]".format(i), "списком или кортежем")
                    check.expect_value(data, lambda value: len(value) == 2, "quantity[{}]".format(i), "ровно с двумя значениями - количеством и шансом")
                    check.expect_type(data[0], is_strict_integer, "quantity[{}][0]".format(i), "целым числом")
                    check.expect_value(data[0], lambda value: value >= 0, "quantity[{}][0]".format(i), "не меньше нуля")
                    check.expect_type(data[1], is_strict_integer, "quantity[{}][1]".format(i), "целым числом")
                    check.expect_value(data[1], lambda value: value > 0, "quantity[{}][1]".format(i), "положительным")
                    total_chance += data[1]
                if total_chance != 100:
                    raise FNaSRValueError("Сумма всех шансов в 'quantity' должна быть 100, вышло: {}".format(total_chance))
            else:
                check.expect_type(quantity, lambda value: False, "quantity", "целым числом, списком или кортежем")

            if condition_spawn_fn is not None:
                check.expect_type(condition_spawn_fn, callable, "condition_spawn_fn", "вызываемым")
            else:
                condition_spawn_fn = cls._condition_plug

            if whitelist_spawn_location_id is not None:
                check.expect_type(whitelist_spawn_location_id, lambda value: isinstance(value, (list, tuple, set)), "whitelist_spawn_location_id", "списком, кортежем или множеством")
                whitelist_spawn_location_id = tuple(
                    LocationTools.normalize_id(l_id)
                    for l_id in whitelist_spawn_location_id
                )

            cls._items[item_tag] = (quantity, condition_spawn_fn, whitelist_spawn_location_id,)

        @classmethod
        def has_been_added(cls, item_tag):
            return item_tag in cls._items

        @classmethod
        def pop_items(cls, item_tag):
            if not cls.has_been_added(item_tag):
                return False
            del cls._items[item_tag]
            return True

        @staticmethod
        def _condition_plug(location_id):
            return True

        def __init__(self):
            super(ItemGenerator, self).__init__()

            self._setattr("_timers", dict())
            self._setattr("_player", None)
            self._setattr("_enemy_manager", None)

        def start(self):
            self._player = require_system("player").current_player
            self._enemy_manager = require_system("enemy")

            ts = require_system("time")
            lm = require_system("location")
            if not lm.locations:
                return

            locations = tuple(lm.locations.values())
            spawn_item_location = dict()

            for item_tag, data in iter_items(dict(self._items)):
                quantity_data, condition_spawn_fn, whitelist = data
                if is_strict_integer(quantity_data):
                    quantity = quantity_data
                else:
                    quantity = self._get_quantity(quantity_data)

                if whitelist is not None:
                    locations_whitelist = [location for location in locations if location.id in whitelist]
                else:
                    locations_whitelist = locations

                if not locations_whitelist and quantity:
                    raise FNaSRValueError("No available locations were found for the item '{}'.".format(item_tag))

                for i in range(quantity):
                    for _ in range(self.ATTEMPTS_SPAWN):
                        location = _random.choice(locations_whitelist)
                        if not condition_spawn_fn(location.id):
                            continue

                        items = spawn_item_location.setdefault(location.id, dict())
                        items[item_tag] = items.get(item_tag, 0) + 1
                        break

            for location in locations:
                action_tag = "spawn_item_in_{}".format(location.id)
                items = spawn_item_location.pop(location.id, dict())
                if items:
                    self._debug_text.append("{}: {}".format(location.id, ["{}({})".format(t, q) for t, q in iter_items(items)]))

                timer = Timer(lambda location_id=location.id, items=items: self._end_timer(location_id, items), self.SEARCH_THE_LOCATION_TIME)
                timer.pause()
                ts.add_timer(timer)
                self._timers[location.id] = timer

                location.action_list.add(ActionLocation(action_tag, "Обыскать локацию", self._search_the_location, self._condition_action_fn))

        def update(self, dt):
            if self._player_is_attack():
                self._reset_time_all_timers()

        def reset(self):
            type(self)._debug_text = list()
            self._reset_time_all_timers()
            for location in require_system("location"):
                location.action_list.discard("spawn_item_in_{}".format(location.id))
            super(ItemGenerator, self).reset()

        def _search_the_location(self, location_id):
            timer = self._timers.get(location_id)
            if timer is None or not timer.is_paused:
                return

            self._player.close_action()
            timer.resume()
            self._block_all_elements()
            self._show_progress(timer)

        def _end_timer(self, location_id, items):
            self._collect_items_at_location(items)
            lm = require_system("location")
            lm.require_location(location_id).action_list.pop("spawn_item_in_{}".format(location_id))

            self._hide_progress()
            self._unblock_all_elements()

        def _collect_items_at_location(self, items):
            player = self._player
            for tag, quantity in iter_items(items):
                for _ in range(quantity):
                    player.inventory.add(tag)

            self._show_found_items(items)

        def _player_is_attack(self):
            player = self._player
            if player.under_attack:
                return True

            if self._player.current_location is None:
                return False

            for enemy in self._enemy_manager.iter_current_group:
                if not enemy.enabled or enemy.current_location is None or enemy.is_invisible:
                    continue
                if enemy.current_location.id == self._player.current_location.id:
                    return True

            return False

        def _reset_time_all_timers(self):
            was_searching = False

            for timer in iter_values(self._timers):
                if timer.is_worked:
                    continue

                if not timer.is_paused:
                    was_searching = True

                timer.pause()
                timer.reset_time()

            if was_searching:
                self._hide_progress()
                self._unblock_all_elements()

        def _condition_action_fn(self, location_id):
            if self._player_is_attack():
                return False, "Нельзя обыскать локацию когда вы\nнаходитесь под атакой или вместе с противником"
            return True, None

        def _block_all_elements(self):
            player = self._player
            for el in PlayerElement.get_elements():
                player.get_element(el).block(self)

        def _unblock_all_elements(self):
            player = self._player
            for el in PlayerElement.get_elements():
                player.get_element(el).unblock(self)

        @classmethod
        def get_debug_text(cls):
            return "\n".join(cls._debug_text)

        @staticmethod
        def _show_found_items(items):
            if not items:
                text = TextSegment(
                    "Ничего не найдено",
                    pause=4,
                    decay_time=0.2,
                    appearance_time=0.5,
                    lifetime=5,
                    align=(0.5, 0.5)
                )
            else:
                text = TextSegment(
                    "Найдено:\n{}".format("\n".join(
                        "({}){}".format(quantity, Inventory.get_item(tag).name)
                        for tag, quantity in iter_items(items)
                    )),
                    pause=4,
                    decay_time=0.2,
                    appearance_time=0.5,
                    lifetime=5,
                    align=(0.5, 0.5)
                )

            main_executor.submit(BlockText(text).start)

        @staticmethod
        def _get_quantity(quantity_data):
            roll = _random.random() * 100.0
            cumulative_chance = 0

            for quantity, chance in quantity_data:
                cumulative_chance += chance

                if roll < cumulative_chance:
                    return quantity

            return 0

        @staticmethod
        def _show_progress(timer):
            main_executor.submit(
                audio.play,
                resources.sounds.sfx["searching"],
                "searching"
            )

            main_executor.submit(
                renpy.display.behavior.run,
                renpy.store.Show("V1ProgressBarFNaSR", current_value_fn=lambda timer=timer: timer.progress, transition=renpy.store.dspr)
            )

        @staticmethod
        def _hide_progress():
            main_executor.submit(audio.stop, "searching")

            main_executor.submit(
                renpy.display.behavior.run,
                renpy.store.Hide("V1ProgressBarFNaSR", transition=renpy.store.dspr)
            )

    Inventory.create_item("small_battery_1", "Маленькая батарейка(+10%)", lambda: ItemsFns.battery_use_fn(10), ItemsFns.battery_condition_fn)
    Inventory.create_item("standard_battery_1", "Средняя батарейка(+20%)", lambda: ItemsFns.battery_use_fn(20), ItemsFns.battery_condition_fn)
    Inventory.create_item("large_battery_1", "Большая батарейка(+30%)", lambda: ItemsFns.battery_use_fn(30), ItemsFns.battery_condition_fn)

    ItemGenerator.add_item(item_tag="small_battery_1", quantity=((0, 10,), (1, 40,), (2, 30,), (3, 20,),), whitelist_spawn_location_id=(-1, -3, -4, -5, -8, -9,))
    ItemGenerator.add_item(item_tag="standard_battery_1", quantity=((0, 40,), (1, 30,), (2, 20,), (3, 10,),), whitelist_spawn_location_id=(-1, -3, -4, -5, -8, -9,))
    ItemGenerator.add_item(item_tag="large_battery_1", quantity=((0, 60,), (1, 20,), (2, 15,), (3, 5,),), whitelist_spawn_location_id=(-1, -3, -4, -5, -8, -9,))

    require_system("cycle").register(ItemGenerator())


init python in v1FNaSR:
    debug.add_element(
        DebugSection(
            DebugText(lambda context: "Предметов: {}".format(len(Inventory.get_created_items())), style="v1_text_16_style_FNaSR"),
            *(
                DebugButton(
                    lambda context, item=item: "tag: {}\nname: {}\ncan be used: {}".format(item.tag, item.name, item.condition()[0]),
                    lambda context, item=item: item.use_if_condition()
                )
                for tag, item in Inventory.get_created_items()
            ),
            order=2
        ),
        group="Player"
    )
    debug.add_element(
        DebugFold(
            "Спавн предметов",
            DebugText(lambda context: ItemGenerator.get_debug_text()),
            order=3
        ),
        group="Player"
    )
