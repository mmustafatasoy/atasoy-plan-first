extends Node2D
## A two-lane orbit collecting game. All visuals are drawn locally.

enum State { READY, RUNNING, PAUSED, OVER }
const CENTER := Vector2(360, 535)
const TRACKS := [171.0, 264.0]
const GOLD := Color("ffcd68")
const GREEN := Color("99f7c6")
const INK := Color("123236")
const CREAM := Color("fff2d9")
const PAUSE_BOX := Rect2(498, 43, 187, 72)
const LANGUAGE_BOX := Rect2(35, 43, 93, 72)
var state := State.READY
var lane := 0
var radius: float = TRACKS[0]
var angle := 0.0
var target_lane := 1
var target_angle := 0.0
var points := 0
var lives := 3
var record := 0
var turkish := true
var flash := 0.0
var burst := Vector2.ZERO
var collected := false

func _ready() -> void:
    queue_redraw()

func label(tr: String, en: String) -> String:
    return tr if turkish else en

func begin() -> void:
    lane = 0
    radius = TRACKS[0]
    angle = -PI / 2.0
    points = 0
    lives = 3
    flash = 0.0
    target_lane = 0
    target_angle = angle + PI
    state = State.RUNNING

func action() -> void:
    match state:
        State.READY, State.OVER:
            begin()
        State.PAUSED:
            state = State.RUNNING
        State.RUNNING:
            lane = 1 - lane
    queue_redraw()

func toggle_pause() -> void:
    if state == State.RUNNING:
        state = State.PAUSED
    elif state == State.PAUSED:
        state = State.RUNNING
    queue_redraw()

func _notification(what: int) -> void:
    if what == NOTIFICATION_APPLICATION_FOCUS_OUT and state == State.RUNNING:
        toggle_pause()

func tap(at: Vector2) -> void:
    if LANGUAGE_BOX.has_point(at):
        turkish = not turkish
        queue_redraw()
    elif PAUSE_BOX.has_point(at) and state in [State.RUNNING, State.PAUSED]:
        toggle_pause()
    else:
        action()

func _input(event: InputEvent) -> void:
    if event is InputEventScreenTouch and event.pressed:
        tap(event.position)
    elif event is InputEventMouseButton and event.device != InputEvent.DEVICE_ID_EMULATION:
        if event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
            tap(event.position)
    elif event is InputEventKey and event.pressed and not event.echo:
        if event.keycode in [KEY_ENTER, KEY_SPACE]:
            action()
        elif event.keycode in [KEY_P, KEY_ESCAPE]:
            toggle_pause()

func _physics_process(delta: float) -> void:
    if state != State.RUNNING:
        return
    flash = maxf(0.0, flash - delta)
    radius = move_toward(radius, TRACKS[lane], 730.0 * delta)
    angle += delta * minf(3.25, 1.26 + points * 0.07)
    if angle >= target_angle:
        burst = CENTER + Vector2.from_angle(target_angle) * TRACKS[target_lane]
        collected = absf(radius - TRACKS[target_lane]) < 31.0
        if collected:
            points += 1
            record = maxi(points, record)
        else:
            lives -= 1
            if lives == 0:
                state = State.OVER
        flash = 0.32
        target_angle += randf_range(2.15, 3.35)
        target_lane = randi_range(0, 1)
    queue_redraw()

func text_at(s: String, y: float, size: int, color: Color = CREAM, left := 0.0, width := 720.0) -> void:
    draw_string(ThemeDB.fallback_font, Vector2(left, y), s, HORIZONTAL_ALIGNMENT_CENTER, width, size, color)

func _draw() -> void:
    for i in 82:
        draw_circle(Vector2((i * 103 + 31) % 717, (i * i * 37 + 42) % 1079), 1.0 + i % 3, Color(0.6,0.8,0.72,0.27))
    draw_rect(LANGUAGE_BOX, INK)
    text_at(label("EN","TR"), 89, 27, GREEN, 35, 93)
    if state in [State.RUNNING, State.PAUSED]:
        draw_rect(PAUSE_BOX, INK)
        text_at(label("Duraklat","Pause") if state == State.RUNNING else label("Devam","Resume"), 89, 25, GREEN, 498, 187)
    text_at(label("YÖRÜNGE","ORBIT"), 99, 41)
    text_at(label("Rekor  ","Best  ") + str(record), 165, 28, GREEN)
    for n in 3:
        draw_circle(Vector2(320 + n * 40, 219), 11, GOLD if n < lives else INK)
    for r in TRACKS:
        draw_arc(CENTER, r, 0, TAU, 144, Color("487779"), 4, true)
    draw_circle(CENTER, 107, INK)
    draw_circle(CENTER + Vector2(-21,-15), 76, Color("1a4745"))
    text_at(str(points), 559, 76)
    var goal: Vector2 = CENTER + Vector2.from_angle(target_angle) * TRACKS[target_lane]
    draw_circle(goal, 30, Color(1.0,0.82,0.35,0.2))
    draw_colored_polygon(PackedVector2Array([goal+Vector2(0,-23),goal+Vector2(17,0),goal+Vector2(0,23),goal+Vector2(-17,0)]), GOLD)
    for j in range(13,0,-1):
        draw_circle(CENTER + Vector2.from_angle(angle-j*0.026)*radius, 15-j, Color(0.5,1,0.74,0.62-j*0.04))
    draw_circle(CENTER + Vector2.from_angle(angle)*radius, 17, GREEN)
    if flash > 0:
        draw_arc(burst, 22.0+(0.32-flash)*130, 0.0, TAU, 40, GREEN if collected else Color("ff806b"), 4.0)
    var note = label("Dokun ve yörünge değiştir","Tap to switch tracks")
    if state == State.READY:
        note = label("Başlamak için dokun","Tap to start")
    elif state == State.PAUSED:
        note = label("Mola • devam etmek için dokun","Paused • tap to resume")
    elif state == State.OVER:
        note = label("Tur bitti • tekrar dokun","Round over • tap to retry")
    text_at(note, 907, 34, GOLD)
    text_at(label("Sarı taşları topla. Üç kaçırma hakkın var.","Collect the gold. Three misses end the run."),965,25)
    text_at(label("Boşluk • geçiş     P • duraklat","Space • switch     P • pause"),1011,22,GREEN)
