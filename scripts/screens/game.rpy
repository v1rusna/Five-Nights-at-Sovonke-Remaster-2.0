# -*- coding: utf-8 -*-
# scripts/screens/game.rpy
screen V1BaseUIScreenFNaSR:
    key "K_a" action NullAction()
    key "K_ESCAPE" action Show("V1GameMenuSelectorFNaSR", transition=dspr)

screen V1InfoNightScreenFNaSR(player=None, night_system=None):
    default ns = night_system if night_system is not None else v1FNaSR.require_system("night")
    if player is None:
        $ player =  v1FNaSR.require_system("player").current_player
    if not player.is_open_tablet and ns.loaded is not None:
        text ns.loaded.title style "v1_text_24_style_FNaSR" xalign 1.0

screen V1MainGameInterfaceFNaSR:
    default viewport = v1FNaSR.ViewportManager.current()
    default xsize_button = int(viewport.scale_scalar(290))
    default ysize_button = int(viewport.scale_scalar(200))

    default bulb_keys = list(v1FNaSR.settings.key_map["bulb"])
    default door_keys = list(v1FNaSR.settings.key_map["door"])
    default move_start_keys = list(v1FNaSR.settings.key_map["move_start"])

    default ns = v1FNaSR.require_system("night")

    $ player = v1FNaSR.require_system("player").current_player

    add player.get_sees_image()
    
    use V1ShowEnemyFNaSR()
    if player.is_open_tablet and player.current_location.tablet.selected == player.current_location.id:
        add v1FNaSR.InitImages.security_guard xalign 0.5
    use V1InfoNightScreenFNaSR(player, ns)

    if not player.get_element(v1FNaSR.PlayerElement.ACTIONS).blocked and not player.is_moving and not player.is_open_tablet and (player.current_location.door is None or player.current_location.door.is_open):
        key "mouseup_3" action Show("V1ActionsFNaSR", transition=dspr)

    if not player.is_open_tablet and not player.is_moving and not player.get_element(v1FNaSR.PlayerElement.MOVING).blocked and not player.is_open_action:
        key move_start_keys action (Function(player.set_moving, True), Function(v1FNaSR.screen_manager.show_screen, "move"))
        if player.has_door:
            key move_start_keys action (Function(player.set_moving, True), Function(v1FNaSR.screen_manager.show_screen, "move"), Function(player.current_location.door.button.force_unclick))
        add v1FNaSR.DistanceButton(
            TextButton(
                "Переместиться",
                style="v1_move_location_button_FNaSR",
                text_style="v1_text_24_mod_button_FNaSR",
                clicked=(Function(player.set_moving, True), Function(v1FNaSR.screen_manager.show_screen, "move"))
            ),
            radius=200.0,
            opaque_radius=20.0,
            falloff=1.0
        ) align (0.5, -0.2)

    if not player.is_moving and player.has_door and not player.is_open_tablet and not player.is_open_action:
        if not player.get_element(v1FNaSR.PlayerElement.DOOR).blocked:
            for door_key in door_keys:
                key door_key action Function(player.current_location.door.button.keyboard_down)
                key "keyup_"+door_key action Function(player.current_location.door.button.keyboard_up)
            add (v1FNaSR.InitImages.ui_door_open if player.current_location.door.is_open else v1FNaSR.InitImages.ui_door_close) align (0.75, 0.9)
            if not player.is_rollback_panic:
                add player.current_location.door.button align (0.75, 1.0)
        text "Паника: "+player.get_panic_text() style "v1_text_24_style_FNaSR" align (0.9, 0.8)

    if not player.get_element(v1FNaSR.PlayerElement.BULB).blocked and not player.is_moving and player.has_bulb and not player.is_open_tablet and not player.is_open_action:
        key bulb_keys action Function(player.current_location.bulb.switch)
        button:
            align (0.25, 1.0)
            background None
            xsize xsize_button
            ysize ysize_button
            action Function(player.current_location.bulb.switch)
        imagebutton:
            align (0.25, 0.9)
            idle (v1FNaSR.InitImages.ui_bulb_on if player.current_location.bulb.is_on else v1FNaSR.InitImages.ui_bulb_off)

    if not player.get_element(v1FNaSR.PlayerElement.TABLET).blocked and player.has_tablet and not player.is_moving and not player.is_open_action:
        use V1TabletButtonScreenFNaSR(player)

