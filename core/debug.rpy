# -*- coding: utf-8 -*-
# core/debug.rpy

init -5 python in v1FNaSR:
    import traceback as _traceback
    import time as _time
    import sys as _sys
    import functools as _functools
    import collections as _collections
    import operator as _operator
    import codecs as _codecs

    try:
        _thread_time = _time.thread_time   # только Py3.7+ (Ren'Py 8)
    except AttributeError:
        _thread_time = None

    FRAME_BUDGET = 1.0 / 60   # бюджет по умолчанию: один кадр при 60 FPS, сек

    if hasattr(_time, "perf_counter"):
        _timer = _time.perf_counter
    elif renpy.windows and hasattr(_time, "clock"):
        _timer = _time.clock
    else:
        _timer = _time.time

    def color_text(text, color):
        if color is None:
            return text
        return "{color=%s}%s{/color}" % (color, text)

    def _get_frame_times():
        interface = getattr(renpy.display, "interface", None)

        if interface is None:
            return None

        return getattr(interface, "frame_times", None)

    def get_average_render_fps():
        times = _get_frame_times()

        if not times or len(times) < 2:
            return 0.0

        dt = times[-1] - times[0]

        return (len(times) - 1) / dt if dt > 0 else 0.0


    def get_render_fps(samples=10):
        times = _get_frame_times()

        if not times or len(times) < 2:
            return 0.0

        start = max(0, len(times) - samples - 1)
        recent = times[start:]

        if len(recent) < 2:
            return 0.0

        dt = recent[-1] - recent[0]

        return (len(recent) - 1) / dt if dt > 0 else 0.0

    def _noop(*args, **kwargs):
        pass

    class LogSystem(native_object):
        _conditions = {
            "==": _operator.eq,
            "!=": _operator.ne,
            ">":  _operator.gt,
            "<":  _operator.lt,
            ">=": _operator.ge,
            "<=": _operator.le,
            "in": lambda item, container: item in container,
            "is": _operator.is_,
        }

        def __init__(self):
            self._enable = False
            self._log_error = True
            self._log_traceback = True
            self.write = _noop

        @property
        def is_enable(self):
            return self._enable

        @property
        def is_log_error(self):
            return self._log_error

        @property
        def is_log_traceback(self):
            return self._log_traceback

        def enable(self):
            self._enable = True
            self.write = self._write

        def disable(self):
            self._enable = False
            self.write = _noop

        def enable_log_error(self):
            self._log_error = True

        def disable_log_error(self):
            self._log_error = False

        def enable_log_traceback(self):
            self._log_traceback = True

        def disable_log_traceback(self):
            self._log_traceback = False

        def on(self):
            self.enable()
            self.enable_log_error()
            self.enable_log_traceback()

        def off(self):
            self.disable()
            self.disable_log_error()
            self.disable_log_traceback()

        def _write(self, msg, *args):
            text = to_text(msg)
            if args:
                text = text % args
            renpy.log("FNaSR | " + text)

        def error(self, msg=None, format_exc=None):
            if not self._log_error:
                return

            if msg is None:
                msg = "error"

            renpy.log("FNaSR | %s:" % msg)

            if self._log_traceback and format_exc is None:
                exc_info = _sys.exc_info()

                if exc_info[0] is None:
                    return

                format_exc = "".join(_traceback.format_exception(*exc_info))

            if format_exc:
                renpy.log(format_exc)

        def condition(self, obj1, operator, obj2):
            try:
                fn = self._conditions[operator]
            except (KeyError, TypeError):
                raise FNaSRValueError("Unsupported condition operator: {!r}".format(operator))

            result = fn(obj1, obj2)

            if self._enable:
                self._write("Result of the condition '%r %s %r': %s",
                            obj1, operator, obj2, result)

            return result

        def write_file(self, text, filename="v1rus_team.log", mode="w", encoding="utf-8"):
            with _codecs.open(filename, mode, encoding=encoding) as f:
                f.write(to_text(text))

        def __call__(self, msg, *args):
            if not self._enable:
                return
            self._write(msg, *args)

    log = LogSystem()





    class TimerStats(native_object):
        def __init__(self, name, window=300, budget=None):
            self.name = name
            self.budget = budget   # число (сек) или callable, возвращающий секунды
            self.window = _collections.deque(maxlen=window)
            self.reset()

        def reset(self):
            self.count = 0
            self.total = 0.0
            self.last = 0.0
            self.max = 0.0
            self.started = None
            self.window.clear()

        def add(self, dt):
            if self.started is None:
                self.started = _timer() - dt
            self.count += 1
            self.total += dt
            self.last = dt
            if dt > self.max:
                self.max = dt
            self.window.append(dt)

        def get_budget(self):
            b = self.budget
            if callable(b):
                try:
                    b = b()
                except Exception:
                    b = None
            return b if b else FRAME_BUDGET

        def summary(self):
            win = sorted(self.window)
            n = len(win)
            if not self.count or not n:
                return "%s: нет данных" % self.name

            win_avg = sum(win) / n
            p95 = win[min(n - 1, int(n * 0.95))]
            budget = self.get_budget()

            elapsed = _timer() - self.started
            load = self.total / elapsed * 100.0 if elapsed > 0 else 0.0

            return (
                "%s: n=%d | avg(all) %.3f | avg(win) %.3f | p95 %.3f | max %.3f ms\n"
                "    %.2f%% бюджета (%.1f ms) в среднем, %.1f%% в пике | load %.2f%%"
            ) % (
                self.name, self.count,
                self.total / self.count * 1000.0, win_avg * 1000.0,
                p95 * 1000.0, self.max * 1000.0,
                win_avg / budget * 100.0, budget * 1000.0,
                self.max / budget * 100.0,
                load,
            )

    class TimerRegistry(native_object):
        def __init__(self):
            self.enabled = True
            self._stats = {}

        def get(self, name, window=300, budget=None):
            stats = self._stats.get(name)
            if stats is None:
                stats = self._stats[name] = TimerStats(name, window, budget)
            return stats

        def all(self):
            return [self._stats[k] for k in sorted(self._stats)]

        def reset(self):
            for stats in list(self._stats.values()):
                stats.reset()

        def toggle(self):
            self.enabled = not self.enabled

        def report(self):
            return "\n".join(s.summary() for s in self.all()) or "нет таймеров"

    timers = TimerRegistry()

    def timed(name=None, budget=None, window=300, log_every=0, cpu=False):
        """
        name      - имя в отчёте (лучше задавать явно)
        budget    - сколько времени отведено, сек: число или callable
        window    - размер скользящего окна для avg(win) и p95
        log_every - писать сводку в лог раз в N вызовов (0 - не писать)
        cpu       - мерить CPU-время потока (только Py3.7+), без ожидания GIL
        """
        def decorate(fn):
            label = name or getattr(fn, "__qualname__", None) or fn.__name__
            stats = timers.get(label, window, budget)
            clock = _thread_time if (cpu and _thread_time) else _timer

            @_functools.wraps(fn)
            def wrapper(*args, **kwargs):
                if not timers.enabled:
                    return fn(*args, **kwargs)
                t0 = clock()
                try:
                    return fn(*args, **kwargs)
                finally:
                    stats.add(clock() - t0)
                    if log_every and stats.count % log_every == 0:
                        if log.is_enable:
                            log.write(stats.summary())

            wrapper.stats = stats
            return wrapper

        if callable(name):
            fn, name = name, None
            return decorate(fn)
        return decorate

    class timer_block(native_object):
        def __init__(self, name, budget=None, window=300, cpu=False):
            self._stats = timers.get(name, window, budget)
            self._clock = _thread_time if (cpu and _thread_time) else _timer

        def __enter__(self):
            self._t0 = self._clock()
            return self

        def __exit__(self, exc_type, exc, tb):
            if timers.enabled:
                self._stats.add(self._clock() - self._t0)
            return False

    def _safe_element_get(element, disable_error=True):
        try:
            return element.get()
        except Exception as e:
            log.error("Ошибка debug элемента {}".format(repr(element)))
            if disable_error:
                element.set_error(e)

    class DebugContext(native_object):
        __slots__ = ("_data", "__weakref__",)

        def __init__(self):
            native_object.__setattr__(self, "_data", {})

        def set(self, k, v):
            self._data[k] = v

        def get(self, key, default=None):
            return self._data.get(key, default)

        def clear(self):
            self._data.clear()

        def items(self):
            return self._data.items()

        def keys(self):
            return self._data.keys()

        def values(self):
            return self._data.values()

        def update(self, data):
            try:
                self._data.update(data)
            except ValueError as e:
                raise FNaSRValueError(e)

        def __getattr__(self, name):
            if name in self._data:
                return self._data[name]
            raise FNaSRAttributeError("'{}' object has no attribute '{}'".format(self.__class__.__name__, name))

        def __setattr__(self, name, value):
            if name == "_data":
                native_object.__setattr__(self, name, value)
            else:
                self._data[name] = value

        def __delattr__(self, name):
            if name in self._data:
                del self._data[name]
            else:
                raise FNaSRAttributeError("'{}' object has no attribute '{}'".format(self.__class__.__name__, name))

        def __contains__(self, name):
            return name in self._data

        def __len__(self):
            return len(self._data)

        def __iter__(self):
            return iter(self._data)

        def __repr__(self):
            return "<{} len={} hex={}>".format(type(self).__name__, len(self._data), hex(id(self)))

    class DebugElement(native_object):
        __slots__ = ("_enable", "_error", "_order", "_condition", "_context",)

        def __init__(self, order=0, condition=None):
            if condition is not None and not callable(condition):
                raise FNaSRTypeError("'condition' must be callable and return a boolean; received: {}".format(type(condition)))
            self._enable = True
            self._error = None
            self._order = int(order)
            self._condition = condition
            self._context = DebugContext()

        @property
        def is_enabled(self):
            return self._enable

        @property
        def order(self):
            return self._order

        @property
        def check_condition(self):
            if self._condition is None:
                return True
            try:
                return self._call_with_context(self._condition)
            except Exception as e:
                log.error("Element '{}' caused an exception in 'check_condition'".format(self.__repr__()))
                self.set_error(e)
                return False

        @property
        def context(self):
            return self._context

        @property
        def has_error(self):
            return self._error is not None

        @property
        def error(self):
            return self._error

        def enable(self):
            self._enable = True

        def disable(self):
            self._enable = False

        def set_error(self, error):
            self._error = to_text(error)
            self._enable = False

        def clear_error(self):
            self._error = None

        def get(self):
            raise FNaSRNotImplementedError()

        def matches(self, query):
            """
            Содержит ли последний показанный текст элемента подстроку query.

            query приходит уже в нижнем регистре и не пустой. Вызывать нужно ПОСЛЕ get(),
            потому что текст берётся из кэша последнего get(), а не вычисляется заново.
            Элемент без собственного текста ничего не находит.
            """
            return False

        def count_element_states(self):
            if self:
                return 1, 0
            return 0, 1

        def _call_with_context(self, fn):
            return fn(self._context)

        def __bool__(self):
            return self._enable

        __nonzero__ = __bool__

        def __repr__(self):
            return "<v1FNaSR.{}(enable={}, order={}) at {}>".format(
                self.__class__.__name__,
                self._enable, self._order,
                hex(id(self))
            )

    class DebugText(DebugElement):
        __slots__ = ("_fn", "_style", "_renpy_obj", "_previous_content",)

        def __init__(self, fn, style="v1_text_12_style_FNaSR", **kwargs):
            if not callable(fn):
                raise FNaSRTypeError("'fn' must be a callable; passed: {}".format(type(fn)))

            super(DebugText, self).__init__(**kwargs)

            self._fn = fn
            self._style = style

            self._renpy_obj = None
            self._previous_content = None

        def get(self):
            content = self._call_with_context(self._fn)

            if content == self._previous_content:
                return self._renpy_obj

            self._previous_content = content
            self._renpy_obj = renpy.store.Text(
                content,
                style=self._style,
                substitute=False
            )

            return self._renpy_obj

        def matches(self, query):
            if self._previous_content is None:
                return False
            return query in to_text(self._previous_content).lower()

    class DebugButton(DebugElement):
        __slots__ = (
            "_text_fn", "_fn", "_style", "_text_style",
            "_renpy_obj", "_previous_content", "_clicked",
        )

        def __init__(self, text_fn, fn, style="v1_move_location_button_FNaSR", text_style="v1_text_12_style_FNaSR", **kwargs):
            if not callable(text_fn):
                raise FNaSRTypeError("'text_fn' must be a callable; passed: {}".format(type(text_fn)))
            if not callable(fn):
                raise FNaSRTypeError("'fn' must be a callable; passed: {}".format(type(fn)))

            super(DebugButton, self).__init__(**kwargs)

            self._text_fn = text_fn
            self._fn = fn
            self._style = style
            self._text_style = text_style

            self._previous_content = None
            self._renpy_obj = None

            self._clicked = lambda: self._call_with_context(self._fn)

        @property
        def text(self):
            return self._call_with_context(self._text_fn)

        def get(self):
            content = self._call_with_context(self._text_fn)

            if content != self._previous_content:
                self._previous_content = content

                self._renpy_obj = renpy.store.TextButton(
                    content,
                    clicked=self._clicked,
                    xalign=0.0,
                    style=self._style,
                    text_style=self._text_style,
                    text_substitute=False
                )

            return self._renpy_obj

        def matches(self, query):
            if self._previous_content is None:
                return False
            return query in to_text(self._previous_content).lower()

    class DebugSection(DebugElement):
        __slots__ = ("_section", "_cache_ids", "_renpy_obj", "_sorted_elements",)

        def __init__(self, *elements, **kwargs):
            for element in elements:
                if not isinstance(element, DebugElement):
                    raise FNaSRTypeError("'elements' must consist solely of 'DebugElement'; the following was received: {}".format(type(element)))

            super(DebugSection, self).__init__(**kwargs)

            self._section = list(elements)
            self._cache_ids = list()
            self._renpy_obj = None

            self._sorted_elements = sorted(self._section, key=lambda el: el.order)

        @property
        def elements(self):
            return list(self._section)

        @property
        def sorted_elements(self):
            return self._sorted_elements

        def _collect(self):
            contents = []
            error = True
            for element in self.sorted_elements:
                if not element:
                    continue

                for k, v in self._context.items():
                    if k not in element.context:
                        element.context.set(k, v)

                if not element.check_condition:
                    error = False
                    continue

                content = self._safe_get(element)
                if content is not None:
                    contents.append(content)

            return contents, (error and not contents)

        def _build(self, contents):
            ids = [id(content) for content in contents]

            if ids == self._cache_ids:
                return self._renpy_obj

            self._cache_ids = ids

            box = renpy.store.VBox()
            for content in contents:
                box.add(content)
            self._renpy_obj = box

            return self._renpy_obj

        def get(self):
            contents, _ = self._collect()
            return self._build(contents) if contents else None

        def matches(self, query):
            for element in self._section:
                if element and element.check_condition and element.matches(query):
                    return True
            return False

        def count_element_states(self):
            active = 0
            inactive = 0

            for element in self._section:
                a, i = element.count_element_states()
                active += a
                inactive += i

            if self:
                active += 1
            else:
                inactive += 1

            return active, inactive

        def _safe_get(self, element, disable_error=True):
            try:
                return element.get()
            except Exception as e:
                log.error("Секция {}: Ошибка debug элемента {}'".format(self.__repr__(), repr(element)))
                if disable_error:
                    element.set_error(e)

        def __repr__(self):
            return "<Section elements={} is {}>".format(len(self._section), super(DebugSection, self).__repr__())

    class DebugRow(DebugSection):
        __slots__ = ()
        def _build(self, contents):
            ids = [id(content) for content in contents]

            if ids == self._cache_ids:
                return self._renpy_obj

            self._cache_ids = ids

            box = renpy.store.HBox()
            for content in contents:
                box.add(content)
            self._renpy_obj = box

            return self._renpy_obj

    class DebugFold(DebugSection):
        __slots__ = (
            "_title", "_expanded", "_header",
            "_header_state", "_fold_ids", "_fold_obj",
        )

        _INDENT = 14

        def __init__(self, title, *elements, **kwargs):
            expanded = kwargs.pop("expanded", False)

            super(DebugFold, self).__init__(*elements, **kwargs)

            self._title = to_text(title)
            self._expanded = bool(expanded)

            self._header = None
            self._header_state = None

            self._fold_ids = None
            self._fold_obj = None

        @property
        def is_expanded(self):
            return self._expanded

        def expand(self):
            self._expanded = True

        def collapse(self):
            self._expanded = False

        def toggle(self):
            self._expanded = not self._expanded
            renpy.restart_interaction()

        def _get_header(self, opened):
            if self._header is None or self._header_state != opened:
                self._header_state = opened
                self._header = renpy.store.TextButton(
                    ("- " if opened else "+ ") + self._title,
                    clicked=self.toggle,
                    xalign=0.0,
                    style="v1_move_location_button_FNaSR",
                    text_style="v1_text_12_style_FNaSR"
                )
            return self._header

        def get(self):
            opened = self._expanded or bool(debug.query)

            body = None
            if opened:
                contents, failed = self._collect()
                if contents:
                    body = self._build(contents)

            header = self._get_header(opened)

            ids = (id(header), id(body))
            if ids == self._fold_ids:
                return self._fold_obj

            self._fold_ids = ids

            box = renpy.store.VBox()
            box.add(header)

            if body is not None:
                row = renpy.store.HBox()
                row.add(renpy.store.Null(width=self._INDENT))
                row.add(body)
                box.add(row)

            self._fold_obj = box

            return self._fold_obj

        def matches(self, query):
            if query in self._title.lower():
                return True
            return super(DebugFold, self).matches(query)

        def __repr__(self):
            return "<Fold title={!r} expanded={} is {}>".format(
                self._title, self._expanded, super(DebugFold, self).__repr__()
            )

    class DebugIf(DebugElement):
        __slots__ = ("_if_condition", "_element", "_else_element",)

        def __init__(self, if_condition, element, else_element, **kwargs):
            if not callable(if_condition):
                raise FNaSRTypeError("'if_condition' must be callable; passed: {}".format(type(if_condition)))

            if not isinstance(element, DebugElement):
                raise FNaSRTypeError("'element' must be 'DebugElement'; received: {}".format(type(element)))

            if not isinstance(else_element, DebugElement):
                raise FNaSRTypeError("'else_element' must be 'DebugElement'; received: {}".format(type(else_element)))

            super(DebugIf, self).__init__(**kwargs)

            self._if_condition = if_condition
            self._element = element
            self._else_element = else_element

        @property
        def is_if_condition(self):
            return self._call_with_context(self._if_condition)

        def get(self):
            element = (
                self._element
                if self._call_with_context(self._if_condition)
                else self._else_element
            )

            if not element:
                return

            for k, v in self._context.items():
                if k not in element.context:
                    element.context.set(k, v)

            if not element.check_condition:
                return

            return element.get()

        def matches(self, query):
            element = (
                self._element
                if self.is_if_condition
                else self._else_element
            )
            return element.matches(query)

        def count_element_states(self):
            active1, inactive1 = self._element.count_element_states()
            active2, inactive2 = self._else_element.count_element_states()
            return active1 + active2, inactive1 + inactive2

    class DebugGroup(native_object):
        __slots__ = (
            "_name", "_title", "_order", "_elements",
            "_enable", "_header", "_sorted_elements",
        )

        def __init__(self, name, title=None, order=0):
            name = to_text(name)
            if title is None:
                title = name
            title = to_text(title)

            self._name = name
            self._title = title
            self._order = int(order)

            self._elements = list()
            self._enable = False

            self._header = None

            self._sorted_elements = sorted(self._elements, key=lambda el: el.order)

        @property
        def name(self):
            return self._name

        @property
        def title(self):
            return self._title

        @property
        def order(self):
            return self._order

        @property
        def elements(self):
            return list(self._elements)

        @property
        def sorted_elements(self):
            return self._sorted_elements

        @property
        def is_enabled(self):
            return self._enable

        @property
        def header(self):
            """Заголовок группы для результатов поиска (создаётся один раз)."""
            if self._header is None:
                self._header = renpy.store.Text(
                    "{color=#8ab4ff}== " + self._title + " =={/color}",
                    style="v1_text_12_style_FNaSR",
                    substitute=False
                )
            return self._header

        def label(self, max_len=10):
            """Текст вкладки: название (обрезанное до max_len), зелёное если группа включена."""
            title = self._title
            if len(title) > max_len:
                title = title[:max_len] + "..."
            color = "{color=#0ac80a}" if self._enable else "{color=#c80a0a}"
            return color + title + "{/color}"

        def enable(self):
            self._enable = True

        def disable(self):
            self._enable = False

        def add_element(self, element):
            if not isinstance(element, DebugElement):
                raise FNaSRTypeError("element должен быть 'DebugElement', получено: {}".format(type(element)))

            if element not in self._elements:
                self._elements.append(element)
                self._sorted_elements = sorted(self._elements, key=lambda el: el.order)

        def discard_element(self, element):
            if not isinstance(element, DebugElement):
                raise FNaSRTypeError("element должен быть 'DebugElement', получено: {}".format(type(element)))

            if element in self._elements:
                self._elements.remove(element)
                self._sorted_elements = sorted(self._elements, key=lambda el: el.order)

        def has_element(self, element):
            return element in self._elements

        def iteration_content(self, disable_error=True, query=None):
            """
            Итерация по displayable'ам элементов группы.
            query (нижний регистр) оставляет только элементы, текст которых содержит запрос.
            """
            for element in self.sorted_elements:
                if element and element.check_condition:
                    content = _safe_element_get(element, disable_error)
                    if content is None:
                        continue
                    if query and not element.matches(query):
                        continue
                    yield content

        def count_element_states(self):
            """Количество включённых/выключенных DebugElement."""
            active = 0
            inactive = 0

            for element in self._elements:
                a, i = element.count_element_states()
                active += a
                inactive += i

            return active, inactive

        def count_total_elements(self):
            a, i = self.count_element_states()
            return a + i

        def __iter__(self):
            return iter(sorted(self._elements, key=lambda el: el.order))

        def __len__(self):
            return len(self._elements)

    class Debug(native_object):
        def __init__(self):
            self._groups = dict()
            self.create_group("General", order=-9999)

            self._fps_timestamps = list()
            self._fps = 0.0

            self._active = False

            self._solo = True

            self._query_raw = ""
            self._query = ""

            self._input_mode = False

        @property
        def calls_per_second(self):
            return self._fps

        @property
        def is_activity(self):
            return self._active

        @property
        def is_solo(self):
            return self._solo

        @property
        def mode_label(self):
            if self._solo:
                return "{color=#0ac80a}Solo{/color}"
            return "{color=#c8c80a}Multi{/color}"

        @property
        def query(self):
            """Нормализованный поисковый запрос ('' если поиск не активен)."""
            return self._query

        @property
        def query_raw(self):
            return self._query_raw

        @property
        def is_input_mode(self):
            return self._input_mode

        def enable_input_mode(self):
            self._input_mode = True

        def disable_input_mode(self):
            self._input_mode = False

        def set_query(self, text):
            raw = "" if text is None else to_text(text)
            self._query_raw = raw
            self._query = raw.strip().lower()

        def clear_query(self):
            self.set_query("")

        def activate(self):
            self._active = True

        def deactivate(self):
            self._active = False
            del self._fps_timestamps[:]

        def toggle_solo(self):
            self._solo = not self._solo

            if self._solo:
                enabled = [g for g in self.get_sorted_groups() if g.is_enabled]
                for group in enabled[1:]:
                    group.disable()

        def toggle_group(self, name):
            group = self.get_group(to_text(name))
            if group is None:
                raise FNaSRValueError("The group '{}' does not exist".format(to_text(name)))

            if self._solo:
                turn_on = not group.is_enabled
                for other in self._groups.values():
                    other.disable()
                if turn_on:
                    group.enable()
            elif group.is_enabled:
                group.disable()
            else:
                group.enable()

        def _update_fps(self):
            now = _timer()
            self._fps_timestamps.append(now)

            cutoff = now - 1.0
            self._fps_timestamps = [t for t in self._fps_timestamps if t > cutoff]

            self._fps = len(self._fps_timestamps)

        def iter_groups(self):
            return iter(list(self._groups.values()))

        def get_sorted_groups(self):
            return sorted(self._groups.values(), key=lambda g: g.order)

        def get_group_rows(self, size):
            """Непустые группы, разбитые на строки по size вкладок (для экрана)."""
            groups = [g for g in self.get_sorted_groups() if len(g)]
            size = max(1, int(size))
            return [groups[i:i + size] for i in range(0, len(groups), size)]

        def create_group(self, name, title=None, order=0, overwrite=False):
            group = DebugGroup(name, title, order)
            self._register(group, overwrite)
            return group

        def register_group(self, group, overwrite=False):
            self._register(group, overwrite)

        def has_group(self, group_name):
            return to_text(group_name) in self._groups

        def get_group(self, name):
            return self._groups.get(name)

        def add_element(self, element, group="General", group_autocreate=False):
            self._get_and_validate_group(group, group_autocreate).add_element(element)

        def discard_element(self, element, group="General", group_autocreate=False):
            self._get_and_validate_group(group, group_autocreate).discard_element(element)

        def has_element(self, element, group="General", group_autocreate=False):
            return self._get_and_validate_group(group, group_autocreate).has_element(element)

        @timed("debug.iteration_content", budget=lambda: 1.0 / max(get_render_fps(), 1.0), log_every=10)
        def iteration_content(self, disable_error=True):
            self._update_fps()
            query = self._query

            for group in self.get_sorted_groups():
                if not query and not group.is_enabled:
                    continue

                header_pending = bool(query)
                for content in group.iteration_content(disable_error, query):
                    if header_pending:
                        header_pending = False
                        box = renpy.store.VBox()
                        box.add(group.header)
                        box.add(content)
                        content = box
                    yield content

        def count_element_states(self):
            active_el = inactive_el = 0
            for group in self.get_sorted_groups():
                active, inactive = group.count_element_states()
                active_el += active
                inactive_el += inactive

            return active_el, inactive_el

        def count_total_elements(self):
            total_elements = 0
            for group in self.get_sorted_groups():
                total_elements += group.count_total_elements()
            return total_elements

        def _validate_group(self, name, group_autocreate):
            name = to_text(name)
            if not self.has_group(name):
                if not group_autocreate:
                    raise FNaSRValueError("Группы '{}' не существует".format(name))
                self.create_group(name)

        def _get_and_validate_group(self, name, group_autocreate):
            self._validate_group(name, group_autocreate)
            return self.get_group(name)

        def _register(self, group, overwrite):
            if not isinstance(group, DebugGroup):
                if isinstance(group, dict):
                    group = DebugGroup(**group)
                elif isinstance(group, Iterable) and not is_string(group) and 0 < len(group) <= 3:
                    group = DebugGroup(*group)
                else:
                    raise FNaSRTypeError("group должен быть 'DebugGroup', получено: {}.".format(type(group)))
            if not overwrite and group.name in self._groups:
                raise FNaSRException("Группа '{}' уже существует".format(group.name))

            self._groups[group.name] = group

        def __iter__(self):
            return iter(list(self._groups))

        def __contains__(self, item):
            return self.has_group(item)

        def __len__(self):
            return len(self._groups)

    class DebugQueryInput(renpy.store.InputValue):
        default = True

        def get_text(self):
            return debug.query_raw

        def set_text(self, s):
            debug.set_query(s)

    debug = Debug()
    debug_query_input = DebugQueryInput()
    debug.create_group("Debug", order=-1)
    debug.create_group("System")
    debug.create_group("Player", order=1)
    debug.create_group("Location", order=2)
    debug.create_group("Night", order=3)
    debug.create_group("Enemy", order=4)

