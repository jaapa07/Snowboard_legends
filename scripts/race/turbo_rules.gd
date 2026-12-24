class_name TurboRules
extends RefCounted
## What pays turbo time in a race, as pure functions (tests/run_all.gd): tricks landed clean, riding in a rival's
## slipstream and pressing JUMP on "GO!". Humans and computer riders go through the same rules.

static func trick(t: RiderTuning, points: int, quality: String) -> float:
	## Seconds of turbo for a landed trick. Plain jumps and sloppy landings pay nothing; repeating the same trick
	## already lowers its points, so it also pays less turbo.
	if quality == "sloppy" or points < 90:
		return 0.0
	var b := clampf(points * 0.01 * t.trick_turbo_per_100, t.trick_turbo_min, t.trick_turbo_max)
	return b * (t.trick_turbo_perfect if quality == "perfect" else 1.0)

static func in_slipstream(t: RiderTuning, pos: Vector3, fwd: Vector3, speed: float, other_pos: Vector3, other_speed: float) -> bool:
	if speed < t.draft_min_speed or other_speed < t.draft_min_speed * 0.7:
		return false
	var d := other_pos - pos
	if absf(d.y) > 4.0:
		return false
	d.y = 0.0
	var ahead := d.dot(fwd)
	if ahead < t.draft_near or ahead > t.draft_far:
		return false
	return (d - fwd * ahead).length() < t.draft_width

static func start(t: RiderTuning, before_go: float) -> String:
	## before_go: seconds left until GO when JUMP was pressed (negative = after GO).
	if before_go > t.start_early:
		return "early"
	if before_go < -t.start_late:
		return "late"
	return "perfect" if absf(before_go) <= t.start_perfect else "good"

static func start_turbo(t: RiderTuning, quality: String) -> float:
	match quality:
		"perfect": return t.start_turbo_perfect
		"good": return t.start_turbo_good
	return 0.0
