"""Fixed-parameter signal-object proposals, not cell typing or event inference."""
import numpy as np
from scipy import ndimage as ndi

def detect_objects(volume, threshold, sigma=1, min_voxels=30, max_voxels=3000):
    if volume.ndim!=3 or not np.isfinite(volume).all():raise ValueError('Need finite 3D volume')
    if not np.isfinite(threshold) or not np.isfinite(sigma) or sigma<0 or not 0<min_voxels<=max_voxels:
        raise ValueError('Invalid fixed detector parameters')
    smoothed=ndi.gaussian_filter(volume.astype(float),sigma)
    labels,_=ndi.label(smoothed>threshold);result=[]
    for label,sl in enumerate(ndi.find_objects(labels),1):
        if sl is None:continue
        mask=labels[sl]==label;size=int(mask.sum())
        if min_voxels<=size<=max_voxels:
            center=np.asarray(ndi.center_of_mass(mask))+np.array([s.start for s in sl])
            result.append(dict(label=label,position_zyx=center.tolist(),voxels=size))
    return result

def associate(previous,candidates,max_step=12,ambiguity_margin=3):
    previous=np.asarray(previous,dtype=float)
    if previous.shape!=(3,) or not np.isfinite(previous).all() or max_step<0 or ambiguity_margin<0:
        raise ValueError('Invalid association parameters')
    ranked=[]
    for candidate in candidates:
        position=np.asarray(candidate['position_zyx'],dtype=float)
        if position.shape!=(3,) or not np.isfinite(position).all():raise ValueError('Invalid candidate position')
        distance=float(np.linalg.norm(previous-position))
        if distance<=max_step:ranked.append((distance,candidate))
    ranked.sort(key=lambda x:x[0])
    if not ranked:return dict(status='not_detected',candidate=None,distance=None)
    if len(ranked)>1 and ranked[1][0]-ranked[0][0]<ambiguity_margin:
        return dict(status='ambiguous',candidate=None,distance=ranked[0][0])
    return dict(status='candidate',candidate=ranked[0][1],distance=ranked[0][0])
