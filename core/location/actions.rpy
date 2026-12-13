# -*- coding: utf-8 -*-
# core/location/actions.rpy
init -1 python in v1FNaSR:
    import threading as _threading
    import weakref as _weakref

    class ConditionsAction(FNaSRException):
        def __init__(self, condition):
            self.condition = condition
            super(ConditionsAction, self).__init__("The conditions for performing this action have not been met: {}".format(condition))

    class ActionLocation(native_object):
        __slots__ = ("_tag", "_name", "_fn", "_condition_fn", "__weakref__",)

        _tags = _weakref.WeakValueDictionary()
        _tags_lock = _threading.RLock()

        @classmethod
        def _register(cls, action):
            tag = action.tag
            with cls._tags_lock:
                if tag in cls._tags:
                    raise FNaSRException("An action with the tag '{}' has already been created.".format(tag))
                cls._tags[tag] = action

        def __init__(self, tag, name, fn, condition_fn=None):
            check.expect_type(tag, is_string, "tag", "строкой")
            check.expect_type(name, is_string, "name", "строкой")
            check.expect_type(fn, callable, "fn", "вызываемым")
            if condition_fn is not None:
                check.expect_type(condition_fn, callable, "condition_fn", "вызываемым или None")

            self._tag = tag
            self._name = name
            self._fn = fn
            self._condition_fn = condition_fn

            self._register(self)

        @property
        def tag(self):
            return self._tag

        @property
        def name(self):
            return self._name

        def call(self, location_id):
            self._check_condition(location_id)
            self._fn(location_id)

        def safe_call(self, location_id):
            try:
                self.call(location_id)
            except ConditionsAction as e:
                return e.condition
            except Exception:
                log.error("ActionLocation | {}".format(self._tag))

        def condition(self, location_id):
            try:
                self._check_condition(location_id)
                return True, None
            except ConditionsAction as e:
                return False, e.condition

        def _check_condition(self, location_id):
            if self._condition_fn is None:
                return

            result, text = self._condition_fn(location_id)
            if result:
                return

            raise ConditionsAction(text)

    class ActionList(native_object):
        __slots__ = ("_actions", "_action_by_tag", "_location_id", "__weakref__",)

        def __init__(self, actions=None):
            self._actions = list()
            self._action_by_tag = dict()
            self._location_id = None

            if isinstance(actions, ActionList):
                self._actions = list(actions._actions)
                self._action_by_tag = dict(actions._action_by_tag)
                self._location_id = actions._location_id
            elif actions is not None:
                check.expect_type(actions, lambda value: isinstance(value, (list, tuple)), "actions", "списком, кортежем или 'ActionList'")
                for action in actions:
                    self.add(action)

        def set_location_id(self, location_id):
            if self._location_id is not None:
                raise FNaSRRuntimeError("Location ID is already set.")
            self._location_id = LocationTools.normalize_id(location_id)

        def add(self, action):
            if not isinstance(action, ActionLocation):
                raise FNaSRTypeError("'action' must be an ActionLocation")

            tag = action.tag

            if tag in self._action_by_tag:
                raise FNaSRValueError("An action with the tag '{}' has already been added.".format(tag))

            self._actions.append(action)
            self._action_by_tag[tag] = action

        def pop(self, tag):
            if tag not in self._action_by_tag:
                raise FNaSRKeyError("No actions were found with the tag '{}'.".format(tag))

            action = self._action_by_tag.pop(tag)
            self._actions.remove(action)

            return action

        def remove(self, tag):
            self.pop(tag)

        def has_action(self, tag):
            return tag in self._action_by_tag

        def call_action(self, tag):
            action = self._action_by_tag.get(tag)
            if action is None:
                raise FNaSRKeyError("No actions were found with the tag '{}'.".format(tag))

            action.call(self._location_id)

        def safe_call_action(self, tag):
            action = self._action_by_tag.get(tag)
            if action is None:
                raise FNaSRKeyError("No actions were found with the tag '{}'.".format(tag))

            return action.safe_call(self._location_id)

        def get_actions(self):
            return tuple(self._actions)

        def get_actions_tags(self):
            return tuple(self._action_by_tag.keys())

        def reset(self):
            del self._actions[:]
            self._action_by_tag.clear()

    class ActionTimer(native_object):
        """
        Нужен для выполнения действия которое занимает какое то время и может быть прервано в любую секунду.
        Вообще этот класс не обязательно для действий на локация.
        """

        __slots__ = (
            "_fn", "_start_fn", "_stop_fn", "_time", "_location_id",
            "_reusable", "_current_time", "_stop_event", "_error", "_completed",
        )

        def __init__(self, fn, time, location_id, start_fn=None, stop_fn=None, reusable=False):
            location_id = LocationTools.normalize_id(location_id)
            check.expect_type(fn, callable, "fn", "вызываемым")
            check.expect_type(time, is_number, "time", "числом")
            check.expect_value(time, lambda value: value >= 0.1, "time", "не меньше 0.1")
            if start_fn is not None:
                check.expect_type(start_fn, callable, "start_fn", "вызываемым или None")
            if stop_fn is not None:
                check.expect_type(stop_fn, callable, "stop_fn", "вызываемым или None")

            self._fn = fn
            self._start_fn = start_fn
            self._stop_fn = stop_fn
            self._time = float(time)
            self._location_id = location_id
            self._reusable = bool(reusable)
            self._current_time = 0.0
            self._stop_event = _threading.Event()
            self._stop_event.set()
            self._error = None
            self._completed = False

        @property
        def is_active(self):
            return not self._stop_event.is_set() and self._error is None

        @property
        def is_completed(self):
            return self._completed

        @property
        def location_id(self):
            return self._location_id

        @property
        def reusable(self):
            return self._reusable

        @property
        def error(self):
            return self._error

        def update(self, dt):
            if self._stop_event.is_set():
                return

            self._current_time += dt
            if self._current_time >= self._time:
                self._stop_event.set()
                self._completed = True
                self._fn(self._location_id)

        def start(self):
            if self._error is not None or not self._stop_event.is_set():
                return False

            if self._completed:
                if not self._reusable:
                    return False

                self._current_time = 0.0
                self._completed = False

            self._stop_event.clear()

            try:
                if self._start_fn is not None:
                    self._start_fn(self._location_id)
            except Exception as e:
                self.set_error(e)
                raise

            return True

        def stop(self):
            if self._error is not None or self._stop_event.is_set():
                return False

            self._stop_event.set()

            try:
                if self._stop_fn is not None:
                    self._stop_fn(self._location_id)
            except Exception as e:
                self.set_error(e)
                raise

            return True

        def reset(self):
            try:
                self.stop()
            except Exception as e:
                self.set_error(e)

            self._current_time = 0.0
            self._completed = False

        def set_error(self, msg):
            self._error = str(msg)
            self._stop_event.set()

        def clear_error(self):
            self._error = None

        def __repr__(self):
            return "ActionTimer(time={}, location_id={}, reusable={})".format(self._time, self._location_id, self._reusable)

    class GlobalActions(native_object):
        _actions = dict()
        _lock = _threading.RLock()

        @classmethod
        def create_action(cls, tag, text, start_fn, condition_fn=None, visible_fn=None):
            check.expect_type(tag, is_string, "tag", "строкой")
            check.expect_type(text, is_string, "text", "строкой")
            check.expect_type(start_fn, callable, "start_fn", "вызываемым")
            if condition_fn is not None:
                check.expect_type(condition_fn, callable, "condition_fn", "вызываемым или None")
            if visible_fn is not None:
                check.expect_type(visible_fn, callable, "visible_fn", "вызываемым или None")

            with cls._lock:
                if tag in cls._actions:
                    raise FNaSRValueError("An action with the tag '{}' already exists.".format(tag))

                cls._actions[tag] = (text, start_fn, condition_fn, visible_fn,)

        @classmethod
        def delete_action(cls, tag):
            with cls._lock:
                cls._action_exists(tag)
                del cls._actions[tag]

        @classmethod
        def start(cls, tag):
            cls.get_action_data(tag)[1]()

        @classmethod
        def start_if_condition(cls, tag):
            data = cls.get_action_data(tag)
            if data[2] is not None:
                result, text = data[2]()
                if not result:
                    return False

            data[1]()
            return True

        @classmethod
        def condition(cls, tag):
            data = cls.get_action_data(tag)
            if data[2] is None:
                return True, None

            return data[2]()

        @classmethod
        def visible(cls, tag):
            data = cls.get_action_data(tag)
            return data[3] is None or data[3]()

        @classmethod
        def has_action(cls, tag):
            with cls._lock:
                return tag in cls._actions

        @classmethod
        def get_action_data(cls, tag):
            with cls._lock:
                cls._action_exists(tag)
                return cls._actions[tag]

        @classmethod
        def get_action_items(cls):
            with cls._lock:
                return tuple(sorted(cls._actions.items()))

        @classmethod
        def get_visible_action_items(cls):
            visible_actions = list()
            for tag, data in cls.get_action_items():
                if cls.visible(tag):
                    visible_actions.append((tag, data,))
                    
            return tuple(visible_actions)

        @classmethod
        def _action_exists(cls, tag):
            if not cls.has_action(tag):
                raise FNaSRValueError("There is no action with the tag '{}'.".format(tag))

    class GlobalActionsFns(native_object):
        @staticmethod
        def start(item_tag):
            require_system("player").current_player.inventory.use_if_condition(item_tag)

        @staticmethod
        def condition(item_tag):
            player = require_system("player").current_player
            if not player.inventory.has_item(item_tag):
                return False, "Предмет не найден в инвентаре"

            return Inventory.get_item(item_tag).condition()

        @staticmethod
        def visible(item_tag):
            player = require_system("player").current_player
            return player.has_tablet and player.inventory.has_item(item_tag)

    class HandlersActionTimers(GameObject):
        _instance = None
        _initialized = False
        _lock = _threading.RLock()

        def __new__(cls):
            with cls._lock:
                if cls._instance is None:
                    cls._instance = native_object.__new__(cls)
                return cls._instance

        def __init__(self):
            with self._lock:
                if HandlersActionTimers._initialized:
                    return

                self._setattr("_timers", list())
                self._setattr("_added", list())
                self._setattr("_removed", list())

                HandlersActionTimers._initialized = True

        def add(self, action_timer):
            check.expect_type(action_timer, lambda value: isinstance(value, ActionTimer), "action_timer", "'ActionTimer'")

            with self._lock:
                if action_timer in self._timers or action_timer in self._added:
                    raise FNaSRValueError("ActionTimer is already registered.")

                self._added.append(action_timer)

        def remove(self, action_timer):
            check.expect_type(action_timer, lambda value: isinstance(value, ActionTimer), "action_timer", "'ActionTimer'")

            with self._lock:
                if action_timer not in self._timers and action_timer not in self._added:
                    raise FNaSRValueError("ActionTimer is not registered.")

                if action_timer not in self._removed:
                    self._removed.append(action_timer)

        def start(self):
            require_system("player").current_player.inventory.add("small_battery_1")

        def update(self, dt):
            with self._lock:
                for timer in self._added:
                    try:
                        self._timers.append(timer)
                    except Exception as e:
                        timer.set_error(e)

                for timer in self._removed:
                    try:
                        self._timers.remove(timer)
                    except Exception as e:
                        timer.set_error(e)

                del self._added[:]
                del self._removed[:]

                timers = tuple(self._timers)

            for timer in timers:
                if timer.error is not None or (timer.is_completed and not timer.reusable):
                    with self._lock:
                        if timer not in self._removed:
                            self._removed.append(timer)

                if not timer.is_active:
                    continue

                try:
                    timer.update(dt)
                except Exception as e:
                    log.error("ActionTimers | {}".format(timer.location_id))
                    timer.set_error(e)

    require_system("cycle").register(HandlersActionTimers())

    GlobalActions.create_action(
        "charge_tablet_large_battery_1",
        "Зарядить планшет большой батареей",
        lambda: GlobalActionsFns.start("large_battery_1"),
        lambda: GlobalActionsFns.condition("large_battery_1"),
        lambda: GlobalActionsFns.visible("large_battery_1"),
    )

    GlobalActions.create_action(
        "charge_tablet_standard_battery_1",
        "Зарядить планшет средней батареей",
        lambda: GlobalActionsFns.start("standard_battery_1"),
        lambda: GlobalActionsFns.condition("standard_battery_1"),
        lambda: GlobalActionsFns.visible("standard_battery_1"),
    )
    
    GlobalActions.create_action(
        "charge_tablet_small_battery_1",
        "Зарядить планшет маленькой батареей",
        lambda: GlobalActionsFns.start("small_battery_1"),
        lambda: GlobalActionsFns.condition("small_battery_1"),
        lambda: GlobalActionsFns.visible("small_battery_1"),
    )
