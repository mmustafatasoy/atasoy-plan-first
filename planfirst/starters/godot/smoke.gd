extends SceneTree

func _initialize() -> void:
    var game=load("res://main.tscn").instantiate()
    root.add_child(game)
    game.action()
    game._physics_process(0.1)
    var at=game.angle
    game.toggle_pause()
    game._physics_process(0.1)
    assert(is_equal_approx(at,game.angle))
    game.action()
    game.target_angle=game.angle
    game._physics_process(0.01)
    assert(game.points==1)
    game.action()
    game._physics_process(0.2)
    assert(game.lane==1 and game.radius==264.0)
    for i in 3:
        game.target_lane=0
        game.target_angle=game.angle
        game._physics_process(0.01)
    assert(game.lives==0 and game.state==game.State.OVER)
    game.action()
    assert(game.points==0 and game.lives==3 and game.record==1)
    print("Orbit OK / score, pause, lane change, loss and restart")
    quit()
