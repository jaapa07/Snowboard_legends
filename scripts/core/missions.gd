class_name Missions
extends RefCounted
## Goals that run alongside every mode: three at a time, each paying credits; finishing them raises the player's rank.
## Pure rules over the save profile (no nodes), so everything here is unit tested. Numbers come from RaceStats.

const ACTIVE := 3
const RANK_BONUS := 100   ## credits on each promotion

## stat -> icon, "sum" adds up over races / "best" has to happen inside one race, texts (one, many) in PT and EN
const KINDS := {
	"finish": {"icon": UiShapes.G.FLAG, "sum": true, "pt": ["Termine uma corrida", "Termine %d corridas"], "en": ["Finish a race", "Finish %d races"]},
	"tricks": {"icon": UiShapes.G.STAR, "sum": true, "pt": ["Acerte uma manobra", "Acerte %d manobras"], "en": ["Land a trick", "Land %d tricks"]},
	"coins": {"icon": UiShapes.G.COIN, "sum": true, "pt": ["Pegue uma moeda", "Pegue %d moedas"], "en": ["Collect a coin", "Collect %d coins"]},
	"powers": {"icon": UiShapes.G.BURST, "sum": true, "pt": ["Use um poder", "Use %d poderes"], "en": ["Use a power", "Use %d powers"]},
	"turbos": {"icon": UiShapes.G.BOLT, "sum": true, "pt": ["Ganhe turbo com uma manobra", "Ganhe turbo com manobras %d vezes"], "en": ["Earn turbo from a trick", "Earn turbo from tricks %d times"]},
	"starts": {"icon": UiShapes.G.CLOCK, "sum": true, "pt": ["Faça uma boa largada (PULAR no VAI!)", "Faça %d boas largadas"], "en": ["Get a good start (JUMP on GO!)", "Get %d good starts"]},
	"grabs": {"icon": UiShapes.G.GRAB, "sum": true, "pt": ["Agarre a prancha no ar", "Agarre a prancha no ar %d vezes"], "en": ["Grab the board in the air", "Grab the board in the air %d times"]},
	"top2": {"icon": UiShapes.G.PEOPLE, "sum": true, "pt": ["Chegue entre os 2 primeiros", "Chegue entre os 2 primeiros %d vezes"], "en": ["Finish in the top 2", "Finish in the top 2 %d times"]},
	"crystals": {"icon": UiShapes.G.BOLT, "sum": true, "pt": ["Passe por um cristal de impulso", "Passe por %d cristais de impulso"], "en": ["Hit a speed crystal", "Hit %d speed crystals"]},
	"hits": {"icon": UiShapes.G.TARGET, "sum": true, "pt": ["Acerte um rival com um poder", "Acerte rivais com poderes %d vezes"], "en": ["Hit a rival with a power", "Hit rivals with powers %d times"]},
	"drafts": {"icon": UiShapes.G.WIND, "sum": true, "pt": ["Pegue o vácuo de um rival", "Pegue o vácuo de rivais %d vezes"], "en": ["Slipstream a rival", "Slipstream rivals %d times"]},
	"wins": {"icon": UiShapes.G.TROPHY, "sum": true, "pt": ["Vença uma corrida", "Vença %d corridas"], "en": ["Win a race", "Win %d races"]},
	"flakes": {"icon": UiShapes.G.STAR, "sum": true, "pt": ["Pegue um floco dourado", "Pegue %d flocos dourados"], "en": ["Find a golden flake", "Find %d golden flakes"]},
	"best_trick": {"icon": UiShapes.G.STAR, "sum": false, "pt": ["", "Faça uma manobra de %d pontos"], "en": ["", "Land a %d-point trick"]},
	"clean": {"icon": UiShapes.G.CHECK, "sum": true, "pt": ["Termine uma corrida sem cair", "Termine %d corridas sem cair"], "en": ["Finish a race without falling", "Finish %d races without falling"]},
	"grinds": {"icon": UiShapes.G.BOARD, "sum": true, "pt": ["Deslize em um corrimão", "Deslize em %d corrimãos"], "en": ["Grind a rail", "Grind %d rails"]},
	"points": {"icon": UiShapes.G.STAR, "sum": false, "pt": ["", "Some %d pontos de manobra em uma corrida"], "en": ["", "Score %d trick points in one race"]},
	"cups": {"icon": UiShapes.G.TROPHY, "sum": true, "pt": ["Complete uma copa", "Complete %d copas"], "en": ["Complete a cup", "Complete %d cups"]},
	"signatures": {"icon": UiShapes.G.FLIP, "sum": true, "pt": ["Faça a manobra-assinatura do piloto", "Faça %d manobras-assinatura"], "en": ["Land your signature trick", "Land %d signature tricks"]},
	"spin": {"icon": UiShapes.G.SPIN, "sum": false, "pt": ["", "Gire %d graus em um só salto"], "en": ["", "Spin %d degrees in one jump"]},
}

