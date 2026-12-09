# -*- coding: utf-8 -*-
# core/player/inventory.rpy
init -1 python in v1FNaSR:
    import threading as _threading

    class Items(native_object):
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

        def condition(self):
            return self._condition_fn

    class Inventory(native_object):
        __slots__ = ("_items",)

        _created_items = dict()
        _created_items_lock = _threading.RLock()

        @classmethod
        def create_item(cls, tag, name):
            check.expect_type(tag, is_string, "tag", "строкой")
            check.expect_type(name, is_string, "name", "строкой")

            with cls._created_items_lock:
                if tag in cls._created_items:
                    raise FNaSRException("An item with the tag '{}' already exists.".format(tag))

                cls._created_items[tag] = name

        @classmethod
        def get_created_items(cls):
            with cls._created_items_lock:
                return tuple(cls._created_items.items())

        @classmethod
        def has_created_items(cls, tag):
            with cls._created_items_lock:
                return tag in cls._created_items

        @classmethod
        def get_name_item(cls, tag):
            with cls._created_items_lock:
                cls._item_exists(tag)
                return cls._created_items[tag]

        @classmethod
        def _item_exists(cls, tag):
            if not cls.has_created_items(tag):
                raise FNaSRKeyError("No item with the tag '{}' exists.".format(tag))

        def __init__(self):
            self._items = set()

        def add(self, tag):
            self._item_exists(tag)
            self._items.add(tag)

        def remove(self, tag):
            self._item_exists(tag)
            self._items.discard(tag)

        def get_items(self):
            return tuple(self._items)

        def has_item(self, tag):
            return tag in self._items

        def reset(self):
            self._items.clear()

        def __iter__(self):
            return iter(tuple(self._items))

        def __len__(self):
            return len(self._items)

        def __bool__(self):
            return bool(self._items)

        __nonzero__ = __bool__


    Inventory.create_item("large_battery_1", "Большая батарейка(+70)")
    Inventory.create_item("standard_battery_1", "Средняя батарейка(+50)")
    Inventory.create_item("small_battery_1", "Маленькая батарейка(+30)")
