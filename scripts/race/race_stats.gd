class_name RaceStats
extends RefCounted
## Counts what the save's owner (the first human) did in this race, from the rider and race signals.
## Feeds the missions (Missions.apply) and the results screen.

signal changed(stat: String)

var rider: RiderController
var race: RaceManager
var v := {"finish": 0, "tricks": 0, "coins": 0, "powers": 0, "turbos": 0, "starts": 0, "grabs": 0, "top2": 0, "crystals": 0, "hits": 0,
	"drafts": 0, "wins": 0, "flakes": 0, "best_trick": 0, "clean": 0, "grinds": 0, "points": 0, "cups": 0, "signatures": 0, "spin": 0, "falls": 0}
var _coins := 0

func setup(rm: RaceManager, r: RiderController) -> void:
	race = rm
	rider = r
	_coins = r.race_coins
	r.trick_landed.connect(_on_trick)
	r.coins_changed.connect(_on_coins)
	r.crashed.connect(func(_r): _add("falls"))
	r.turbo_gained.connect(_on_turbo)
	rm.start_judged.connect(func(rr, q: String):
		if rr == rider and q in ["good", "perfect"]:
			_add("starts"))
	rm.items.item_event.connect(_on_item)

func watch_pickups(sp: SpecialPickups) -> void:
	sp.collected.connect(func(rr, kind: String):
		if rr == rider and kind == "flake":
			_add("flakes"))

func _add(k: String, n: int = 1) -> void:
	v[k] = int(v[k]) + n
	changed.emit(k)

func _best(k: String, n: int) -> void:
	if n > int(v[k]):
		v[k] = n
		changed.emit(k)

func _on_trick(r: RiderController, _label: String, points: int, _coins_won: int, quality: String) -> void:
	# emitted before the rider clears its air state, so the jump can still be read here
	if quality == "sloppy":
		return
	_add("tricks")
	_best("best_trick", points)
	_best("points", r.trick_points_total)
	if r.sig_done:
		_add("signatures")
	else:
		_best("spin", int(round(absf(rad_to_deg(r.spin_angle)) / 180.0)) * 180)
	if r.grab_time > 0.3:
		_add("grabs")
	if r.did_grind:
		_add("grinds")

func _on_coins(_r: RiderController, coins: int) -> void:
	if coins > _coins:   # spending at a box is not a loss for the "collect coins" goals
		_add("coins", coins - _coins)
	_coins = coins

func _on_turbo(_r: RiderController, kind: String, _sec: float) -> void:
	match kind:
		"trick": _add("turbos")
		"draft": _add("drafts")
		"crystal": _add("crystals")

func _on_item(r: RiderController, kind: String, _item: StringName) -> void:
	if r != rider:
		return
	if kind == "used":
		_add("powers")
	elif kind == "hit":
		_add("hits")

func final() -> Dictionary:
	## Adds what is only known at the end (place, clean run, cup finished).
	var out := v.duplicate()
	if rider.finished and rider.finish_time > 0.0:
		out.finish = 1
		out.clean = 1 if int(v.falls) == 0 else 0
		if race.riders.size() > 1:
			out.wins = 1 if rider.place == 1 else 0
			out.top2 = 1 if rider.place <= 2 else 0
		if race.mode == Game.Mode.GRAND_PRIX and Game.is_cup_last_race():
			out.cups = 1
	return out