## First missions teach the game in order; later ones ask for more. After the last one the list repeats with bigger numbers.
const QUEUE := [
	["finish", 1, 40], ["tricks", 3, 40], ["coins", 40, 40], ["powers", 2, 40], ["turbos", 3, 50], ["starts", 1, 50],
	["grabs", 3, 50], ["top2", 1, 60], ["crystals", 4, 50], ["hits", 2, 60], ["drafts", 2, 60], ["wins", 1, 80],
	["flakes", 3, 60], ["best_trick", 500, 70], ["clean", 1, 80], ["grinds", 3, 70], ["points", 1500, 80], ["cups", 1, 120],
	["coins", 200, 80], ["signatures", 2, 90], ["spin", 720, 90], ["hits", 8, 90], ["wins", 3, 120], ["best_trick", 1000, 110],
]
const LOOP_FROM := 2          ## the "finish a race" and first trick lessons are not repeated
const BEST_CAP := {"spin": 720, "best_trick": 1600, "points": 6000}

const RANKS := [
	[0, "Novato", "Rookie"], [3, "Aprendiz", "Apprentice"], [7, "Radical", "Shredder"], [12, "Veterano", "Veteran"],
	[18, "Profissional", "Pro"], [25, "Mestre", "Master"], [35, "Lenda", "Legend"],
]

static func entry(i: int) -> Dictionary:
	## Mission number i of the endless list: {stat, need, reward}.
	if i < QUEUE.size():
		var q: Array = QUEUE[maxi(i, 0)]
		return {"stat": String(q[0]), "need": int(q[1]), "reward": int(q[2])}
	var span := QUEUE.size() - LOOP_FROM
	var k := i - QUEUE.size()
	var b: Array = QUEUE[LOOP_FROM + k % span]
	var cycle := k / span + 1
	var stat := String(b[0])
	var need: int
	if KINDS[stat].sum:
		need = int(ceilf(int(b[1]) * (1.5 + 0.5 * cycle)))
	else:
		need = mini(int(snappedf(int(b[1]) * (1.0 + 0.25 * cycle), 90.0 if stat == "spin" else 50.0)), int(BEST_CAP[stat]))
	return {"stat": stat, "need": need, "reward": mini(int(b[2]) + 20 * cycle, 200)}

static func text(i: int, lang: String) -> String:
	var e := entry(i)
	var forms: Array = KINDS[e.stat]["en" if lang == "en" else "pt"]
	return String(forms[0]) if int(e.need) == 1 else String(forms[1]) % int(e.need)

static func icon(i: int) -> int:
	return int(KINDS[entry(i).stat].icon)

static func state(profile: Dictionary) -> Dictionary:
	## The profile's mission record, repaired when missing or damaged: {active: [{i, have}], next, done}.
	var m: Dictionary = profile.get("missions", {}) if profile.get("missions", {}) is Dictionary else {}
	m["next"] = maxi(0, int(m.get("next", 0)))
	m["done"] = maxi(0, int(m.get("done", 0)))
	var act: Array = []
	for a in (m.get("active", []) if m.get("active", []) is Array else []):
		if a is Dictionary and a.has("i") and act.size() < ACTIVE:
			act.append({"i": maxi(0, int(a.i)), "have": maxi(0, int(a.get("have", 0)))})
	m["active"] = act
	profile["missions"] = m
	_refill(m)
	return m

static func _refill(m: Dictionary) -> void:
	## Tops the active list up to three; never two missions about the same thing at once.
	var act: Array = m.active
	while act.size() < ACTIVE:
		var i := int(m.next)
		m.next = i + 1
		var stat := String(entry(i).stat)
		if act.any(func(a): return String(entry(int(a.i)).stat) == stat):
			continue
		act.append({"i": i, "have": 0})

static func progress(a: Dictionary, stats: Dictionary) -> int:
	## Value of an active mission once this race's numbers are counted.
	var e := entry(int(a.i))
	var v := int(stats.get(e.stat, 0))
	return mini(int(e.need), int(a.have) + v if KINDS[e.stat].sum else maxi(int(a.have), v))

static func apply(profile: Dictionary, stats: Dictionary) -> Dictionary:
	## Counts one race. Returns {rows: [{i, before, after, need, reward, done}], credits, rank_before, rank_after}.
	var m := state(profile)
	var rep := {"rows": [], "credits": 0, "rank_before": rank(int(m.done)).index, "rank_after": 0}
	var left: Array = []
	for a in m.active:
		var e := entry(int(a.i))
		var after := progress(a, stats)
		var done := after >= int(e.need)
		rep.rows.append({"i": int(a.i), "before": int(a.have), "after": after, "need": int(e.need), "reward": int(e.reward), "done": done})
		if done:
			rep.credits += int(e.reward)
			m.done = int(m.done) + 1
		else:
			a.have = after if KINDS[e.stat].sum else 0   # "in one race" goals start over in the next race
			left.append(a)
	m.active = left
	_refill(m)
	rep.rank_after = rank(int(m.done)).index
	rep.credits += RANK_BONUS * (int(rep.rank_after) - int(rep.rank_before))
	return rep

static func rank(done: int, lang: String = "pt") -> Dictionary:
	## {index, name, from, to, last}: to = missions needed for the next rank (same as from on the last one).
	var k := 0
	for r in RANKS.size():
		if done >= int(RANKS[r][0]):
			k = r
	var last := k == RANKS.size() - 1
	return {"index": k, "name": String(RANKS[k][2 if lang == "en" else 1]), "from": int(RANKS[k][0]), "to": int(RANKS[k][0] if last else RANKS[k + 1][0]), "last": last}
