#!/usr/bin/env python3
"""Fixes the sound engine of the exported web page (Godot 4.4.1 "sample" playback). Run after every web export:

    python3 tools/patch_web.py builds/web/index.js

What the engine does out of the box, measured with tools/audio_web.js:
  * every sound that starts copies its whole decoded audio (a song = 28 MB, twice), and songs are never released;
  * looping sounds are rebuilt from scratch at the end of every turn: another copy, a gap, and the pitch falls back to 1;
  * a bus added while the game runs lands in the wrong place and cuts the master bus from the speakers (total silence);
  * bus effects do not exist, so nothing limits the sum of music and effects.
After the patch one decoded buffer is shared by everything that plays it, only the current song and ambience stay in memory and loops
are done by the browser itself; a compressor in front of the speakers stands in for the limiter. The script is safe to run twice and stops if the engine's code is not the one it knows."""
import sys

MARK = "/*snowboard-legends:sound*/"
EDITS = [
    # share the decoded buffer instead of copying it
    ("getAudioBuffer(){return this._duplicateAudioBuffer()}", "getAudioBuffer(){return this._audioBuffer}"),
    # native loops, in the first start and after a pause
    ("this._source.buffer=this.getSample().getAudioBuffer();this._addEndedListener();const bus=",
     "this._source.buffer=this.getSample().getAudioBuffer();this._source.loop=this.getSample().loopMode===\"forward\";this._addEndedListener();const bus="),
    ("this._source.buffer=this.getSample().getAudioBuffer();for(const sampleNodeBus of",
     "this._source.buffer=this.getSample().getAudioBuffer();this._source.loop=this.getSample().loopMode===\"forward\";this._syncPlaybackRate();for(const sampleNodeBus of"),
    # position kept across pauses, also for sounds that went round several times
    ("this.pauseTime=(GodotAudio.ctx.currentTime-this._sourceStartTime)/this.getPlaybackRate();",
     "this.pauseTime=((GodotAudio.ctx.currentTime-this._sourceStartTime)/this.getPlaybackRate())%this._source.buffer.duration;"),
    ("_unpause(){this._restart();this.isPaused=false;this.pauseTime=0}",
     "_unpause(){this._restart();this._sourceStartTime=GodotAudio.ctx.currentTime-this.pauseTime;this.isPaused=false;this.pauseTime=0}"),
    # a new song releases the previous one (longer than 20 s), a new ambience the previous ambience (10 to 20 s)
    ("const audioBuffer=GodotAudio.ctx.createBuffer(numberOfChannels,framesTotal,sampleRate);",
     "const kind=d=>d>20?2:d>10?1:0,mine=kind(framesTotal/sampleRate);if(mine>0){for(const s of Array.from(GodotAudio.samples.values())){"
     "if(s.id!==streamObjectId&&s._audioBuffer!=null&&kind(s._audioBuffer.duration)===mine)s.clear()}}"
     "const audioBuffer=GodotAudio.ctx.createBuffer(numberOfChannels,framesTotal,sampleRate);"),
    # AudioServer.add_bus() asks for position -1 = at the end, where create() has already put it
    ("if(index!==newBus.getId()){GodotAudio.Bus.move(newBus.getId(),index)}", "if(index>=0&&index!==newBus.getId()){GodotAudio.Bus.move(newBus.getId(),index)}"),
    ("this.getOutputNode().connect(GodotAudio.ctx.destination);return}",
     "if(!GodotAudio.limiter){const c=GodotAudio.limiter=GodotAudio.ctx.createDynamicsCompressor();c.threshold.value=-9;c.knee.value=6;c.ratio.value=16;"
     "c.attack.value=.002;c.release.value=.16;c.connect(GodotAudio.ctx.destination)}this.getOutputNode().connect(GodotAudio.limiter);return}"),
    ("audioBuffer.copyToChannel(new Float32Array(subLeft),0,0);audioBuffer.copyToChannel(new Float32Array(subRight),1,0);",
     "audioBuffer.copyToChannel(subLeft,0,0);audioBuffer.copyToChannel(subRight,1,0);"),
]


def main(path):
    s = open(path, encoding="utf-8").read()
    if MARK in s:
        print("patch_web: already applied")
        return 0
    for a, _ in EDITS:
        if s.count(a) != 1:
            print("patch_web: the engine's code changed, expected once, found %d times:\n  %s" % (s.count(a), a))
            return 1
    for a, b in EDITS:
        s = s.replace(a, b)
    open(path, "w", encoding="utf-8").write(MARK + s)
    print("patch_web: %d edits in %s" % (len(EDITS), path))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "builds/web/index.js"))
