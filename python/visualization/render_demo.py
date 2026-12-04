"""Render a saved VTP/PVD run; no simulation or outcome editing."""
import argparse
import csv
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path);parser.add_argument("output",type=Path)
    parser.add_argument("--fps",type=int,default=15)
    parser.add_argument("--view-radius",type=float,default=80,help="Central viewing cube half-width in um; outside CAR-T remain in metrics")
    args=parser.parse_args()
    if args.fps<1 or args.view_radius<=50:parser.error("Require positive fps and view radius >50 um")
    if args.output.exists():raise ValueError("Video exists; choose a new output")
    meta=dict(line.split("=",1) for line in (args.run/"run.txt").read_text().splitlines())
    frames=ET.parse(args.run/"cells.pvd").findall("./Collection/DataSet")
    with (args.run/"counts.csv").open() as f:counts=list(csv.DictReader(f))
    data=[];selected=[];dt=float(meta["dt_min"])
    for frame in frames:
        piece=ET.parse(args.run/frame.attrib["file"]).find("./PolyData/Piece")
        arrays={a.attrib["Name"]:np.fromstring(a.text or "",sep=" ") for a in piece.findall("./PointData/DataArray")}
        xyz=np.fromstring(piece.find("./Points/DataArray").text,sep=" ").reshape(-1,3)
        t=float(frame.attrib["timestep"]);row=counts[int(round(t/dt))]
        if abs(float(row["time_min"])-t)>1e-10:raise ValueError("Wrong frame time")
        live=(arrays["cell_type"]==0)&(arrays["cell_state"]==0)
        dead=(arrays["cell_type"]==0)&(arrays["cell_state"]==1)
        if live.sum()!=int(row["alive"]) or dead.sum()!=int(row["dead"]):raise ValueError("Frame count mismatch")
        data.append((xyz,arrays));selected.append(row)
    times=np.array([float(r["time_min"]) for r in selected])
    live_counts=np.array([float(r["alive"]) for r in selected])
    depths=np.array([float(r["max_center_depth_um"]) for r in selected])
    background="#0c1321";foreground="#d8e4f0"
    fig=plt.figure(figsize=(14,8),facecolor=background)
    ax=fig.add_axes([.0,.14,.67,.69],projection="3d",facecolor=background)
    extent=args.view_radius
    ax.set(xlim=(-extent,extent),ylim=(-extent,extent),zlim=(-extent,extent))
    ax.set_box_aspect((1,1,1),zoom=1.2);ax.view_init(elev=24,azim=35);ax.set_axis_off()
    alive=ax.scatter([],[],[],s=110,c="#6c9bbd",alpha=.22,edgecolors="none",depthshade=False)
    dead=ax.scatter([],[],[],s=110,c="#f17460",alpha=.9,edgecolors="none",depthshade=False)
    cart=ax.scatter([],[],[],s=40,c="#f6c85f",edgecolors="#fff3cd",linewidths=.4,depthshade=False)
    trails=[ax.plot([],[],[],color="#f6c85f",alpha=.45,lw=.9)[0] for _ in range(24)]
    a_live=fig.add_axes([.72,.50,.24,.25],facecolor=background)
    a_depth=fig.add_axes([.72,.18,.24,.23],facecolor=background)
    for a in (a_live,a_depth):
        a.tick_params(colors=foreground,labelsize=9);a.grid(alpha=.15,color=foreground)
        for spine in a.spines.values():spine.set_color("#3d536a")
        a.xaxis.label.set_color(foreground);a.yaxis.label.set_color(foreground)
    a_live.set(xlim=(0,times[-1]),ylim=(max(0,live_counts.min()-4),live_counts.max()+3),ylabel="Celulas tumorales vivas")
    a_depth.set(xlim=(0,times[-1]),ylim=(0,max(5,depths.max()*1.15)),ylabel="Penetracion maxima (um)",xlabel="Tiempo simulado (min)")
    l_live,=a_live.plot([],[],color="#6c9bbd",lw=2)
    l_depth,=a_depth.plot([],[],color="#f6c85f",lw=2)
    fig.text(.045,.935,"CAR-T | Arquitectura irregular",color="white",fontsize=24,weight="bold")
    fig.text(.045,.885,f"Ataque {meta['attack_rate_per_min']}/min | Desprendimiento {meta['detach_rate_per_min']}/min | Recuperacion {meta['refractory_min']} min",color=foreground,fontsize=12)
    clock=fig.text(.045,.83,"",color=foreground,fontsize=13)
    view=fig.text(.045,.785,"",color="#91abc1",fontsize=10)
    stats=fig.text(.045,.115,"",color=foreground,fontsize=12)
    fig.text(.045,.075,"Azul: tumor vivo   Rojo: restos que se contraen   Amarillo: CAR-T y trayectorias recientes",color=foreground,fontsize=11)
    fig.text(.045,.04,"Empaquetamiento sintetico sin solapamientos | Marcadores esquematicos | Sin calibracion CLDN18.2",color="#91abc1",fontsize=10)
    fig.text(.045,.015,f"Semilla dinamica {meta['seed']} | Semilla geometrica {meta['geometry_seed']} | dt {meta['dt_min']} min | Camara fija",color="#91abc1",fontsize=9)
    writer=FFMpegWriter(fps=args.fps,codec="libx264",extra_args=["-pix_fmt","yuv420p","-crf","20","-movflags","+faststart"])
    with writer.saving(fig,str(args.output),dpi=100):
        for i,((xyz,a),row) in enumerate(zip(data,selected)):
            masks=((a["cell_type"]==0)&(a["cell_state"]==0),(a["cell_type"]==0)&(a["cell_state"]==1),(a["cell_type"]==1)&(np.max(np.abs(xyz),axis=1)<=extent))
            for artist,mask in zip((alive,dead,cart),masks):
                q=xyz[mask];artist._offsets3d=(q[:,0],q[:,1],q[:,2])
            alive.set_sizes(110*(a["radius_um"][masks[0]]/5)**2)
            dead.set_sizes(110*(a["radius_um"][masks[1]]/5)**2)
            for j,line in enumerate(trails):
                trail=np.array([x[0][x[1]["cell_type"]==1][j] for x in data[max(0,i-12):i+1]])
                trail[np.max(np.abs(trail),axis=1)>extent]=np.nan
                line.set_data_3d(trail[:,0],trail[:,1],trail[:,2])
            l_live.set_data(times[:i+1],live_counts[:i+1]);l_depth.set_data(times[:i+1],depths[:i+1])
            outside=int(np.sum((a["cell_type"]==1)&(np.max(np.abs(xyz),axis=1)>extent)))
            view.set_text(f"Vista central +/-{extent:g} um | CAR-T fuera de vista: {outside}/24 (incluidas en las curvas)")
            clock.set_text(f"Tiempo: {times[i]:4.1f} min   |   Desprendimientos acumulados: {int(float(row['detachments']))}")
            stats.set_text(f"Vivas: {row['alive']}    Muertas presentes: {row['dead']}    Retiradas: {row['removed']}    CAR-T: 24")
            writer.grab_frame()
            if i==len(data)-1:fig.savefig(args.output.with_suffix(".png"),dpi=100,facecolor=background)
    print(f"Rendered {len(frames)} frames: {args.output}")
if __name__=="__main__":main()
