# -*- coding: utf-8 -*-
# core/player/inventory.rpy
init -1 python in v1FNaSR:
    import threading as _threading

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
                return tuple(self._items.items())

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
                renpy.log("value: {}".format(value))
                tablet.safe_charge(value)

        @staticmethod
        def battery_condition_fn():
            if require_system("player").current_player.has_tablet:
                return True, None
            else:
                return False, "Требуется планшет"


    Inventory.create_item("small_battery_1", "Маленькая батарейка(+10%)", lambda: ItemsFns.battery_use_fn(10), ItemsFns.battery_condition_fn)
    Inventory.create_item("standard_battery_1", "Средняя батарейка(+20%)", lambda: ItemsFns.battery_use_fn(20), ItemsFns.battery_condition_fn)
    Inventory.create_item("large_battery_1", "Большая батарейка(+30%)", lambda: ItemsFns.battery_use_fn(30), ItemsFns.battery_condition_fn)
