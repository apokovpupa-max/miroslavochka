#!/usr/bin/env python3
"""Render five ~3-minute lullabies from public-domain/traditional melodies."""
import os, subprocess, tempfile
from mido import MidiFile, MidiTrack, Message, MetaMessage, bpm2tempo

os.makedirs("audio", exist_ok=True)
# Each melody is a traditional/public-domain tune, transcribed as a single clear lead line.
# Notes are MIDI pitches; durations are beats in gentle 3/4.
TUNES = [
 ("lullaby-1", "Brahms Wiegenlied", 62, 0, [
  (64,1),(64,1),(67,1),(64,1),(64,1),(67,1),(64,1),(67,1),(72,1),(71,1),(69,1),(69,1),(67,2),
  (62,1),(64,1),(65,1),(62,1),(62,1),(64,1),(65,1),(62,1),(65,1),(71,1),(69,1),(67,1),(71,1),(72,2),
  (72,1),(72,1),(72,1),(69,1),(65,1),(67,1),(64,1),(72,1),(65,1),(67,1),(69,1),(67,1),(72,2)
 ]),
 ("lullaby-2", "Rock-a-bye Baby", 60, 10, [
  (67,2),(64,1),(64,2),(65,1),(62,2),(62,1),(60,2),(64,1),(67,2),(67,1),(65,2),(64,1),(62,2),(60,2),
  (67,2),(64,1),(64,2),(65,1),(62,2),(62,1),(60,2),(64,1),(67,2),(69,1),(67,2),(65,1),(64,2),(62,2)
 ]),
 ("lullaby-3", "Twinkle Twinkle", 64, 0, [
  (60,1),(60,1),(67,1),(67,1),(69,1),(69,1),(67,2),(65,1),(65,1),(64,1),(64,1),(62,1),(62,1),(60,2),
  (67,1),(67,1),(65,1),(65,1),(64,1),(64,1),(62,2),(67,1),(67,1),(65,1),(65,1),(64,1),(64,1),(62,2),
  (60,1),(60,1),(67,1),(67,1),(69,1),(69,1),(67,2),(65,1),(65,1),(64,1),(64,1),(62,1),(62,1),(60,2)
 ]),
 ("lullaby-4", "Hush Little Baby", 58, 0, [
  (60,1),(60,1),(64,1),(67,2),(67,1),(69,1),(67,2),(64,1),(62,1),(62,1),(64,1),(65,2),(65,1),(64,1),(62,2),
  (60,1),(60,1),(64,1),(67,2),(67,1),(69,1),(67,2),(64,1),(62,1),(62,1),(64,1),(65,2),(64,1),(62,1),(60,2)
 ]),
 ("lullaby-5", "All Through the Night", 60, 48, [
  (65,2),(65,1),(69,1),(67,1),(65,1),(64,1),(62,2),(60,1),(62,1),(64,1),(65,2),(67,1),(69,2),(67,1),(65,2),
  (64,1),(65,1),(67,2),(65,1),(64,1),(62,2),(60,1),(62,1),(64,1),(65,2),(64,1),(62,2),(60,2)
 ]),
 ( "lullaby-6", "Лунный сад", 56, 0, [
  (60,2),(64,1),(67,2),(69,1),(67,2),(64,2),(62,2),(60,2),
  (57,2),(60,1),(64,2),(65,1),(64,2),(60,2),(62,2),(60,2),
  (60,1),(62,1),(64,2),(67,2),(65,2),(64,2),(62,2),(60,3)
 ]),
 ( "lullaby-7", "Тихие облака", 52, 0, [
  (67,2),(65,1),(64,2),(62,1),(60,3),(62,1),(64,2),(65,1),
  (67,3),(69,1),(67,2),(65,1),(64,3),(62,1),(60,2),(60,2),
  (64,2),(62,1),(60,3),(57,2),(60,2),(62,2),(60,4)
 ])
]
# Diatonic accompaniment, one chord per bar. Bass + softly rolled triad + sparse arpeggio.
CHORDS = {
 0: [(60,64,67),(57,60,64),(53,57,60),(55,59,62),(60,64,67),(55,59,62),(57,60,64),(53,57,60)],
 10:[(55,59,62),(50,54,57),(48,52,55),(55,59,62),(53,57,60),(50,54,57),(55,59,62),(48,52,55)],
 48:[(60,64,67),(65,69,72),(55,59,62),(60,64,67),(60,64,67),(65,69,72),(55,59,62),(60,64,67)]
}
LEADS = [10, 73, 11, 0, 74, 10, 11]  # music box, flute, vibraphone, piano, pan flute
PADS  = [48, 48, 89, 48, 48, 48, 89]

