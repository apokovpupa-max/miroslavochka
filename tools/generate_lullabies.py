import ctypes, ctypes.util, math, os, subprocess, wave
import numpy as np
from scipy.signal import butter, sosfiltfilt

LIB=ctypes.CDLL(ctypes.util.find_library('fluidsynth'))
LIB.new_fluid_settings.restype=ctypes.c_void_p
LIB.fluid_settings_setnum.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_double]
LIB.fluid_settings_setint.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_int]
LIB.new_fluid_synth.argtypes=[ctypes.c_void_p]; LIB.new_fluid_synth.restype=ctypes.c_void_p
LIB.fluid_synth_sfload.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_int]; LIB.fluid_synth_sfload.restype=ctypes.c_int
LIB.fluid_synth_program_select.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int]
LIB.fluid_synth_noteon.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int]
LIB.fluid_synth_noteoff.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int]
LIB.fluid_synth_cc.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int]
LIB.fluid_synth_write_float.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_int,ctypes.c_int]
LIB.delete_fluid_synth.argtypes=[ctypes.c_void_p]; LIB.delete_fluid_settings.argtypes=[ctypes.c_void_p]
SR=44100
SF='/usr/share/sounds/sf2/TimGM6mb.sf2'

def synth():
 st=LIB.new_fluid_settings()
 LIB.fluid_settings_setnum(st,b'synth.sample-rate',SR)
 LIB.fluid_settings_setnum(st,b'synth.gain',0.62)
 LIB.fluid_settings_setint(st,b'synth.reverb.active',1)
 LIB.fluid_settings_setnum(st,b'synth.reverb.room-size',0.78)
 LIB.fluid_settings_setnum(st,b'synth.reverb.damp',0.42)
 LIB.fluid_settings_setnum(st,b'synth.reverb.width',90)
 LIB.fluid_settings_setnum(st,b'synth.reverb.level',0.62)
 LIB.fluid_settings_setint(st,b'synth.chorus.active',1)
 LIB.fluid_settings_setnum(st,b'synth.chorus.level',0.22)
 LIB.fluid_settings_setint(st,b'synth.polyphony',128)
 sy=LIB.new_fluid_synth(st); sfid=LIB.fluid_synth_sfload(sy,SF.encode(),1)
 if sfid<0: raise RuntimeError('SoundFont load failed')
 return st,sy,sfid

def score(which):
 if which==0:
  chords=[[60,64,67],[57,60,64],[53,57,60],[55,59,62],[60,64,67],[55,59,62],[57,60,64],[53,57,60],[48,52,55],[53,57,60],[55,59,62],[60,64,67]]
  melody=[(76,0,1.3),(79,1.5,.8),(84,2.5,1.2),(81,4,1.2),(79,5.5,.8),(76,6.5,1.4),(74,8,1.2),(76,9.5,.8),(79,10.5,1.4),(84,12,1.5),(83,14,.8),(79,15,1.2),(76,16,1.2),(74,17.5,.8),(72,18.5,1.4),(74,20,1.2),(76,21.5,.8),(79,22.5,1.4),(81,24,1.2),(79,25.5,.8),(76,26.5,1.4),(74,28,1.2),(72,29.5,.8),(76,30.5,1.4),(79,32,1.2),(76,33.5,.8),(72,34.5,1.5),(71,36,1.2),(72,37.5,2),(67,40,2.5),(72,43,3)]
  programs=[10,46,89]; tempo=68
 elif which==1:
  chords=[[53,57,60],[48,52,55],[50,53,57],[46,50,53],[53,57,60],[55,58,62],[48,52,55],[50,53,57],[53,57,60],[48,52,55],[46,50,53],[53,57,60]]
  melody=[(72,0,1.7),(76,2,1),(77,3.5,1.5),(76,5.5,1.1),(72,7,1.6),(69,9,1.1),(72,10.5,1.5),(74,12.5,1.5),(77,14.5,1),(81,16,1.7),(79,18,1),(77,19.5,1.5),(76,21.5,1.7),(74,23.5,1),(72,25,1.5),(69,27,1.5),(72,29,1),(76,30.5,1.6),(77,32.5,1.7),(76,34.5,1),(72,36,1.7),(69,38,1.2),(65,40,2),(69,42.5,2.8)]
  programs=[0,48,46]; tempo=64
 else:
  chords=[[55,59,62],[50,54,57],[52,55,59],[48,52,55],[55,59,62],[57,60,64],[50,54,57],[52,55,59],[55,59,62],[50,54,57],[48,52,55],[55,59,62]]
  melody=[(79,0,1),(83,1.5,.8),(86,2.5,1.6),(83,4.5,1),(79,6,1.5),(78,8,1),(81,9.5,.8),(86,10.5,1.5),(88,12.5,1.6),(86,14.5,1),(83,16,1.5),(81,18,1),(79,19.5,1.5),(78,21.5,1.6),(74,23.5,1),(79,25,1.5),(83,27,1),(86,28.5,1.5),(88,30.5,1.6),(86,32.5,1),(83,34,1.5),(81,36,1),(79,37.5,1.5),(74,39.5,1.5),(79,41.5,2.6),(74,44.5,2.8)]
  programs=[8,89,46]; tempo=70
 beat=60/tempo; events=[]
 for k,(note,t,dur) in enumerate(melody):
  events.extend([(t*beat,0,1,note,80 if k%4 else 87),((t+dur)*beat,0,0,note,0)])
 for bar,chord in enumerate(chords):
  start=bar*4*beat; root=chord[0]-12
  events.extend([(start,2,1,root,44),(start+3.45*beat,2,0,root,0)])
  for j,note in enumerate(chord):
   t=start+.04+j*.055
   events.extend([(t,1,1,note,30 if which==1 else 34),(t+3.6*beat,1,0,note,0)])
  arp=[chord[1]+12,chord[2]+12,chord[1]+12,chord[0]+12]
  for j,note in enumerate(arp):
   t=start+(j+.5)*beat
   events.extend([(t,2,1,note,25 if which==1 else 30),(t+.42*beat,2,0,note,0)])
 return sorted(events,key=lambda e:(e[0],e[2])),programs

