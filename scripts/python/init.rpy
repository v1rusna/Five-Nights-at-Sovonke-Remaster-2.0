# -*- coding: utf-8 -*-
# scripts/python/init.rpy
init python in v1FNaSR:
    class LocationCreateHook(BaseHook):
        def init(self):
            def _on_enter_escape(self, entity):
                cycle = require_system("cycle")
                if cycle.state != CycleState.RUNNING:
                    return
                if isinstance(entity, Player):
                    if TutorialObject.is_tutorial:
                        t_obj = TutorialObject()
                        tutorial_text_blocks[-1].start()
                        entity.get_element(PlayerElement.MOVING).block(t_obj)
                        entity.set_moving(False)
                        require_system("time").timer(lambda: main_executor.submit(screen_manager.hide_screen, "move"), 1)
                        require_system("time").timer(lambda: entity.move(require_system("location").require_location(12)), 9)
                        require_system("time").timer(lambda: entity.get_element(PlayerElement.MOVING).unblock(t_obj), 9)
                        return
                    require_system("night").finish(False)
                    cycle.request_transition("v1_quit_FNaSR")


            def _test_action_fn(location_id):
                pm = require_system("player")
                lm = require_system("location")
                pm.current_player.move(lm.require_location(1))

            def _test_condition_fn(location_id):
                return False, "Нельзя использовать\nпотому что ты тупой"


            self._locations = [
                # Локации с камерой.
                (
                    {
                        "location_id": 1,
                        "name": "площадь",
                        "image": "anim v1_ext_square_night_party_anim_FNaSR",
                        "loc_connections": [(2,2), (7,4), (9,7), (13,5), (14, 7), (17,6), (18,8)],
                    },
                    CameraInfo(1, (0.491, 0.411)),
                ),
                (
                    {
                        "location_id": 2,
                        "name": "медпункт",
                        "image": resources.images.bg["v1_ext_aidpost_night_FNaSR"],
                        "loc_connections": [(1,6), (3,2), (4,8), (18,7), (-9,1)],
                    },
                    CameraInfo(2, (0.528, 0.281), -57),
                ),
                (
                    {
                        "location_id": 3,
                        "name": "библиотека",
                        "image": resources.images.bg["v1_ext_library_night_FNaSR"],
                        "loc_connections": [(2,6), (4,7), (8,1), (18,7), (-8,1)],
                    },
                    CameraInfo(3, (0.6, 0.163), -21),
                ),
                (
                    {
                        "location_id": 4,
                        "name": "треугольный домик",
                        "image": resources.images.bg["v1_ext_house_of_mt_night_FNaSR"],
                        "loc_connections": [(3,3), (2,4), (18,6), (-1,1)],
                    },
                    CameraInfo(4, (0.485, 0.1622)),
                ),
                (
                    {
                        "location_id": 5,
                        "name": "спортплощадка",
                        "image": resources.images.bg["v1_ext_playground_night_FNaSR"],
                        "loc_connections": [(6,7)],
                    },
                    CameraInfo(5, (0.77, 0.475)),
                ),
                (
                    {
                        "location_id": 6,
                        "name": "пляж",
                        "image": resources.images.bg["v1_ext_beach_night_FNaSR"],
                        "loc_connections": [(5,3), (15,7)],
                    },
                    CameraInfo(6, (0.689, 0.511)),
                ),
                (
                    {
                        "location_id": 7,
                        "name": "столовая",
                        "image": resources.images.bg["v1_ext_dining_hall_away_night_FNaSR"],
                        "loc_connections": [(1,8), (13,5), (9,7), (15,3), (17,6), (-2,1)],
                    },
                    CameraInfo(7, (0.526, 0.45), 33, [-2]),
                ),
                (
                    {
                        "location_id": 8,
                        "name": "сцена",
                        "image": resources.images.bg["v1_ext_stage_normal_night_FNaSR"],
                        "loc_connections": [(3,5)],
                    },
                    CameraInfo(8, (0.582, 0.108)),
                ),
                (
                    {
                        "location_id": 9,
                        "name": "кружки",
                        "image": resources.images.bg["v1_ext_clubs_night_FNaSR"],
                        "loc_connections": [(12,7), (10,1), (14,2), (1,3), (7,3), (13,4), (17,5), (-4, 1)],
                    },
                    CameraInfo(9, (0.321, 0.456)),
                ),
                (
                    {
                        "location_id": 10,
                        "name": "муз-клуб",
                        "image": resources.images.bg["v1_ext_musclub_night_FNaSR"],
                        "loc_connections": [(11,1), (9,5), (14,4), (-5,1)],
                    },
                    CameraInfo(10, (0.3433, 0.304), -19),
                ),
                (
                    {
                        "location_id": 11,
                        "name": "лес",
                        "image": resources.images.bg["ext_path_night"],
                        "loc_connections": [(10,5), (-6,1)],
                    },
                    CameraInfo(11, (0.3, 0.174), -16),
                ),
                (
                    {
                        "location_id": 12,
                        "name": "остановка",
                        "image": resources.images.bg["v1_ext_camp_entrance_night_FNaSR"],
                        "loc_connections": [(9,3), (-11,7)],
                    },
                    CameraInfo(12, (0.218, 0.479)),
                ),
                (
                    {
                        "location_id": 13,
                        "name": "лодочная станция",
                        "image": resources.images.bg["v1_ext_boathouse_night_FNaSR"],
                        "loc_connections": [(1,1), (7,1), (9,8), (17,7), (22,5)],
                    },
                    CameraInfo(13, (0.498, 0.655), -7),
                ),
                (
                    {
                        "location_id": 14,
                        "name": "админ-корпус",
                        "image": resources.images.bg["v1_ext_admin_night_FNaSR"],
                        "loc_connections": [(1,3), (9,6), (10,8), (18,1)],
                    },
                    CameraInfo(14, (0.426, 0.37)),
                ),
                (
                    {
                        "location_id": 15,
                        "name": "склады",
                        "image": resources.images.bg["v1_ext_storage_night_FNaSR"],
                        "loc_connections": [(6,3), (7,7)],
                        "ambience": [(resources.sounds.ambient["electrical_panel"], True,)],
                    },
                    CameraInfo(15, (0.615, 0.445)),
                ),
                (
                    {
                        "location_id": 16,
                        "name": "старый корпус",
                        "image": resources.images.bg["v1_ext_old_building_night_FNaSR"],
                        "loc_connections": [(17,2), (-10,1)],
                    },
                    None # CameraInfo(16, (0.232, 0.955), 7),
                ),
                (
                    {
                        "location_id": 17,
                        "name": "южные домики",
                        "image": resources.images.bg["ext_houses_night"],
                        "loc_connections": [(16,6), (9,1), (1,2), (7,2), (13,3)],
                    },
                    CameraInfo(17, (0.385, 0.61), -42),
                ),
                (
                    {
                        "location_id": 18,
                        "name": "северные домики",
                        "image": resources.images.bg["ext_houses_reverse_night"],
                        "loc_connections": [(4,2), (14,5), (1,4), (2,3), (3,3)],
                    },
                    CameraInfo(18, (0.45, 0.25)),
                ),
                (
                    {
                        "location_id": 19,
                        "name": "o. ближний",
                        "image": resources.images.bg["ext_island_night"],
                        "loc_connections": [(13,1)],
                    },
                    None # CameraInfo(19, (0.45, 0.85), 15),
                ),
                (
                    {
                        "location_id": 20,
                        "name": "баня",
                        "image": resources.images.bg["ext_bathhouse_night"],
                        "loc_connections": [(-6,6)],
                    },
                    CameraInfo(20, (0.35, 0.1)),
                ),

                # Обычные локации.
                (
                    {
                        "location_id": -1,
                        "name": "внутрь тре-ого домика",
                        "image": resources.images.bg["R_int_mt_house_night_light"],
                        "door": Door(),
                        "bulb": Bulb(resources.images.bg["R_int_mt_house_night"]),
                        "loc_connections": [(4,5)],
                        "actions": (
                            ActionLocation("test_1", "Телепортироваться на площадь", _test_action_fn),
                            ActionLocation("test_2", "Просто тест", _test_action_fn, _test_condition_fn),
                        ),
                    },
                    None,
                ),
                (
                    {
                        "location_id": -2,
                        "name": "крыльцо столовой",
                        "image": resources.images.bg["ext_dining_hall_near_night"],
                        "loc_connections": [(7,5), (-3,1)],
                    },
                    None,
                ),
                (
                    {
                        "location_id": -3,
                        "name": "внутрь столовой",
                        "image": resources.images.bg["dining_hall_morning_on"],
                        "door": Door(),
                        "bulb": Bulb(resources.images.bg["dining_hall_morning"]),
                        "loc_connections": [(-2,5)],
                    },
                    None,
                ),
                (
                    {
                        "location_id": -4,
                        "name": "внутрь кружков",
                        "image": resources.images.bg["int_clubs_night_light"],
                        "door": Door(),
                        "bulb": Bulb(resources.images.bg["int_clubs_night"]),
                        "loc_connections": [(9,5)],
                    },
                    None,
                ),
                (
                    {
                        "location_id": -5,
                        "name": "внутрь муз-клуба",
                        "image": resources.images.bg["int_music_club_mattresses_night_lights_on"],
                        "bulb": Bulb(resources.images.bg["int_music_club_mattresses_night"]),
                        "loc_connections": [(10,5)],
                    },
                    None,
                ),
                (
                    {
                        "location_id": -6,
                        "name": "вглубь леса",
                        "image": resources.images.bg["ext_path2_night"],
                        "loc_connections": [(11,5), (-7,8), (20,2)],
                    },
                    None,
                ),
                (
                    {
                        "location_id": -7,
                        "name": "поляна",
                        "image": resources.images.bg["v1_ext_polyana_night_FNaSR"],
                        "loc_connections": [(-6,4)],
                    },
                    None,
                ),
                (
                    {
                        "location_id": -8,
                        "name": "внутрь библиотеки",
                        "image": resources.images.bg["int_library_night_light"],
                        "door": Door(),
                        "bulb": Bulb(resources.images.bg["int_library_night"]),
                        "loc_connections": [(3,5)],
                    },
                    None,
                ),
                (
                    {
                        "location_id": -9,
                        "name": "внутрь медпункта",
                        "image": resources.images.bg["int_aidpost_no_light_night_7dl_light"],
                        "door": Door(),
                        "bulb": Bulb(resources.images.bg["int_aidpost_no_light_night_7dl"]),
                        "loc_connections": [(2,5)],
                    },
                    None,
                ),
                (
                    {
                        "location_id": -10,
                        "name": "внутрь старого корпуса",
                        "image": resources.images.bg["int_old_building_night"],
                        "loc_connections": [(16,5)],
                    },
                    None,
                ),
                (
                    {
                        "location_id": -11,
                        "name": "дорога",
                        "image": resources.images.bg["ext_road_night2"],
                        "loc_connections": [(12,3),(-12,1)],
                    },
                    None,
                ),
                (
                    {
                        "location_id": -12,
                        "name": "убежать",
                        "image": "black",
                        "loc_connections": [(-11,5)],
                        "on_enter_fn": _on_enter_escape
                    },
                    None,
                ),
            ]

            self._camp_tablet_location_id = -1

            self._registered = []
            self._camp_tablet = None

        def __call__(self):
            self._registered[:] = []
            self._camp_tablet = None

            location_system = require_system("location")

            tablet_manager = require_system("tablet")

            camp_tablet = tablet_manager.create_tablet("camp")
            self._camp_tablet = camp_tablet

            for location_data, camera in self._locations:
                location = Location(**location_data)

                if camera is not None:
                    location.set_camera(camera)
                    camp_tablet.register(location.id)
                    location.create_camera_button(camp_tablet)

                location_system.register(location, _regenerate=False)

                self._registered.append(location.id)

            location_system.generate_connections()

            tablet_manager.move_tablet(camp_tablet, self._camp_tablet_location_id)
            camp_tablet._setattr("_location_id", self._camp_tablet_location_id)

        def handle_exception(self, exc):
            location_system = get_system("location")

            if location_system is None:
                log.write("LocationCreateHook | location_system не был зарегистрирован")
                return

            tablet_manager = get_system("tablet")

            if tablet_manager is not None and self._camp_tablet is not None:
                if tablet_manager.has_tablet(self._camp_tablet.tag):
                    tablet_manager.delete_tablet(self._camp_tablet.tag)

            for location_id in reversed(self._registered):
                if location_system.has_location(location_id):
                    location_system.unregister(location_id)

            self._camp_tablet = None
            self._registered[:] = []

    class NightCreateHook(BaseHook):
        def init(self):
            self._nights = 5
            self._start_location_id = -1
            self._callbacks = {}

        def __call__(self):
            ns = require_system("night")
            ns.register_night("tutorial", "Обучение", sequence=MAIN_SEQUENCE)
            for i in range(1, self._nights+1):
                ns.register_night(
                    "night_{}".format(i),
                    title="Ночь {}".format(i),
                    start_location_id=self._start_location_id,
                    sequence=MAIN_SEQUENCE
                )

            ns.register_night("night_6", title="6th Night", requires="night_5")
            ns.register_night("extra_shift", title="Ещё одна смена!", requires="night_5")
            ns.register_night("custom", title="Custom Night", requires="night_6")

        def handle_exception(self, exc):
            log.write("NightCreateHook | %s", exc)
            ns = get_system("night")
            if ns is None:
                return

            for i in range(1, self._nights+1):
                n = "night_{}".format(i)
                if ns.has_night(n):
                    ns.unregister(n)

    class EnemyCreateHook(BaseHook):
        def init(self):
            self._enemy_list = [
                {
                    "tag": "us",
                    "name": "Ульяна",
                    "sprite": "us angry pioneer",
                    "color": "#FF3200",
                    "nights_start": None, # 1,
                    "modules": [
                        lambda: EnemyMoveModule(-3),
                        lambda: EnemyAggressiveModule(EnemyScreamer("us angry pioneer")),
                        lambda: EnemyAttackModule(),
                        lambda: EnemySoundFootstepsModule(),
                    ]
                },
                {
                    "tag": "un",
                    "name": "Лена",
                    "sprite": "un evil_smile pioneer",
                    "color": "#B956FF",
                    "nights_start": None, # 2,
                    "modules": [
                        lambda: EnemyMoveModule(factors=BASE_ENEMY_MOVING_FACTORS+(FactorsMoveModule.factor_not_watch,), speed=0.8),
                        lambda: EnemyAggressiveModule(EnemyScreamer("un evil_smile pioneer")),
                        lambda: EnemySilentAttackModule(
                                    silent_locations={
                                        -1: SilentImageVariant(resources.images.Lena["R_int_mt_house_night_light_un"], resources.images.Lena["R_int_mt_house_night_un"]),
                                        -3: [
                                            SilentImageVariant(resources.images.Lena["dining_hall_morning_on_un"], resources.images.Lena["dining_hall_morning_un"], chance=50),
                                            SilentImageVariant(resources.images.Lena["dining_hall_morning_on_un2"], resources.images.Lena["dining_hall_morning_un2"], chance=50)
                                        ],
                                        -4: [
                                            SilentImageVariant(resources.images.Lena["int_clubs_night_light_un"], resources.images.Lena["int_clubs_night_un"], chance=50),
                                            SilentImageVariant(resources.images.Lena["int_clubs_night_light_un2"], resources.images.Lena["int_clubs_night_un2"], chance=50)
                                        ],
                                        -5: [
                                            SilentImageVariant(resources.images.Lena["int_music_club_mattresses_night_lights_on_un"], resources.images.Lena["int_music_club_mattresses_night_un"], chance=50),
                                            SilentImageVariant(resources.images.Lena["int_music_club_mattresses_night_lights_on_un2"], resources.images.Lena["int_music_club_mattresses_night_un2"], chance=50)
                                        ],
                                        -8: [
                                            SilentImageVariant(resources.images.Lena["int_library_night_light_un"], resources.images.Lena["int_library_night_un"], chance=50),
                                            SilentImageVariant(resources.images.Lena["int_library_night_light_un2"], resources.images.Lena["int_library_night_un2"], chance=50),
                                        ],
                                        -9: [
                                            SilentImageVariant(resources.images.Lena["med_un1"], resources.images.Lena["med_un2"], chance=50),
                                            SilentImageVariant(resources.images.Lena["med_un1_2"], resources.images.Lena["med_un2_2"], chance=50)
                                        ],
                                    }
                                ),
                    ]
                },
                {
                    "tag": "dv",
                    "name": "Алиса",
                    "sprite": "dv angry pioneer2",
                    "color": "#FFAA00",
                    "nights_start": None, # 3,
                    "modules": [
                        lambda: EnemyMoveModule(end_location_id=15),
                        lambda: EnemySabotageGeneratorModule(15),
                        lambda: EnemySignalButtonModule()
                    ]
                },
                {
                    "tag": "mi",
                    "name": "Мику",
                    "sprite": "mi angry pioneer",
                    "color": "#00DEFF",
                    "nights_start": None, # 5,
                    "modules": [
                        lambda: EnemyMoveModule(-5),
                        lambda: EnemyInteractiveModule(),
                        lambda: EnemyAgitationModule(),
                        lambda: EnemyPanicModule(),
                        lambda: EnemySoundFootstepsModule(steps_left=0),
                    ]
                },
                {
                    "tag": "sl",
                    "name": "Славя",
                    "sprite": "sl angry pioneer",
                    "color": "#FFD200",
                    "nights_start": None, # 4,
                    "modules": [
                        lambda: EnemyMoveModule(12),
                        lambda: EnemyAggressiveModule(EnemyScreamer("sl angry pioneer")),
                        lambda: EnemyAttackModule(),
                        lambda: EnemySoundFootstepsModule(),
                    ]
                },
                {
                    "tag": "sh",
                    "name": "Шурик",
                    "sprite": "sh rage",
                    "color": "#FFF226",
                    "nights_start": None, # 3,
                    "modules": [
                        lambda: EnemyMoveModule(-4),
                        lambda: EnemyBulbAggressiveModule(EnemyScreamer("sh rage")),
                        lambda: EnemySoundFootstepsModule(steps_left=0),
                    ]
                },
                {
                    "tag": "el",
                    "name": "Электроник",
                    "sprite": "el angry pioneer",
                    "color": "#FFFF00",
                    "nights_start": None, # 3,
                    "modules": [
                        lambda: EnemyMoveElementTriggerModule(
                            start_location_id=-4,
                            end_location_id=-4,
                            speed=2.0,
                            elements_triggers=[
                                EnemyElementTrigger(
                                    PlayerElement.BULB,
                                    lambda module, context, location: not EnemyElementTrigger.bulb_condition_fn(module, context, location),
                                    EnemyElementTrigger.bulb_handler_fn
                                )
                            ]
                        ),
                        lambda: EnemyAggressiveModule(EnemyScreamer("el angry pioneer"), safety_time=0.1)
                    ]
                },
                {
                    "tag": "mt",
                    "name": "Ольга",
                    "sprite": "mt angry pioneer",
                    "color": "#00b627",
                    "nights_start": None, # 5,
                    "invisible": True,
                    "modules": [
                        lambda: EnemyCallAggressiveModule(EnemyScreamer("mt angry pioneer", screamer_t=renpy.store.v1_olga_screamer_t_FNaSR))
                    ]
                },
                {
                    "tag": "uv", # TODO: может не брать логику из старого кода и придумать новую: она активна только когда игрок не в домике с дверью
                    "name": "Юля",
                    "sprite": "uv rage",
                    "color": "#40d000",
                    "nights_start": None, # 2,
                    "modules": [
                        lambda: EnemyMoveModule(),
                        lambda: EnemyAggressiveModule(EnemyScreamer("uv rage")),
                        lambda: EnemySoundFootstepsModule(),
                    ]
                },
                {
                    "tag": "mz",
                    "name": "Женя",
                    "sprite": "mz angry glasses pioneer",
                    "color": "#5481db",
                    "nights_start": None, # 4,
                    "invisible": True,
                    "modules": [
                        lambda: EnemyNoiseModule(
                            enemy_screamer=EnemyScreamer("mz angry glasses pioneer"),
                            spawn_location_id=3
                        )
                    ]
                },
                {
                    "tag": "cs", # TODO: или виола будет бегать за игроком когда он не в домике
                    "name": "Виола",
                    "sprite": "cs normal",
                    "color": "#8686e6",
                    "nights_start": None, # 5,
                    "modules": [
                        lambda: EnemyMoveModule(wait_door_open=True),
                        lambda: EnemyPanicModule(),
                        lambda: EnemyIgnoreModule()
                    ]
                },
                {
                    "tag": "pi",
                    "name": "Пионер",
                    "sprite": "pi normal",
                    "color": "#e60000",
                    "nights_start": None, # 5,
                    "modules": [
                        lambda: EnemyMoveModule(16),
                        lambda: EnemyQTEModule(),
                        lambda: EnemyQTEAttackModule(EnemyScreamer("pi normal")),
                        lambda: EnemySoundFootstepsModule(steps_left=0),
                    ]
                },
                {
                    "tag": "ge",
                    "name": "Генда",
                    "sprite": resources.images.other["genda_ebat"],
                    "color": "#494949",
                    "nights_start": None, # 1,
                    "invisible": True,
                    "modules": [
                        lambda: EnemyGendaModule(
                                enemy_screamer=EnemySimpleScreamer(
                                    sprite=build_image(resources.images.other["genda_ebat"], width=675, height=1080),
                                    sound_screamer=resources.sounds.sfx["genda_aaaaa"]
                                ),
                                spawn_location_id=1
                            )
                    ]
                },
            ]

        def __call__(self):
            def _debug_text(context):
                enemy = context.enemy
                info = [
                    "name: {}".format(enemy.name),
                    "modules: {}".format(len(enemy.modules)),
                    "sprite: {}".format(enemy.sprite_path),
                    "align: {}".format(enemy.align),
                    "nights start: {}".format(enemy.nights_start),
                    "special night: {}".format(enemy.special_night),
                    "location id: {}".format(enemy.current_location.id if enemy.current_location is not None else None),
                    "location name: {}".format(enemy.current_location.name if enemy.current_location is not None else None),
                ]
                return color_text("\n".join(info), enemy.color)

            def _debug_modules(context):
                info = []
                for m in context.enemy.modules:
                    info.append(color_text("={}=".format(type(m).__name__), "#8ab4ff"))
                    if m.error:
                        info.append(m.error)
                        continue
                    m_info = m.get_debug_list_texts(context.enemy.context)
                    for t in m_info:
                        info.append("-{}".format(t))
                return "\n".join(info)

            def _enemy_change_status(context):
                context.enemy.enabled = not context.enemy.enabled

            enemy_manager = require_system("enemy")
            for i, enemy_data in enumerate(self._enemy_list):
                try:
                    modules = enemy_data.pop("modules", list())
                    new_modules = [module() for module in modules]
                    enemy_data["modules"] = new_modules
                    enemy = enemy_manager.create_enemy(**enemy_data)
                except Exception:
                    log.error("Ошибка создания врага '{}'".format(enemy_data.get("tag")))
                else:
                    df = DebugFold(color_text(enemy.tag, enemy.color),
                        DebugIf(lambda context: context.enemy.enabled,
                            DebugSection(
                                DebugText(_debug_text),
                                DebugButton(lambda context: "disable enemy", _enemy_change_status, order=1),
                                DebugFold(
                                    "=== modules ===",
                                    DebugIf(
                                        lambda context: len(context.enemy.modules) > 0,
                                        DebugText(_debug_modules),
                                        DebugText(lambda context: "A fake enemy"),
                                    ),
                                order=2),
                            ),
                            DebugButton(lambda context: "enable enemy", _enemy_change_status)
                        ),
                    order=i)
                    df.context.enemy = enemy

                    debug.add_element(df, group="Enemy")

                    try:
                        enemy.update = timed(color_text("Enemy.{}.update".format(enemy.tag), enemy.color), budget=lambda: 1.0 / require_system("cycle").fps_controller.target_fps, log_every=require_system("cycle").fps_controller.target_fps)(enemy.update)
                    except:
                        log.error("error set timed for {}".format(enemy.tag))

        def handle_exception(self, exc):
            log.write("EnemyCreateHook | handle_exception: %s", exc)
        

    def _init_other():
        require_system("player").create_player("main")

    def _syka():
        ns = require_system("night")
        if ns.has_night("tutorial"):
            ns.mark_completed("tutorial")

    add_start_fn(LocationCreateHook(), once=True)
    add_start_fn(NightCreateHook(), once=True)
    add_start_fn(EnemyCreateHook(), once=True)
    add_start_fn(_init_other, once=True)
    add_start_fn(_syka, order=1, once=True)

    del _init_other
