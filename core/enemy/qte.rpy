# -*- coding: utf-8 -*-
# core/enemy/qte.rpy
init -3 python in v1FNaSR:
    import threading as _threading
    import pygame_sdl2 as _pygame_sdl2

    # Длительность одного полупериода пульсации подсказки, сек.
    QTE_PULSE_TIME = 0.8

    QTE_KEYS = tuple((
        # "up", "down", "left", "right", "enter", "escape",
        "q", "w", "e", "r", "t", "y", "u", "i", "o", "p",
        "a", "s", "d", "f", "g", "h", "j", "k", "l",
        "z", "x", "c", "v", "b", "n", "m",
    ))

    # Алиасы часто используемых названий клавиш -> суффикс pygame-константы K_*
    _QTE_KEY_ALIASES = {
        "ENTER": "RETURN",
        "CTRL": "LCTRL",
        "SHIFT": "LSHIFT",
        "ALT": "LALT",
    }

    # Читаемые названия для отображения игроку
    _QTE_KEY_NAMES = {
        "K_SPACE": "ПРОБЕЛ",
        "K_RETURN": "ENTER",
        "K_KP_ENTER": "ENTER",
        "K_TAB": "TAB",
        "K_LSHIFT": "SHIFT",
        "K_RSHIFT": "SHIFT",
        "K_LCTRL": "CTRL",
        "K_RCTRL": "CTRL",
        "K_LALT": "ALT",
        "K_RALT": "ALT",
        "K_UP": "↑",
        "K_DOWN": "↓",
        "K_LEFT": "←",
        "K_RIGHT": "→",
    }

    def _qte_keysym_exists(keysym):
        for source in (getattr(_pygame_sdl2, "constants", None), _pygame_sdl2):
            if source is not None and getattr(source, keysym, None) is not None:
                return True
        return False

    class FNaSRQTEBusyError(FNaSRRuntimeError):
        pass

    class EnemyQTEView(renpy.Displayable):
        """
        Displayable of a single QTE prompt.

        It only draws the current step of its module and routes key events to it.
        All state lives in the module; the view has no logic of its own.
        Must be created and used in the main thread only.
        """

        def __init__(self, module, **properties):
            super(EnemyQTEView, self).__init__(**properties)
            self._module = module
            # Кэш потомков по (подпись, на_паузе): новые объекты на каждый кадр не создаются
            self._children = dict()

        def _get_child(self, label, paused):
            cache_key = (label, paused)
            child = self._children.get(cache_key)
            if child is None:
                store = renpy.store
                text = store.Text(label, style="v1_text_24_style_FNaSR")
                child = store.v1_qte_key_pressure_FNaSR(store.v1_qte_pulse_FNaSR(text))
                if paused:
                    child = store.Transform(child, alpha=0.35)
                self._children[cache_key] = child
            return child

        def render(self, width, height, st, at):
            renpy.redraw(self, self._module.REDRAW_INTERVAL)

            state = self._module._get_view_state()
            if state is None:
                return renpy.Render(0, 0)

            child_render = renpy.render(self._get_child(*state), width, height, st, at)
            w, h = child_render.get_size()
            rv = renpy.Render(w, h)
            rv.blit(child_render, (0, 0))
            return rv

        def event(self, ev, x, y, st):
            if self._module._handle_event(ev):
                renpy.redraw(self, 0)
                raise renpy.display.core.IgnoreEvent()
            return None

        def visit(self):
            return list(self._children.values())

    class EnemyQTEModule(EnemyModule):
        """
        Enemy module that runs quick time events (QTE) for its enemy.

        A QTE is a chain of steps; each step is a key and a time limit in seconds.
        The chain succeeds when every key is pressed in time, and fails on the first timeout.
        Callbacks receive the enemy context and are always called from the game cycle
        thread inside update(), never under a lock and never from the input handler.

        Thread model:
            * state is guarded by self._lock (cycle thread, main thread);
            * time advances only in update(context, dt) using the dt of the game cycle;
            * key events are handled in the main thread and only change the state;
            * UI is touched only in the main thread through main_executor.
        """
        __slots__ = (
            "_lock", "_key", "_cycle", "_align", "_root",
            "_phase", "_steps", "_step_index", "_remaining", "_succeeded",
            "_on_success", "_on_fail",
        )

        KEY = "v1_enemy_qte_module_%s"
        LAYER = "screens"

        PHASE_IDLE = "idle"          # QTE нет
        PHASE_ACTIVE = "active"      # QTE идёт, таймер тикает в update()
        PHASE_RESOLVED = "resolved"  # результат известен, ждёт применения в update()

        REDRAW_INTERVAL = 1.0 / 30.0
        # Верхняя граница шага времени: подвисание потока цикла не должно мгновенно провалить QTE
        MAX_UPDATE_DT = 0.25
        MAX_TIME_LIMIT = 3600.0

        @staticmethod
        def normalize_key(key):
            """
            Convert a key name to a pygame key symbol.

            Examples: 'space' -> 'K_SPACE', 'a' -> 'K_a', 'K_RETURN' -> 'K_RETURN', 'enter' -> 'K_RETURN'.
            Raises FNaSRValueError if the key does not exist.
            """
            if not is_string(key):
                raise FNaSRTypeError("'key' must be a string, got: {}".format(type(key)))

            name = key.strip()
            if name.upper().startswith("K_"):
                name = name[2:]
            if not name:
                raise FNaSRValueError("'key' must not be empty.")

            if len(name) == 1:
                keysym = "K_" + name.lower()
            else:
                upper = name.upper()
                keysym = "K_" + _QTE_KEY_ALIASES.get(upper, upper)

            if not _qte_keysym_exists(keysym):
                raise FNaSRValueError("Unknown key {!r} (resolved to {!r}).".format(key, keysym))
            return keysym

        @staticmethod
        def display_key_name(keysym):
            """
            Convert a key symbol to a readable label for the player.

            Examples: 'K_SPACE' -> 'ПРОБЕЛ', 'K_a' -> 'A', 'K_KP1' -> 'KP1'.
            """
            name = _QTE_KEY_NAMES.get(keysym)
            if name is not None:
                return name
            if keysym.startswith("K_"):
                return keysym[2:].upper()
            return keysym.upper()

        def __init__(self, align=(0.5, 0.5)):
            super(EnemyQTEModule, self).__init__()

            if not isinstance(align, (list, tuple)) or len(align) != 2 or not all(is_number(v) for v in align):
                raise FNaSRTypeError("'align' must be a pair of numbers, got: {!r}".format(align))

            self._lock = _threading.RLock()
            self._key = None
            self._cycle = None
            self._align = (float(align[0]), float(align[1]))
            self._root = None

            self._setattr("_phase", self.PHASE_IDLE)
            self._setattr("_steps", tuple())
            self._setattr("_step_index", 0)
            self._setattr("_remaining", 0.0)
            self._setattr("_succeeded", None)
            self._setattr("_on_success", None)
            self._setattr("_on_fail", None)

        @property
        def is_active(self):
            with self._lock:
                return self._phase == self.PHASE_ACTIVE

        @property
        def is_busy(self):
            with self._lock:
                return self._phase != self.PHASE_IDLE

        @property
        def remaining(self):
            with self._lock:
                return self._remaining

        @property
        def paused(self):
            with self._lock:
                return self._is_paused_locked()

        def run_qte(self, key, time_limit, on_success=None, on_fail=None):
            """
            Start a single-key QTE.

            Callbacks are called as callback(context) from the game cycle thread.
            Raises FNaSRQTEBusyError if this module already runs a QTE.
            """
            self.run_chain(((key, time_limit),), on_success, on_fail)

        def run_chain(self, steps, on_success=None, on_fail=None):
            """
            Start a chain of QTE steps: [(key, time_limit), ...].

            on_success is called after the last step, on_fail after the first timeout.
            Raises FNaSRQTEBusyError if this module already runs a QTE.
            """
            steps = self._normalize_steps(steps)

            for name, callback in (("on_success", on_success), ("on_fail", on_fail)):
                if callback is not None and not callable(callback):
                    raise FNaSRTypeError("'{}' must be callable or None, got: {}".format(name, type(callback)))

            if self._key is None:
                raise FNaSRRuntimeError("The module is not attached to an enemy.")
            if not is_initialized():
                raise FNaSRRuntimeError("FNaSR is not initialized, the QTE cannot be shown.")

            with self._lock:
                if self.error is not None:
                    raise FNaSRRuntimeError("The module is in an error state and cannot run a QTE.")
                if self._phase != self.PHASE_IDLE:
                    raise FNaSRQTEBusyError("This module is already running a QTE.")

                self._phase = self.PHASE_ACTIVE
                self._steps = steps
                self._step_index = 0
                self._remaining = steps[0][1]
                self._succeeded = None
                self._on_success = on_success
                self._on_fail = on_fail

            try:
                self._schedule_ui()
            except Exception:
                with self._lock:
                    self._clear_run_locked()
                raise

        def cancel(self):
            """
            Cancel the current QTE without calling any callback.

            Also discards a result that is already decided but not yet delivered.
            Returns True if there was something to cancel.
            """
            with self._lock:
                was_busy = self._phase != self.PHASE_IDLE
                self._clear_run_locked()

            if was_busy:
                self._schedule_ui()
            return was_busy


        def on_include(self, enemy):
            self._key = self.KEY % enemy.tag
            self._cycle = require_system("cycle")

            context = enemy.context
            if context.get("cycle") is None:
                context.remember("cycle", self._cycle)

        def update(self, context, dt):
            if context.get("is_player_dead"):
                return

            if self._cycle.is_frozen:
                return

            callback = None

            with self._lock:
                if self._phase == self.PHASE_ACTIVE:
                    self._remaining -= min(max(float(dt), 0.0), self.MAX_UPDATE_DT)

                    if self._remaining <= 0.0:
                        self._remaining = 0.0
                        self._finish_locked(False)
                        schedule_ui = True
                    else:
                        schedule_ui = False
                else:
                    schedule_ui = False

                if self._phase == self.PHASE_RESOLVED:
                    callback = self._on_success if self._succeeded else self._on_fail
                    self._clear_run_locked()

            if schedule_ui:
                self._schedule_ui()

            if callback is not None:
                callback(context)

        def reset(self, context):
            with self._lock:
                super(EnemyQTEModule, self).reset(context)
            self._schedule_ui()

        def set_error(self, text=None):
            super(EnemyQTEModule, self).set_error(text)

            with self._lock:
                self._clear_run_locked()

            try:
                self._schedule_ui()
            except Exception:
                log.error("QTE | failed to schedule UI cleanup after module error")

        def freeze(self):
            with self._lock:
                super(EnemyQTEModule, self).freeze()

        def unfreeze(self):
            with self._lock:
                super(EnemyQTEModule, self).unfreeze()

        def get_debug_list_texts(self, enemy_context):
            with self._lock:
                return [
                    "qte phase: {}".format(self._phase),
                    "qte step: {}/{}".format(self._step_index + 1 if self._steps else 0, len(self._steps)),
                    "qte remaining: {:.2f}".format(self._remaining),
                    "qte paused: {}".format(self._is_paused_locked()),
                ]


        @classmethod
        def _normalize_steps(cls, steps):
            if not isinstance(steps, (list, tuple)) or not steps:
                raise FNaSRValueError("'steps' must be a non-empty list or tuple.")

            reserved = tuple(renpy.config.keymap.get("game_menu", ()))
            result = []

            for index, step in enumerate(steps):
                if not isinstance(step, (list, tuple)) or len(step) != 2:
                    raise FNaSRValueError("steps[{}] must be a (key, time_limit) pair.".format(index))

                key, time_limit = step
                keysym = cls.normalize_key(key)

                if keysym in reserved:
                    raise FNaSRValueError("steps[{}]: key {!r} is reserved by the game menu.".format(index, key))
                if not is_number(time_limit):
                    raise FNaSRTypeError("steps[{}]: 'time_limit' must be a number, got: {}".format(index, type(time_limit)))

                time_limit = float(time_limit)
                # Сравнение в таком виде отсекает и NaN
                if not (0.0 < time_limit <= cls.MAX_TIME_LIMIT):
                    raise FNaSRValueError("steps[{}]: 'time_limit' must be in (0, {}], got: {}".format(index, cls.MAX_TIME_LIMIT, time_limit))

                result.append((keysym, time_limit, cls.display_key_name(keysym)))

            return tuple(result)

        def _is_paused_locked(self):
            if self._freeze:
                return True
            return self._cycle is not None and self._cycle.is_frozen

        def _finish_locked(self, success):
            self._phase = self.PHASE_RESOLVED
            self._succeeded = bool(success)

        def _clear_run_locked(self):
            self._phase = self.PHASE_IDLE
            self._steps = tuple()
            self._step_index = 0
            self._remaining = 0.0
            self._succeeded = None
            self._on_success = None
            self._on_fail = None

        def _get_view_state(self):
            # Вызывается из render() в главном потоке
            with self._lock:
                if self._phase != self.PHASE_ACTIVE:
                    return None
                return (self._steps[self._step_index][2], self._is_paused_locked())

        @main_thread_only
        def _handle_event(self, ev):
            # Возвращает True, если событие поглощено
            finished = False

            with self._lock:
                if self._phase != self.PHASE_ACTIVE or self._is_paused_locked():
                    return False

                if not renpy.map_event(ev, self._steps[self._step_index][0]):
                    return False

                if self._step_index + 1 < len(self._steps):
                    self._step_index += 1
                    self._remaining = self._steps[self._step_index][1]
                else:
                    self._finish_locked(True)
                    finished = True

            if finished:
                self._schedule_ui()
            return True

        def _schedule_ui(self):
            if is_initialized():
                main_executor.submit(self._apply_ui)

        @main_thread_only
        def _apply_ui(self):
            with self._lock:
                want_visible = self._phase == self.PHASE_ACTIVE

            shown = visual.is_show(self._key, layer=self.LAYER)

            if want_visible and not shown:
                if self._root is None:
                    self._root = renpy.store.Transform(child=EnemyQTEView(self), align=self._align)
                visual.show(self._key, what=self._root, layer=self.LAYER)
                update_ui()
            elif not want_visible and shown:
                visual.hide(self._key, layer=self.LAYER)
                update_ui()

