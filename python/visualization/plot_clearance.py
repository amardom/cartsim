"""Plot actual clearance-study results; requires Matplotlib and NumPy."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from convergence import read_case

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path)
    parser.add_argument("refinement",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    fig,axes=plt.subplots(2,2,figsize=(12,8),constrained_layout=True)
    colors={"immediate":"#147d92","delayed":"#c15a32"}
    for regime,label in (("immediate","Inmediata"),("delayed","Lenta: espera 2 + contraccion 4 min")):
        curves=[]
        for seed in range(1000,1032):
            rows,_=read_case(args.refinement/f"{regime}_seed_{seed}_dt_0.0125",30)
            curves.append([min(rows,key=lambda r:abs(r["time_min"]-t)) for t in range(31)])
        for ax,metric,title,ylabel in (
            (axes[0,0],"alive","Tumor vivo","Celulas vivas"),
            (axes[0,1],"max_center_depth_um","Penetracion CAR-T","Profundidad maxima de centros (um)")):
            values=np.array([[r[metric] for r in rows] for rows in curves])
            mean=values.mean(axis=0); sem=values.std(axis=0,ddof=1)/np.sqrt(32)
            ax.plot(range(31),mean,label=label,color=colors[regime])
            ax.fill_between(range(31),mean-sem,mean+sem,alpha=.15,color=colors[regime])
            ax.set(title=title,xlabel="Tiempo simulado (min)",ylabel=ylabel)
    effects=[]
    for folder in (args.reference,args.refinement):
        with (folder/"effects.csv").open() as f:effects.extend(csv.DictReader(f))
    for ax,metric,title,ylabel in (
        (axes[1,0],"alive","Efecto sobre supervivientes a 30 min","Lenta - inmediata (celulas)"),
        (axes[1,1],"max_center_depth_um","Efecto sobre penetracion a 30 min","Lenta - inmediata (um)")):
        by_dt={float(r["dt"]):r for r in effects if r["metric"]==metric}
        dts=sorted(by_dt,reverse=True); rows=[by_dt[dt] for dt in dts]
        means=np.array([float(r["paired_mean"]) for r in rows])
        low=np.array([float(r["ci95_low"]) for r in rows]); high=np.array([float(r["ci95_high"]) for r in rows])
        ax.errorbar(range(len(dts)),means,yerr=[means-low,high-means],fmt="o-",capsize=5,color="#48538b")
        ax.set_xticks(range(len(dts)),[str(dt) for dt in dts]);ax.axhline(0,color="gray",lw=.7)
        ax.set(title=title,xlabel="Paso temporal (min)",ylabel=ylabel)
    for ax in axes.flat:
        ax.grid(alpha=.2);ax.spines[["top","right"]].set_visible(False)
    axes[0,0].legend(fontsize=8)
    fig.suptitle("Persistencia de restos celulares | Piloto mecanistico",fontsize=17)
    fig.supxlabel("32 semillas emparejadas. Arriba: media +/- SEM (dt=0.0125). Abajo: IC bootstrap 95% del efecto emparejado.\nGeometria sintetica y fija; parametros sin calibrar a CLDN18.2.",fontsize=9)
    fig.savefig(args.output,dpi=160)
if __name__=="__main__":main()