init python in v1FNaSR:
    _len = get_builtin("len")

    def _button_debug_activate(context):
        if debug.is_activity:
            debug.deactivate()
        else:
            debug.activate()
        renpy.restart_interaction()

    def _text_count_element_states(context):
        enabled, disabled = debug.count_element_states()
        return "total elements: {}\nenabled elements: {}\ndisabled elements: {}".format(enabled+disabled, enabled, disabled)

    debug.add_element(
        DebugFold(
            "v1FNaSR.debug",
            DebugText(lambda context: "calls per second: {}".format(debug.calls_per_second), style="v1_text_16_style_FNaSR"),
            DebugText(_text_count_element_states),
            DebugButton(
                lambda context: "Debug restart interaction: {}".format("{color=#0ac80a}active{/color}" if debug.is_activity else "{color=#c80a0a}inactive{/color}"),
                _button_debug_activate
            ),
            expanded=True
        ),
        group="Debug"
    )

    debug.add_element(
        DebugFold(
            "Timers",
            DebugText(lambda context: timers.report()+"\n------------"),
            DebugRow(
                DebugButton(lambda context: "Reset", lambda context: timers.reset()),
                DebugButton(lambda context: "{}".format("ON" if timers.enabled else "OFF"),
                            lambda context: timers.toggle()),
            ),
            expanded=True,
            order=1
        ),
        group="Debug"
    )

    debug.add_element(DebugFold(
        "Render / GC",
        DebugText(lambda context: "render fps: {:.2f}".format(get_render_fps())),
        DebugText(lambda context: "average render fps: {:.2f}".format(get_average_render_fps())),
        DebugText(lambda context: "Количество мусора: {}".format(_len(renpy.gc.garbage))),
        DebugText(lambda context: "redraw queue: {}".format(_len(renpy.display.render.redraw_queue))),
        DebugText(lambda context: "Уникальных displayables: {}".format(_len(set(id(d) for _, d in renpy.display.render.redraw_queue)))),
        DebugText(lambda context: "Размер кэша displayables: {}".format(_len(renpy.display.render.render_cache))),
        DebugText(lambda context: "Размер кэша renders: {}".format(sum(_len(renders) for renders in renpy.display.render.render_cache.values()))),
        expanded=True
    ))

    @main_thread_only
    def _v1_debug_screen_callback(screen_names, state, **kwargs):
        if state == "show" and is_debug():
            for screen_name in screen_names:
                renpy.show_screen(screen_name, **kwargs)
            return

        if state == "hide":
            for screen_name in screen_names:
                renpy.hide_screen(screen_name, **kwargs)

    screen_manager.register_screen("debug", "V1DebugScreenFNaSR", callback=_v1_debug_screen_callback)

    del _button_debug_activate
    del _text_count_element_states
    del _v1_debug_screen_callback