init:
    # Анимация нажатия клавиши (масштабирование)
    transform v1_qte_key_pressure_FNaSR:
        zoom 1.0
        linear v1FNaSR.QTE_PULSE_TIME zoom 1.1
        linear v1FNaSR.QTE_PULSE_TIME zoom 1.0
        repeat

    # Анимация пульсации (изменение прозрачности)
    transform v1_qte_pulse_FNaSR:
        alpha 0.8
        linear v1FNaSR.QTE_PULSE_TIME alpha 1.0
        linear v1FNaSR.QTE_PULSE_TIME alpha 0.8
        repeat

# Отладка: кнопки в debug-меню для проверки QTE в движке (можно удалить целиком)
init python in v1FNaSR:
    def _qte_debug_modules(context):
        modules = []
        for enemy in context.em.iter_current_group:
            module = EnemyModule.get_module(enemy, EnemyQTEModule)
            if module is not None:
                modules.append(module)
        return modules

    def _qte_debug_notify(text):
        return lambda context: main_executor.submit(renpy.log, text)

    def _qte_debug_start(context):
        for module in _qte_debug_modules(context):
            if not module.is_busy:
                module.run_chain(
                    (("space", 3.0), ("a", 2.0)),
                    on_success=_qte_debug_notify("QTE: success"),
                    on_fail=_qte_debug_notify("QTE: fail"),
                )

    def _qte_debug_cancel(context):
        for module in _qte_debug_modules(context):
            module.cancel()

    _qte_df = DebugFold(
        "QTE",
        DebugButton(lambda context: "start test QTE (space, a)", _qte_debug_start),
        DebugButton(lambda context: "cancel QTE", _qte_debug_cancel),
        order=0
    )
    _qte_df.context.em = require_system("enemy")

    debug.add_element(_qte_df, group="Enemy")

    del _qte_df
