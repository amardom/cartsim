"""Plot passive diagnostics as per-CAR-T averages over the 30-minute horizon."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study",type=Path);parser.add_argument("output",type=Path)
    args=parser.parse_args()
    with (args.study/"summary.csv").open() as f:rows=list(csv.DictReader(f))
    finest=min(float(row["dt"]) for row in rows)
    rows=[row for row in rows if float(row["dt"])==finest]
    labels=[("Inmediata" if r["regime"]=="immediate" else "Lenta")+f"\nTasa {float(r['rate']):g}/min" for r in rows]
    x=np.arange(len(rows));fig,axes=plt.subplots(1,3,figsize=(14,5),constrained_layout=True)
    bottom=np.zeros(len(rows))
    for key,label,color in (
        ("live_contact_min","Contacto con vivas","#399c85"),
        ("blocked_dead_min","Bloqueo por restos","#c15a32"),
        ("blocked_live_min","Bloqueo por vivas","#ca9a3e"),
        ("moving_min","Movimiento","#7495c4"),
        ("idle_min","Inactividad","#aaaab0")):
        values=np.array([float(r[key+"_mean"])/24 for r in rows])
        axes[0].bar(x,values,bottom=bottom,color=color,label=label);bottom+=values
    axes[0].set(title="Presupuesto de tiempo",ylabel="Minutos por CAR-T (media)",ylim=(0,30))
    axes[0].legend(fontsize=8,loc="upper center",bbox_to_anchor=(.5,-.15),ncol=2)
    colors=["#147d92" if r["regime"]=="immediate" else "#c15a32" for r in rows]
    for ax,key,title,ylabel in (
        (axes[1],"resident_min","Residencia acumulada","Minutos dentro por CAR-T (media)"),
        (axes[2],"depth_time_um_min","Penetracion acumulada","Integral profundidad x tiempo / CAR-T (um min)")):
        mean=np.array([float(r[key+"_mean"])/24 for r in rows])
        sem=np.array([float(r[key+"_sd"])/24/np.sqrt(int(r["n"])) for r in rows])
        ax.bar(x,mean,yerr=sem,capsize=4,color=colors)
        ax.set(title=title,ylabel=ylabel)
    for ax in axes:
        ax.set_xticks(x,labels);ax.grid(axis="y",alpha=.2);ax.set_axisbelow(True)
        ax.spines[["top","right"]].set_visible(False)
    fig.suptitle("Que hacen las CAR-T mientras cambia la eficacia",fontsize=17)
    fig.supxlabel("32 semillas emparejadas; 30 min; dt=0.0125 min. Barras de error: SEM entre semillas.\nResidencia: centro dentro de la esfera inicial de radio 50 um. Modelo sintetico sin calibracion CLDN18.2.",fontsize=9)
    fig.savefig(args.output,dpi=160)
if __name__=="__main__":main()