def build_midi(name, bpm, lead_program, notes, key_shift):
    mid=MidiFile(ticks_per_beat=480)
    lead=MidiTrack(); mid.tracks.append(lead)
    lead.append(MetaMessage('set_tempo',tempo=bpm2tempo(bpm),time=0))
    lead.append(Message('program_change',channel=0,program=lead_program,time=0))
    accompaniment=MidiTrack(); mid.tracks.append(accompaniment)
    accompaniment.append(Message('program_change',channel=1,program=48,time=0))
    accompaniment.append(Message('program_change',channel=2,program=32,time=0))
    # Fit the tune into a ~43-46 second phrase, then repeat four times with evolving accompaniment.
    phrase_beats=sum(d for _,d in notes)
    target_phrase=45*bpm/60
    scale=target_phrase/phrase_beats
    lead_events=[]; acc_events=[]
    chordset=CHORDS[key_shift]
    for section in range(4):
        offset=section*target_phrase
        for n,(pitch,dur) in enumerate(notes):
            start=offset+sum(x[1] for x in notes[:n])*scale
            length=dur*scale
            # octave colour changes by section, but tune contour remains intact
            p=pitch + (12 if section==2 and pitch<72 else 0)
            vel=[78,72,68,58][section]
            lead_events.extend([(int(start*480),1,Message('note_on',channel=0,note=p,velocity=vel)),
                                (int((start+length*.88)*480),0,Message('note_off',channel=0,note=p,velocity=0))])
        bars=max(1,int(target_phrase/3)+1)
        for bar in range(bars):
            t=offset+bar*3
            chord=chordset[(bar+section*2)%len(chordset)]
            root=chord[0]-12
            acc_events.extend([(int(t*480),1,Message('note_on',channel=2,note=root,velocity=36)),
                               (int((t+2.7)*480),0,Message('note_off',channel=2,note=root,velocity=0))])
            for j,p in enumerate(chord):
                st=t+.05+j*.035
                acc_events.extend([(int(st*480),1,Message('note_on',channel=1,note=p,velocity=[30,25,22,18][section])),
                                   (int((t+2.75)*480),0,Message('note_off',channel=1,note=p,velocity=0))])
            if bar%2==0:
                for j,p in enumerate((chord[1]+12,chord[2]+12,chord[1]+12)):
                    st=t+1+j*.48
                    acc_events.extend([(int(st*480),1,Message('note_on',channel=1,note=p,velocity=20)),
                                       (int((st+.32)*480),0,Message('note_off',channel=1,note=p,velocity=0))])
    for track,events in ((lead,lead_events),(accompaniment,acc_events)):
        events.sort(key=lambda e:(e[0],e[1]))
        last=0
        for tick,_,msg in events:
            msg.time=max(0,tick-last); track.append(msg); last=tick
        track.append(MetaMessage('end_of_track',time=0))
    return mid

for i,(filename,title,bpm,key,notes) in enumerate(TUNES):
    mid=build_midi(filename,bpm,LEADS[i],notes,key)
    with tempfile.NamedTemporaryFile(suffix=".mid",delete=False) as f:
        midi_path=f.name
    mid.save(midi_path)
    wav_path=f"audio/{filename}.wav"; mp3_path=f"audio/{filename}.mp3"
    subprocess.run(["fluidsynth","-ni","-g","0.55","-r","44100","-F",wav_path,
                    "/usr/share/sounds/sf2/TimGM6mb.sf2",midi_path],check=True)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",wav_path,"-codec:a","libmp3lame",
                    "-b:a","112k","-ar","44100","-ac","2",mp3_path],check=True)
    os.remove(midi_path); os.remove(wav_path)
    print(f"{mp3_path}: {os.path.getsize(mp3_path)} bytes")