screen V1DebugScreenFNaSR(target_cps=10, elements_in_row=4, max_len_name_group=10, panel_width=0.3, panel_height=0.8, panel_background=None, scroll_drag=False, show_search=True, show_separators=False):
    zorder 100
    default target_dt = v1FNaSR.get_target_dt(target_cps)
    default show_menu = True
    default ruler_align = False

    key "K_BACKQUOTE" action SetScreenVariable("show_menu", not show_menu)

    if show_menu and v1FNaSR.debug.is_activity:
        timer target_dt repeat True action Function(renpy.restart_interaction)

    if show_menu:
        key "shift_K_a" action SetScreenVariable("ruler_align", not ruler_align)

        frame:
            background panel_background
            padding (0, 0)
            xsize panel_width

            vbox:
                spacing 2

                for groups in v1FNaSR.debug.get_group_rows(elements_in_row):
                    hbox:
                        for group in groups:
                            textbutton group.label(max_len_name_group):
                                style "v1_move_location_button_FNaSR"
                                text_style "v1_text_16_mod_button_FNaSR"
                                xalign 0.0
                                action Function(v1FNaSR.debug.toggle_group, group.name)

                if show_search:
                    hbox:
                        spacing 8
                        if v1FNaSR.debug.is_input_mode:
                            key ["K_ESCAPE", "mouseup_3"] action Function(v1FNaSR.debug.disable_input_mode)
                            text "Поиск:" style "v1_text_16_style_FNaSR"
                            input:
                                value v1FNaSR.debug_query_input
                                length 40
                                xminimum 140
                                color "#ffffff"
                                size 16
                        else:
                            textbutton "Поиск: {}".format(v1FNaSR.debug.query_raw):
                                style "v1_move_location_button_FNaSR"
                                text_style "v1_text_16_style_FNaSR" 
                                action Function(v1FNaSR.debug.enable_input_mode)
                        textbutton "{color=#c80a0a}X{/color}":
                            style "v1_move_location_button_FNaSR"
                            text_style "v1_text_16_mod_button_FNaSR"
                            action Function(v1FNaSR.debug.clear_query)
                        textbutton v1FNaSR.debug.mode_label:
                            style "v1_move_location_button_FNaSR"
                            text_style "v1_text_16_mod_button_FNaSR"
                            action Function(v1FNaSR.debug.toggle_solo)

                viewport:
                    id "v1_debug_viewport_FNaSR"
                    mousewheel True
                    draggable scroll_drag
                    yfill False
                    ymaximum int(config.screen_height * panel_height)

                    vbox:
                        for content in v1FNaSR.debug.iteration_content():
                            add content xalign 0.0
                            if show_separators:
                                text "---------------" style "v1_text_16_style_FNaSR"


        if ruler_align:
            for j in range(21):
                $ pos = j / 20.0
                if j % 2 == 0:
                    $ val = j // 2
                    if val in (0, 10):
                        text "|\n" style "v1_text_16_style_FNaSR" text_align 0.5 align(pos, 1.0)
                    else:
                        text "|\n{}".format(val) style "v1_text_16_style_FNaSR" text_align 0.5 align(pos, 1.0)
                else:
                    text "|" style "v1_text_12_style_FNaSR" text_align 0.5 align(pos, 1.0)

