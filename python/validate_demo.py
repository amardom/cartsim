"""Validate exported demo geometry, identities, states, counts and collision gaps."""
import argparse,csv,json,subprocess
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np

def read(path):
    piece=ET.parse(path).find("./PolyData/Piece")
    a={x.attrib["Name"]:np.fromstring(x.text or "",sep=" ") for x in piece.findall("./PointData/DataArray")}
    points=np.fromstring(piece.find("./Points/DataArray").text,sep=" ").reshape(-1,3)
    return points,a

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path);parser.add_argument("--video",type=Path)
    args=parser.parse_args()
    initial,g=read(args.run/"initial_tumor.vtp")
    if len(initial)!=389:raise ValueError("Wrong initial tumor size")
    d=np.linalg.norm(initial[:,None,:]-initial[None,:,:],axis=2)
    np.fill_diagonal(d,np.inf)
    if d.min()<10-1e-10:raise ValueError("Initial cell overlap")
    if np.max(np.linalg.norm(initial,axis=1)+5)>50+1e-10:raise ValueError("Outside envelope")
    with (args.run/"counts.csv").open() as f:counts=list(csv.DictReader(f))
    meta=dict(line.split("=",1) for line in (args.run/"run.txt").read_text().splitlines())
    frames=ET.parse(args.run/"cells.pvd").findall("./Collection/DataSet")
    previous=set(range(389));states={};radii={};minimum=float("inf")
    for frame in frames:
        xyz,a=read(args.run/frame.attrib["file"])
        ids=a["cell_id"].astype(int);types=a["cell_type"].astype(int);state=a["cell_state"].astype(int)
        r=a["radius_um"];tumor=types==0;cart=types==1
        if len(ids)!=len(set(ids)) or cart.sum()!=24:raise ValueError("Invalid identities")
        if not np.all(np.isfinite(xyz)) or not np.all(r>0):raise ValueError("Invalid geometry")
        present=set(ids[tumor]);
        if not present<=previous:raise ValueError("Removed cell reappeared")
        previous=present
        for i,s,rad,t in zip(ids,state,r,types):
            if i in states and s<states[i]:raise ValueError("Death reversed")
            if t==0 and i in radii and rad>radii[i]+1e-12:raise ValueError("Dead cell grew")
            states[i]=s;radii[i]=rad
        if not np.allclose(xyz[tumor],initial[ids[tumor]],atol=1e-12,rtol=0):raise ValueError("Unexpected tumor movement")
        if tumor.any():
            gaps=np.linalg.norm(xyz[cart,None,:]-xyz[None,tumor,:],axis=2)-r[cart,None]-r[None,tumor]
            minimum=min(minimum,float(gaps.min()))
            if gaps.min()<-1e-9:raise ValueError("CAR-T overlaps tumor")
        t=float(frame.attrib["timestep"]);row=counts[int(round(t/float(meta["dt_min"])))]
        if abs(float(row["time_min"])-t)>1e-10:raise ValueError("Time mismatch")
        if int(row["alive"])!=int(np.sum(tumor&(state==0))) or int(row["dead"])!=int(np.sum(tumor&(state==1))):raise ValueError("Count mismatch")
    output={"validated_frames":len(frames),"integration_steps":len(counts)-1,"minimum_surface_gap_um":minimum,"final_counts":counts[-1]}
    if args.video:
        result=subprocess.run(["ffprobe","-v","error","-show_entries","stream=codec_name,width,height,nb_frames:format=duration","-of","json",str(args.video)],check=True,capture_output=True,text=True)
        output["video"]=json.loads(result.stdout)
        if int(output["video"]["streams"][0]["nb_frames"])!=len(frames):raise ValueError("Video frame count mismatch")
    (args.run/"validation.json").write_text(json.dumps(output,indent=2))
    print(json.dumps(output,indent=2))
if __name__=="__main__":main()