screen V1TabletButtonScreenFNaSR(player):
    default viewport = v1FNaSR.ViewportManager.current()
    default xsize_tablet_button = int(viewport.scale_scalar(600))
    default ysize_tablet_button = int(viewport.scale_scalar(200))
    default tablet_keys = list(v1FNaSR.settings.key_map["tablet"])

    if player.current_location.tablet.out_battery:
        $ tablet_button_action = Function(v1FNaSR.audio.play, v1FNaSR.resources.sounds.sfx["error"], "sound")
    else:
        $ tablet_button_action = Function(v1FNaSR.Tools.switch_tablet, player)

    key tablet_keys action tablet_button_action
    button:
        align(0.5, 1.0)
        background None
        xsize xsize_tablet_button
        ysize ysize_tablet_button
        action tablet_button_action
    imagebutton:
        align (0.5, 0.9)
        idle v1FNaSR.InitImages.tablet_button

screen _v1_show_camera_map_screen_FNaSR(tablet_screen, state, player):
    if state == "show":
        timer 0.18 action [
            Hide("_v1_show_camera_map_screen_FNaSR"),
            Function(player.open_tablet),
            Show(tablet_screen),
            If(player.current_location.tablet.enabled_system, Function(v1FNaSR.audio.play, v1FNaSR.resources.sounds.sfx["camera_static_1_new"], "camera_static", fadein=0.1))
        ]
        add "anim v1_tablet_open_entire_FNaSR"
    else:
        on "show" action [
            Hide(tablet_screen),
            Function(player.close_tablet),
            Function(v1FNaSR.audio.stop, "camera_static", fadeout=0.1)
        ]
        timer 0.18 action [Hide("_v1_show_camera_map_screen_FNaSR")]
        add "anim v1_tablet_close_entire_FNaSR"

screen V1CameraMapScreenFNaSR:
    default player = v1FNaSR.require_system("player").current_player
    default tablet = player.current_location.tablet
    default location_system = player.current_location.location_system

    python:
        num_cam = location_system.get_location(tablet.selected).camera.num
        if len(num_cam) == 1:
            text_cam_num =  "CAM 0{}".format(num_cam)
        else:
            text_cam_num =  "CAM {}".format(num_cam)

    default viewport = v1FNaSR.ViewportManager.current()
    default game_time = v1FNaSR.require_system("time")

    default xsize_fixed_camera_map = int(viewport.scale_scalar(1500))
    default ysize_fixed_camera_map = int(viewport.scale_scalar(844))

    if tablet.starting or not tablet.enabled_system:
        add "black"
        add v1FNaSR.InitImages.tablet_button align (0.5, 0.9)

    if tablet.starting:
        text "{i}Запуск системы...{/i}" style "v1_text_24_style_FNaSR" align (0.5, 0.5) at v1_text_flicker_FNaSR()
    elif not tablet.enabled_system:
        text "{i}Планшет выключен{/i}" style "v1_text_24_style_FNaSR" align (0.5, 0.5)
        imagebutton:
            idle v1FNaSR.InitImages.tablet_enable_button.enable
            align(0.97, 0.95)
            activate_sound v1FNaSR.resources.sounds.ui["button_c"]
            action Function(tablet.start_system)
    else:
        imagebutton:
            idle v1FNaSR.InitImages.tablet_enable_button.disable
            align(0.97, 0.95)
            activate_sound v1FNaSR.resources.sounds.ui["button_c"]
            action [SetField(tablet, "enabled_system", False), Function(v1FNaSR.audio.stop, "camera_static", fadeout=0.1)]

        add v1FNaSR.InitImages.door_hold_vignette
        add "v1_C_static_entire_FNaSR" at v1_dynamic_camera_static_t_FNaSR()
        add v1FNaSR.InitImages.camera_frame

        add v1FNaSR.InitImages.lightning align (0.022, 0.038)
        text "{i}"+str(tablet.charge_percentage)+"%{/i}" style "v1_text_24_style_FNaSR" align (0.038, 0.035)
        # text "{i}"+str(tablet.charge_percentage)+"%{/i}" style "v1_text_24_style_FNaSR" align (0.024, 0.034)
        text game_time.get_time() style "v1_text_24_style_FNaSR" align (0.98, 0.034)
        text text_cam_num style "v1_text_24_style_FNaSR" align (0.024, 0.97)

        fixed:
            xsize xsize_fixed_camera_map
            ysize ysize_fixed_camera_map
            align(1.6, 1.8)

            add v1FNaSR.InitImages.camera_map.bg

            for location_id in tablet.registered_locations:
                $ location = location_system.get_location(location_id)
                if location is not None and location.camera is not None:
                    add location.ui_camera_button

