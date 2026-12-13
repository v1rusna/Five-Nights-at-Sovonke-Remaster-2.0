# -*- coding: utf-8 -*-
# core/location/tablet.rpy
init python in v1FNaSR:
    from math import ceil as _v1ceil
    import string as _string
    from datetime import timedelta as _td

    audio.register_channel("camera_static", "ambience", loop=True)

    class TabletNotFound(FNaSRException):
        pass

    class Tablet(GameObject):
        __slots__ = (
            "_open", "_memory_open", "_tag", "_charge", "_max_charge",
            "_discharge", "_available_locations", "_selected_location_id",
            "_location_id", "_enable", "_starting", "_starting_time", "_current_time",
        )

        MIN_CHARGE = 0

        DEFAULT_DISCHARGE_SELECT = 1
        DEFAULT_DISCHARGE_OPEN = 2
        DEFAULT_DISCHARGE_FACTOR_OPEN = 1

        # EXPERIMENTAL
        @staticmethod
        def get_visible_ids(player):
            if not isinstance(player, Player):
                raise FNaSRTypeError("'player' должен быть 'Player', получено: {}".format(type(player)))

            current_location = player.current_location
            if current_location is None:
                return tuple()

            if not player.is_open_tablet:
                return tuple()

            visible_ids = set()
            selected = current_location.tablet.selected
            if selected is not None:
                location_selected = current_location.location_system.get_location(selected)
                if location_selected is not None:
                    visible_ids.add(selected)
                    visible_ids.update(location_selected.camera.identical_ids)

            return tuple(visible_ids)
        
        def __init__(self, tag, charge=1000, max_charge=1000, discharge=1, starting_time=5.0):
            super(Tablet, self).__init__()

            check.expect_type(tag, is_string, "tag", "строкой")
            check.expect_value(tag, lambda value: bool(value), "tag", "быть не пустым")
            check.expect_type(charge, is_strict_integer, "charge", "целым числом")
            check.expect_type(max_charge, is_strict_integer, "max_charge", "целым числом")
            check.expect_value(max_charge, lambda value: value > self.MIN_CHARGE, "max_charge", "больше {}".format(self.MIN_CHARGE))
            check.expect_value(charge, lambda value: self.MIN_CHARGE < value <= max_charge, "charge", "находиться в диапазоне от '{}' до '{}'".format(self.MIN_CHARGE, max_charge))
            check.expect_type(discharge, is_strict_integer, "discharge", "целым числом")
            check.expect_value(discharge, lambda value: value > 0, "discharge", "положительным")
            check.expect_type(starting_time, is_number, "starting_time", "числом")
            check.expect_value(starting_time, lambda value: value >= 0, "starting_time", "не отрицательным")
            
            tag = to_text(tag)
            if not tag:
                raise FNaSRValueError("tag не может быть пустым")

            max_charge = int(max_charge)
            charge = int(charge)
            discharge = int(discharge)

            if max_charge <= self.MIN_CHARGE:
                raise FNaSRValueError("max_charge не может быть меньше или равняться {}".format(self.MIN_CHARGE))

            if charge < self.MIN_CHARGE or charge > max_charge:
                raise FNaSRValueError("charge должен находиться в диапазоне от '{}' до '{}'".format(self.MIN_CHARGE, max_charge))

            if discharge < 0:
                raise FNaSRValueError("discharge не может быть меньше нуля")

            self._tag = tag

            self._setattr("_open", False)
            self._setattr("_memory_open", False)
            self._setattr("_charge", charge)
            self._setattr("_max_charge", max_charge)
            self._setattr("_discharge", discharge)
            self._setattr("_selected_location_id", None)
            self._setattr("_enable", False)
            self._setattr("_starting", False)
            self._setattr("_starting_time", float(starting_time))
            self._setattr("_current_time", 0.0)

            self._available_locations = set()

            self._location_id = None

        @property
        def tag(self):
            return self._tag

        @property
        def charge(self):
            return self._charge

        @property
        def max_charge(self):
            return self._max_charge

        @property
        def out_battery(self):
            return self._charge <= self.MIN_CHARGE

        @property
        def selected(self):
            return self._selected_location_id

        @property
        def location_id(self):
            return self._location_id

        @property
        def charge_percentage(self):
            if self._max_charge == self.MIN_CHARGE:
                return 100

            percent = (
                (self._charge - self.MIN_CHARGE)
                / float(self._max_charge - self.MIN_CHARGE)
                * 100
            )

            return int(_v1ceil(percent))

        @property
        def registered_locations(self):
            return sorted(self._available_locations)

        @property
        def is_open(self):
            return self._open

        @is_open.setter
        def is_open(self, value):
            discharge = True
            
            if isinstance(value, tuple):
                if len(value) >= 2:
                    value, discharge = value[0], value[1]
                elif len(value) == 1:
                    value = value[0]
                    
            value = bool(value)
            discharge = bool(discharge)
            
            if value:
                if discharge:
                    self.safe_discharge(self.DEFAULT_DISCHARGE_OPEN)
                self._memory_open = True
                
            self._open = value

        @property
        def enabled_system(self):
            return self._enable

        @enabled_system.setter
        def enabled_system(self, value):
            self._enable = bool(value)

        @property
        def starting(self):
            return self._starting

        def start_system(self):
            self._current_time = 0.0
            self._starting = True

        def get_remaining_time(self):
            if self._charge <= 0:
                return 0.0

            discharge = self._get_discharge()
            if self._open:
                discharge += self.DEFAULT_DISCHARGE_FACTOR_OPEN

            if discharge <= 0:
                return float('inf')

            seconds_left = (self._charge / discharge)
            return seconds_left

        def get_formatted_time(self):
            seconds = self.get_remaining_time()
            
            if seconds == float('inf'):
                return "∞"
            
            return str(_td(seconds=round(seconds)))

        def safe_charge(self, value):
            value = int(value)
            if value < 0:
                return

            self._charge = max(self.MIN_CHARGE, min(self._max_charge, self._charge+value))

        def safe_discharge(self, value):
            value = int(value)
            if value < 0:
                return

            self._charge = max(self.MIN_CHARGE, min(self._max_charge, self._charge-value))

        def set_charge(self, new_charge):
            new_charge = int(new_charge)

            if not self.MIN_CHARGE <= new_charge <= self._max_charge:
                raise FNaSRValueError(
                    "Новый заряд планшета должен находиться "
                    "в диапазоне от '{}' до '{}'".format(
                        self.MIN_CHARGE,
                        self._max_charge,
                    )
                )

            self._charge = new_charge

        def set_discharge(self, new_discharge):
            new_discharge = int(new_discharge)

            if new_discharge < 0:
                raise FNaSRValueError("new_discharge не может быть меньше нуля")

            self._discharge = new_discharge

        def register(self, location_id):
            location_id = int(location_id)
            self._available_locations.add(location_id)
            if self._selected_location_id is None:
                self._setattr("_selected_location_id", location_id)

        def unregister(self, location_id):
            location_id = int(location_id)
            self._available_locations.discard(location_id)
            if not self._available_locations:
                self._setattr("_selected_location_id", None)
            elif self._selected_location_id == location_id:
                new_loc_id = renpy.random.choice(self._available_locations)
                if self._reset_to_default["_selected_location_id"] == location_id:
                    self._setattr("_selected_location_id", new_loc_id)
                else:
                    self._selected_location_id = new_loc_id

        def has_location(self, location_id):
            return int(location_id) in self._available_locations

        def connect(self, tablet):
            if not isinstance(tablet, Tablet):
                raise FNaSRTypeError("tablet должен быть 'Tablet', получено '{}'".format(type(tablet)))

            for loc_id in tablet.registered_locations:
                self.register(loc_id)

        def select(self, location_id, discharge=True):
            location_id = int(location_id)

            if location_id not in self._available_locations:
                raise FNaSRValueError("Location '{}' не зарегистрирован в планшете".format(location_id))

            self._selected_location_id = location_id
            if discharge:
                self.safe_discharge(self.DEFAULT_DISCHARGE_SELECT)

        def update(self, dt):
            if self._discharge == 0:
                return

            if self._charge <= self.MIN_CHARGE:
                return

            if self._starting:
                self._current_time += dt
                if self._current_time >= self._starting_time:
                    self._starting = False
                    self._current_time = 0.0
                    self._enable = True
                    if self._open:
                        main_executor.submit(audio.play, resources.sounds.sfx["camera_static_1_new"], "camera_static", fadein=0.5)
                        main_executor.submit(audio.play, resources.sounds.sfx["computer_repairing_pick"], "sound", fadein=0.5)
                        update_ui()

            self._accumulated_time += dt
            while self.interval():
                discharge = self._get_discharge()
                self._charge = max(self.MIN_CHARGE, min(self._max_charge, self._charge-discharge))
                if self._open or self._memory_open:
                    self._memory_open = False
                    self.safe_discharge(self.DEFAULT_DISCHARGE_FACTOR_OPEN)

                update_ui()

        def reset(self):
            if self._reset_to_default["_location_id"] != self._location_id:
                tm = require_system("tablet")
                if self._reset_to_default["_location_id"] is None:
                    tm.unplace_tablet(self)
                else:
                    tm.move_tablet(self, self._reset_to_default["_location_id"])
            super(Tablet, self).reset()

        def _get_discharge(self):
            discharge = self._discharge
            if not self._enable:
                discharge = int(round(discharge / 2))
            return discharge

        def __repr__(self):
            return "Tablet(tag=%r, charge=%r, location_id=%r)" % (
                self._tag, self._charge, self._location_id
            )


    class TabletManager(native_object):
        def __init__(self):
            self._tablets = {}

        @property
        def tablets(self):
            """Снимок реестра: список всех зарегистрированных Tablet."""
            return list(iter_values(self._tablets))

        def has_tablet(self, tag):
            return to_text(tag) in self._tablets

        def get_tablet(self, tag):
            """Возвращает Tablet или None, если tag не зарегистрирован."""
            return self._tablets.get(to_text(tag))

        def require_tablet(self, tag):
            """Возвращает Tablet либо бросает TabletNotFound."""
            tag = to_text(tag)
            tablet = self._tablets.get(tag)
            if tablet is None:
                raise TabletNotFound("Tablet with tag '{}' is not registered".format(tag))
            return tablet

        def _generate_tag(self):
            chars = _string.ascii_uppercase + _string.digits

            while True:
                tag = "".join(
                    renpy.random.choice(chars)
                    for _ in range(4)
                )
                if tag not in self._tablets:
                    return tag

        def create_tablet(self, tag=None, charge=1000, max_charge=1000, discharge=1, starting_time=5.0, register_in_cycle=True):
            if tag is None:
                tag = self._generate_tag()
            else:
                tag = to_text(tag)
                if tag in self._tablets:
                    raise FNaSRException("Tablet with tag '{}' already exists".format(tag))

            tablet = Tablet(
                tag,
                charge=charge,
                max_charge=max_charge,
                discharge=discharge,
                starting_time=starting_time
            )
            self._tablets[tag] = tablet
            if register_in_cycle:
                tablet.update = timed("tablet.{}.update".format(tag), budget=lambda: 1.0 / max(require_system("cycle").fps_controller.target_fps, 1.0), log_every=require_system("cycle").fps_controller.target_fps)(tablet.update)
                require_system("cycle").register(tablet)
            return tablet

        def delete_tablet(self, tag):
            tablet = self.require_tablet(tag)

            if tablet._location_id is not None:
                self._detach_from_location(tablet)

            cycle = require_system("cycle")
            if cycle.is_registered(tablet):
                cycle.unregister(tablet)

            del self._tablets[tablet.tag]

        def move_tablet(self, tablet, new_location_id):
            """
            Перемещает планшет в новую локацию, поддерживая инварианты:
                * один Tablet -> максимум одна Location;
                * одна Location -> максимум один Tablet.

            Проверяет:
                * что tablet зарегистрирован именно в этом менеджере;
                * что целевая локация существует;
                * что целевая локация не занята другим планшетом.
            """
            if not isinstance(tablet, Tablet):
                raise FNaSRTypeError("'tablet' should be 'Tablet', received '{}'".format(type(tablet)))

            if self._tablets.get(tablet.tag) is not tablet:
                raise TabletNotFound("Tablet with tag '{}' is not registered in this manager".format(tablet.tag))

            new_location_id = int(new_location_id)

            location_system = require_system("location")

            new_location = location_system.require_location(new_location_id)

            if new_location.tablet is not None and new_location.tablet is not tablet:
                raise FNaSRException("Location '{}' already holds tablet '{}'".format(new_location_id, new_location.tablet.tag))

            if tablet._location_id == new_location_id:
                return tablet

            self._detach_from_location(tablet)

            new_location._attach_tablet(tablet)
            location_system._add_location_element("tablet", new_location.id)
            tablet._location_id = new_location_id

            return tablet

        def unplace_tablet(self, tablet):
            """
            Убирает планшет из текущей Location, не удаляя его из системы
            (например, планшет "взяли в руки" и он временно нигде не лежит).
            """
            if not isinstance(tablet, Tablet):
                raise FNaSRTypeError("tablet должен быть 'Tablet', получено '{}'".format(type(tablet)))

            if self._tablets.get(tablet.tag) is not tablet:
                raise TabletNotFound("Tablet with tag '{}' is not registered in this manager".format(tablet.tag))

            self._detach_from_location(tablet)

        def _detach_from_location(self, tablet):
            """
            Внутренний хелпер: аккуратно снимает текущую физическую
            привязку планшета к Location (если она есть), синхронно
            обновляя обе стороны связи.
            """
            if tablet._location_id is None:
                return

            location_system = get_system("location")
            if location_system is not None:
                location = location_system.get_location(tablet._location_id)
                if location is not None and location.tablet is tablet:
                    location._detach_tablet()
                    location_system._remove_location_element("tablet", location.id)

            tablet._location_id = None

    register_system("tablet", TabletManager())

init python in v1FNaSR:
    def _v1_tablet_info_FNaSR(context):
        tablet = context.ps.current_player.current_location.tablet
        state_system = "включена" if tablet.enabled_system else "выключена"
        info = [
            "Заряд: {}".format(tablet.charge),
            "Проценты: {}".format(tablet.charge_percentage),
            "Хватит заряда: {}".format(tablet.get_formatted_time()),
            "Выбрано: {}".format(tablet.selected),
            "Камеры: {}".format(tablet.registered_locations),
            "Система: {}".format(state_system),
            "Старт системы: {}".format(tablet.starting),
            "Время до запуска: {}/{}".format(tablet._current_time, tablet._starting_time),
        ]
        return "\n".join(info)

    _df = DebugIf(
        lambda context: context.ps.current_player.current_location.tablet is not None,
        DebugSection(
            DebugText(lambda context: "tablet: {}".format(context.ps.current_player.current_location.tablet.tag), style="v1_text_16_style_FNaSR"),
            DebugText(_v1_tablet_info_FNaSR),
        ),
        DebugText(lambda context: "Планшет отсутствует"),
        order=1
    )

    _df.context.ps = require_system("player")

    debug.add_element(_df, group="Location")

    del _v1_tablet_info_FNaSR
