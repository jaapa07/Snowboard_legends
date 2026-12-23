class_name PerfGuard
extends Node
## Automatic quality: watches the real frame rate during a race and trades 3D resolution (then heavy effects) for
## smoothness. The text/HUD is never scaled. The scale that worked is remembered for the next race.

const WINDOW := 1.5          ## seconds per measurement
const LOW_FPS := 48.0
const HIGH_FPS := 57.0
const STEP := 0.08
const MIN_SCALE := 0.45

var viewports: Array[SubViewport] = []
var cameras: Array = []
var track: TrackRuntime
var base_scale := 1.0
var scale := 1.0
var cut := 0                 ## 0 = full, 1 = no weather/glow/SSAO, 2 = no shadows either
var _t := -3.0               ## ignore the first seconds (loading, shader compilation)
var _n := 0
var _good := 0
var _start_fps := 0.0         ## frame rate when the current series of cuts began
var _drops := 0
var locked := false          ## lowering resolution does not help here (e.g. Low Power Mode caps the browser at 30)

static func wanted() -> bool:
	if DisplayServer.get_name() == "headless" or not bool(Save.settings().get("auto_quality", true)):
		return false
	var a := OS.get_cmdline_user_args()
	return not (a.has("--screenshot") or a.has("--benchmark"))   # evidence runs keep fixed settings

func setup(vps: Array[SubViewport], cams: Array, trk: TrackRuntime) -> void:
	viewports = vps; cameras = cams; track = trk
	base_scale = vps[0].scaling_3d_scale
	var known := float(Save.settings().get("auto_scale", 1.0))
	scale = clampf(base_scale * known, minf(MIN_SCALE, base_scale), base_scale)
	_apply()

func _process(delta: float) -> void:
	if delta > 0.5 or get_tree().paused:
		return   # a hitch or a background tab says nothing about steady speed
	_t += delta
	if _t < 0.0:
		return
	_n += 1
	if _t >= WINDOW:
		step(_n / _t)
		_t = 0.0; _n = 0

func step(fps: float) -> void:
	var lo := minf(MIN_SCALE, base_scale)
	if locked:
		return
	if fps < LOW_FPS:
		_good = 0
		if _drops == 0:
			_start_fps = fps
		_drops += 1
		if _drops > 3 and fps < _start_fps * 1.12:
			# three cuts and no gain: the screen is not the bottleneck, so give the sharpness back
			locked = true; scale = base_scale; cut = 1
			_apply()
			return
		if scale > lo + 0.001:
			scale = maxf(lo, scale - (STEP * 2.0 if fps < 30.0 else STEP))
		elif cut < 2:
			cut += 1
	elif fps >= HIGH_FPS:
		_good += 1; _drops = 0
		if _good >= 5 and scale < base_scale:   # climb back slowly so it never oscillates
			scale = minf(base_scale, scale + STEP * 0.5); _good = 0
	else:
		_good = 0
	_apply()

func _apply() -> void:
	for v in viewports:
		v.scaling_3d_scale = scale
	if cut >= 1:
		for c in cameras:
			for ch in c.get_children():
				if ch is GPUParticles3D:
					ch.emitting = false
		if track:
			for n in track.find_children("*", "WorldEnvironment", true, false):
				var e := (n as WorldEnvironment).environment
				e.glow_enabled = false; e.ssao_enabled = false; e.ssil_enabled = false
	if cut >= 2 and track:
		for n in track.find_children("*", "DirectionalLight3D", true, false):
			(n as DirectionalLight3D).shadow_enabled = false

func _exit_tree() -> void:
	if viewports.size() == 1 and base_scale > 0.0:
		Save.settings()["auto_scale"] = snappedf(scale / base_scale, 0.01)