screen V1MoveDirectionFNaSR(config, locations, player):
    python:
        _dx = (config.xanchor - 0.5) * 2.0
        _dy = (config.yanchor - 0.5) * 2.0
        _distance = v1FNaSR.Tools.get_move_animation_distance()

    frame:
        style "v1_move_direction_frame_FNaSR"
        background None
        xpos config.xpos
        ypos config.ypos
        xanchor config.xanchor
        yanchor config.yanchor
        at v1_move_direction_t_FNaSR(
            _dx, _dy, _distance,
            v1FNaSR.MOVE_SHOW_DURATION,
            v1FNaSR.MOVE_HIDE_DURATION
        )

        vbox:
            spacing 14
            xalign 0.5

            hbox:
                text config.arrow xalign 0.5
                text " " xalign 0.5
                text config.label style "v1_move_direction_label_FNaSR" xalign 0.5

            viewport:
                style "v1_move_direction_viewport_FNaSR"
                mousewheel True
                draggable True

                if len(locations) > 3:
                    scrollbars "vertical"
                else:
                    scrollbars None

                vbox:
                    spacing 10
                    xalign 0.5

                    for location in locations:
                        textbutton location.name:
                            style "v1_move_location_button_FNaSR"
                            text_style "v1_text_24_mod_button_FNaSR"
                            if not v1FNaSR.GlobalState.get("moving_animation", False):
                                action Function(
                                    v1FNaSR.screen_manager.hide_screen,
                                    "move",
                                    player=player,
                                    move_to=location,
                                    speed=1.5
                                )

screen V1MoveScreenFNaSR:
    zorder 10

    default move_stop_keys = list(v1FNaSR.settings.key_map["move_stop"])
    python:
        player = v1FNaSR.require_system("player").current_player
        location_system = player.current_location.location_system
        active_directions = v1FNaSR.Tools.get_active_directions(
            player,
            location_system
        )

    if not player.get_element(v1FNaSR.PlayerElement.MOVING).blocked:
        key move_stop_keys action (
            Function(player.set_moving, False),
            Function(v1FNaSR.screen_manager.hide_screen, "move")
        )
        add v1FNaSR.DistanceButton(
            TextButton(
                "Остановится",
                style="v1_move_location_button_FNaSR",
                text_style="v1_text_24_mod_button_FNaSR",
                clicked=(
                    Function(player.set_moving, False),
                    Function(v1FNaSR.screen_manager.hide_screen, "move")
                )
            ),
            radius=200.0,
            opaque_radius=20.0,
            falloff=1.0
        ) align (0.5, 0.5)

        for config, locations in active_directions:
            use V1MoveDirectionFNaSR(config, locations, player)

screen V1MovingAnotherLocationFNaSR(player, move_to, speed=1.0):
    default cycle = v1FNaSR.require_system("cycle")
    
    on "show" action Function(v1FNaSR.GlobalState.set, "moving_animation_speed", speed)
    
    timer 3.6 / speed action (Hide("V1MovingAnotherLocationFNaSR"), Function(v1FNaSR.GlobalState.set, "moving_animation", False))
    timer 3.3 / speed action (Function(v1FNaSR.screen_manager.show_screen, "move"), Function(v1FNaSR.audio.stop, "walk", fadeout=0.5))
    timer 1.8 / speed action (Function(player.move, move_to), Function(v1FNaSR.Tools.safe_call, cycle.call_in_cycle, v1FNaSR.EnemyMoveModule.generate_new_path_all_enemy, exceptions=(v1FNaSR.FNaSRCycleError,)))
    add player.get_sees_image() at v1_go_t_FNaSR(speed)
    fixed:
        at v1_go_t_FNaSR(speed)
        use V1ShowEnemyFNaSR()
    add move_to.parallax_image at v1_moving_location2_FNaSR(speed)
    fixed:
        at v1_moving_location2_FNaSR(speed)
        use V1ShowEnemyFNaSR()
    add "black" at v1_moving_black_FNaSR(speed)
    use V1InfoNightScreenFNaSR()