def render(which,path):
 st,sy,sfid=synth(); events,programs=score(which)
 for channel,program in enumerate(programs):
  LIB.fluid_synth_program_select(sy,channel,sfid,0,program)
  LIB.fluid_synth_cc(sy,channel,7,[100,52,48][channel])
  LIB.fluid_synth_cc(sy,channel,10,[64,56,72][channel])
  LIB.fluid_synth_cc(sy,channel,91,100); LIB.fluid_synth_cc(sy,channel,93,35)
 duration=max(e[0] for e in events)+5; total=int(duration*SR)
 left=np.zeros(total,dtype=np.float32); right=np.zeros(total,dtype=np.float32)
 pos=0; index=0; block=512
 while pos<total:
  end=(pos+block)/SR
  while index<len(events) and events[index][0]<=end:
   t,ch,on,note,vel=events[index]; target=int(t*SR)
   if target>pos:
    count=min(target-pos,block); l=np.zeros(count,dtype=np.float32); r=np.zeros(count,dtype=np.float32)
    LIB.fluid_synth_write_float(sy,count,l.ctypes.data,0,1,r.ctypes.data,0,1)
    left[pos:pos+count]=l; right[pos:pos+count]=r; pos+=count
   if on: LIB.fluid_synth_noteon(sy,ch,note,vel)
   else: LIB.fluid_synth_noteoff(sy,ch,note)
   block=max(1,min(512,total-pos)); end=(pos+block)/SR; index+=1
  if pos<total:
   count=min(block,total-pos); l=np.zeros(count,dtype=np.float32); r=np.zeros(count,dtype=np.float32)
   LIB.fluid_synth_write_float(sy,count,l.ctypes.data,0,1,r.ctypes.data,0,1)
   left[pos:pos+count]=l; right[pos:pos+count]=r; pos+=count
 x=np.stack([left,right],axis=1).astype(np.float64)
 sos=butter(2,42,fs=SR,btype='highpass',output='sos')
 x=np.stack([sosfiltfilt(sos,x[:,0]),sosfiltfilt(sos,x[:,1])],axis=1)
 fade=int(1.7*SR); env=np.ones(len(x))
 env[:fade]=np.sin(np.linspace(0,math.pi/2,fade))**2
 env[-fade:]=np.cos(np.linspace(0,math.pi/2,fade))**2
 x*=env[:,None]; x*=.78/max(np.max(np.abs(x)),1e-8)
 pcm=np.int16(np.clip(x,-1,1)*32767); wav=path+'.wav'
 with wave.open(wav,'wb') as out:
  out.setnchannels(2); out.setsampwidth(2); out.setframerate(SR); out.writeframes(pcm.tobytes())
 subprocess.run(['ffmpeg','-y','-loglevel','error','-i',wav,'-codec:a','libmp3lame','-b:a','96k','-ar',str(SR),'-ac','2',path+'.mp3'],check=True)
 os.remove(wav); LIB.delete_fluid_synth(sy); LIB.delete_fluid_settings(st)
 print(path+'.mp3',os.path.getsize(path+'.mp3'),round(duration,1))

os.makedirs('audio',exist_ok=True)
for i in range(3): render(i,f'audio/lullaby-{i+1}')
