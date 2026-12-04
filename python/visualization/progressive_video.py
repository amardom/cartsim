"""Progressive playback of real snapshots, without position interpolation."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from validate_coculture import require
KNOTS={'dose':([0.,10.,19.,30.,42.],[0.,20.,60.,480.,720.]),'antigen':([0.,9.,27.],[0.,20.,120.])}
def progressive_indices(times,kind,fps=12):
 require(kind in KNOTS and fps>0,'Invalid progressive playback')
 times=np.asarray(times,dtype=float);seconds,simulation=KNOTS[kind]
 require(times.ndim==1 and len(times)>1 and np.all(np.isfinite(times)) and np.all(np.diff(times)>0) and times[0]==0 and abs(times[-1]-simulation[-1])<1e-7,'Invalid source time grid')
 movie=np.arange(round(seconds[-1]*fps)+1,dtype=float)/fps;wanted=np.asarray(PchipInterpolator(seconds,simulation)(movie));wanted[0]=0.;wanted[-1]=times[-1]
 right=np.clip(np.searchsorted(times,wanted),0,len(times)-1);left=np.maximum(0,right-1);indices=np.where(np.abs(times[left]-wanted)<=np.abs(times[right]-wanted),left,right)
 require(indices[0]==0 and indices[-1]==len(times)-1 and np.all(np.diff(indices)>0),'Source snapshots too sparse: export real dense states instead of repeating initial frames')
 return indices.tolist(),{'kind':kind,'fps':fps,'movie_seconds_knots':seconds,'simulation_minutes_knots':simulation,'motion_frames':len(indices),'initial_hold_frames':1,'final_hold_frames':36,'position_interpolation':False,'clock':'Monotone C1 PCHIP; nearest real solver state','maximum_time_quantization_min':float(np.max(np.abs(times[indices]-wanted)))}
def progressive_repetitions(index,last):return 36 if index==last else 1

def history_indices(frames,index,window_minutes,maximum_points):
 # Sample only already-exported history, with a physical-time trail window.
 times=np.array([frame[0] for frame in frames[:index+1]]);target=np.linspace(max(0.,times[-1]-window_minutes),times[-1],maximum_points);chosen=np.maximum(0,np.searchsorted(times,target,side='right')-1);return sorted(set(chosen.tolist()))