screen V1ShowEnemyFNaSR():
    for obj, align in v1FNaSR.EnemyVisualizer.iter_sees():
        $ ax, ay = align
        if isinstance(obj, v1FNaSR.Parallax):
            $ obj.content_align = (ax, ay)
            add obj
        else:
            add obj align(ax, ay)

screen V1ActionsFNaSR():
    default player = v1FNaSR.require_system("player").current_player
    default error_text = None

    key ["mouseup_3", "K_ESCAPE"] action Hide("V1ActionsFNaSR", transition=dspr)

    on "show" action SetField(player, "is_open_action", True)
    on "hide" action SetField(player, "is_open_action", False)

    vbox:
        text "Инвентарь:" style "v1_text_24_style_FNaSR"
        if not player.inventory:
            text "Пусто" style "v1_text_16_mod_button_FNaSR"
        else:
            for tag, quantity in player.inventory.get_items():
                $ item = player.inventory.get_item(tag)
                text "({}) ".format(quantity) + item.name style "v1_text_16_mod_button_FNaSR"

    if error_text is not None:
        text error_text align(0.9, 0.9) style "v1_text_16_mod_button_FNaSR" text_align 0.5

    vbox align(0.5, 0.5):
        $ global_actions = v1FNaSR.GlobalActions.get_visible_action_items()
        $ actions = player.current_location.get_actions()
        text "Действия локации" style "v1_text_24_style_FNaSR"
        if not actions and not global_actions:
            text "Нет доступных действий" style "v1_text_16_mod_button_FNaSR" xalign 0.5
        else:
            for tag, data in global_actions:
                $ is_c, e_t = v1FNaSR.GlobalActions.condition(tag)

                if is_c:
                    textbutton data[0]:
                        style "v1_move_location_button_FNaSR"
                        text_style "v1_text_16_mod_button_FNaSR"
                        text_xalign 0.5
                        text_text_align 0.5
                        xalign 0.5
                        action Function(v1FNaSR.GlobalActions.start_if_condition, tag)
                else:
                    textbutton data[0]:
                        sensitive True
                        style "v1_move_location_button_FNaSR"
                        text_style "v1_text_16_mod_button_FNaSR"
                        text_xalign 0.5
                        text_text_align 0.5
                        xalign 0.5
                        hovered SetScreenVariable("error_text", e_t)
                        unhovered SetScreenVariable("error_text", None)
                        action NullAction()

            for loc_action in actions:
                $ is_condition, error_t = loc_action.condition(player.current_location.id)

                if is_condition:
                    textbutton loc_action.name:
                        style "v1_move_location_button_FNaSR"
                        text_style "v1_text_16_mod_button_FNaSR"
                        text_xalign 0.5
                        text_text_align 0.5
                        xalign 0.5
                        action Function(loc_action.safe_call, player.current_location.id)
                else:
                    textbutton loc_action.name:
                        sensitive True
                        style "v1_move_location_button_FNaSR"
                        text_style "v1_text_16_mod_button_FNaSR"
                        text_xalign 0.5
                        text_text_align 0.5
                        xalign 0.5
                        hovered SetScreenVariable("error_text", error_t)
                        unhovered SetScreenVariable("error_text", None)
                        action NullAction()

screen V1ProgressBarFNaSR(current_value_fn, stop_fn=None, stop_text="Стоп", update_time=0.033):
    timer update_time repeat True action Function(renpy.restart_interaction)

    add v1FNaSR.InitImages.door_hold_vignette
    if v1FNaSR.ViewportManager.is_initialized():
        default viewport = v1FNaSR.ViewportManager.current()
        default width = int(round(viewport.scale_scalar(1920)))
        default height = int(round(viewport.scale_scalar(20)))
    else:
        default width = 1920
        default height = 20

    if stop_fn is not None:
        textbutton stop_text:
            align(0.5, 0.5)
            style "v1_move_location_button_FNaSR"
            text_style "v1_text_24_mod_button_FNaSR"
            action Function(stop_fn)

    use v1_center_progress(current_value_fn(), width=width, height=height)

screen v1_center_progress(value, width=600, height=20):
    $ value = max(0.0, min(100.0, float(value)))

    $ half_width = width // 2
    $ fill_width = int(half_width * value / 100.0)

    fixed:
        xsize width
        ysize height

        add Solid("#333333") xsize width ysize height
        add Solid("#d3d3d3") xsize fill_width ysize height xpos (width - fill_width)
        add Solid("#d3d3d3") xsize fill_width ysize height xpos 0

