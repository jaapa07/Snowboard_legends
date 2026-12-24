extends Node
## Mix buses (Master/Music/SFX/Voice + limiter), music player with loop, pooled SFX voices.

const MAX_VOICES := 24
const BUSES: Array[String] = ["Master", "Music", "SFX", "Voice"]
var music: AudioStreamPlayer
var _pool: Array[AudioStreamPlayer] = []
var _cache: Dictionary = {}
var _current_music: String = ""
var ambience: AudioStreamPlayer          # quiet bed of the course (wind, birds, crowd...), under music and effects
var _amb_tween: Tween
var _tempo_tween: Tween

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	# All buses in one go: in the web version of Godot 4.4.1 add_bus() inserts the new bus in the wrong place, the master bus
	# loses its way to the speakers and the whole game is silent (checked with tools/audio_level.js).
	if AudioServer.bus_count < BUSES.size():
		AudioServer.bus_count = BUSES.size()
	for i in range(1, BUSES.size()):
		AudioServer.set_bus_name(i, BUSES[i])
		AudioServer.set_bus_send(i, &"Master")
	if AudioServer.get_bus_effect_count(0) == 0:
		var lim := AudioEffectHardLimiter.new()
		lim.ceiling_db = -0.5
		AudioServer.add_bus_effect(0, lim)
	music = AudioStreamPlayer.new()
	music.bus = "Music"
	add_child(music)
	ambience = AudioStreamPlayer.new()
	ambience.bus = "SFX"
	add_child(ambience)
	for i in 10:
		var p := AudioStreamPlayer.new()
		p.bus = "SFX"
		add_child(p)
		_pool.append(p)
	apply_volumes()

func apply_volumes() -> void:
	var s: Dictionary = Save.settings()
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Music"), linear_to_db(maxf(0.0001, float(s.music))))
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("SFX"), linear_to_db(maxf(0.0001, float(s.sfx))))
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Voice"), linear_to_db(maxf(0.0001, float(s.voice))))

func stream(name: String) -> AudioStream:
	if _cache.has(name):
		return _cache[name]
	var path := "res://assets/audio/sfx/%s.wav" % name
	var s: AudioStream = load(path) if ResourceLoader.exists(path) else null
	if s == null:
		push_warning("Audio: missing sfx " + name)
	_cache[name] = s
	return s

func play_music(path: String, fade: float = 0.6) -> void:
	if path == _current_music and music.playing:
		return
	_current_music = path
	music_tempo(1.0, 0.0)
	if not ResourceLoader.exists(path):
		push_warning("Audio: missing music " + path)
		music.stop()
		return
	var st := load(path) as AudioStream
	if st is AudioStreamOggVorbis:
		(st as AudioStreamOggVorbis).loop = true
	music.stream = st
	music.volume_db = -30.0
	music.play()
	create_tween().tween_property(music, "volume_db", 0.0, fade)

func stop_music() -> void:
	_current_music = ""
	music.stop()

func music_tempo(rate: float, seconds: float = 1.2) -> void:
	## Speeds the song up (tempo and pitch together): the last run feels faster.
	if _tempo_tween:
		_tempo_tween.kill()
	if seconds <= 0.0:
		music.pitch_scale = rate
		return
	_tempo_tween = create_tween()
	_tempo_tween.tween_property(music, "pitch_scale", rate, seconds)

func play_ambience(track_id: StringName, volume_db: float = -7.0) -> void:
	## Sound bed of a course, faded in. Another id (or &"") fades the present one out.
	var path := "res://assets/audio/ambience/%s.ogg" % track_id
	var st: AudioStream = load(path) if track_id != &"" and ResourceLoader.exists(path) else null
	if _amb_tween:
		_amb_tween.kill()
	if st != null and st == ambience.stream and ambience.playing:   # already on, or on its way out: back to full
		_amb_tween = create_tween()
		_amb_tween.tween_property(ambience, "volume_db", volume_db, 0.8)
		return
	if st == null:
		if ambience.playing:
			_amb_tween = create_tween()
			_amb_tween.tween_property(ambience, "volume_db", -50.0, 0.8)
			_amb_tween.tween_callback(ambience.stop)
		return
	if st is AudioStreamOggVorbis:
		(st as AudioStreamOggVorbis).loop = true
	ambience.stream = st
	ambience.volume_db = -40.0
	ambience.play()
	_amb_tween = create_tween()
	_amb_tween.tween_property(ambience, "volume_db", volume_db, 1.8)

func ui(name: String = "ui_move") -> void:
	play(name)

func play(name: String, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	var s := stream(name)
	if s == null:
		return
	for p in _pool:
		if not p.playing:
			p.stream = s; p.volume_db = volume_db; p.pitch_scale = pitch; p.play()
			return
	_pool[0].stop(); _pool[0].stream = s; _pool[0].play()

func play_3d(name: String, at: Node3D, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	## Spatialized one-shot for rival sounds. Total simultaneous 3D voices capped at MAX_VOICES.
	var s := stream(name)
	if s == null or at == null or not at.is_inside_tree():
		return
	if get_tree().get_nodes_in_group("sfx3d").size() >= MAX_VOICES:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = s; p.bus = "SFX"; p.volume_db = volume_db; p.pitch_scale = pitch
	p.unit_size = 12.0; p.max_distance = 120.0
	p.add_to_group("sfx3d")
	at.get_tree().current_scene.add_child(p)
	p.global_position = at.global_position
	p.finished.connect(p.queue_free)
	p.play()
