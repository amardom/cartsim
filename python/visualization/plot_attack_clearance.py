"""Render the factorial pilot from saved summaries and paired contrasts."""
import argparse
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def read(path):
    with path.open() as f:return list(csv.DictReader(f))
def main():
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study",type=Path);parser.add_argument("output",type=Path)
    args=parser.parse_args()
    summary=read(args.study/"summary.csv");gains=read(args.study/"gains.csv")
    interaction=read(args.study/"interactions.csv")
    fine=min(float(r["dt"]) for r in summary)
    fig,axes=plt.subplots(1,3,figsize=(14,4.8),constrained_layout=True)
    colors={"immediate":"#147d92","delayed":"#c15a32"}
    labels={"immediate":"Retirada inmediata","delayed":"Retirada lenta"}
    for regime in colors:
        rows=sorted((r for r in summary if r["regime"]==regime and float(r["dt"])==fine),key=lambda r:float(r["attack_rate_per_min"]))
        rates=[float(r["attack_rate_per_min"]) for r in rows]
        axes[0].plot(rates,[389-float(r["alive_mean"]) for r in rows],"o-",color=colors[regime],label=labels[regime])
        axes[1].plot(rates,[float(r["max_center_depth_um_mean"]) for r in rows],"o-",color=colors[regime],label=labels[regime])
        rows=[r for r in gains if float(r["dt"])==fine and r["metric"]=="alive" and r["contrast"]==regime+":benefit"]
        x=[0,1];offset=-.06 if regime=="immediate" else .06
        mean=[float(r["paired_mean"]) for r in rows]
        error=[[v-float(r["ci95_low"]) for v,r in zip(mean,rows)],
               [float(r["ci95_high"])-v for v,r in zip(mean,rows)]]
        axes[2].errorbar([v+offset for v in x],mean,yerr=error,fmt="o",capsize=5,color=colors[regime],label=labels[regime])
    axes[0].set(title="Eliminacion tumoral a 30 min",ylabel="Celulas muertas acumuladas (media)")
    axes[1].set(title="Penetracion a 30 min",ylabel="Profundidad maxima media (um)")
    for ax in axes[:2]:
        ax.set_xscale("log",base=4);ax.set_xticks([.25,1,4],["0.25","1","4"])
        ax.set_xlabel("Tasa de ataque durante contacto (1/min)")
    axes[2].set(title="Beneficio de multiplicar la tasa por 4",ylabel="Celulas adicionales eliminadas")
    axes[2].set_xticks([0,1],["0.25 -> 1","1 -> 4"]);axes[2].set_xlabel("Cambio de tasa (1/min)")
    for ax in axes:
        ax.grid(alpha=.2);ax.spines[["top","right"]].set_visible(False)
    axes[0].legend(fontsize=9)
    fig.suptitle("Velocidad de ataque x persistencia de restos | Piloto mecanistico",fontsize=16)
    fig.supxlabel(f"32 semillas emparejadas, dt={fine} min. Panel derecho: IC bootstrap 95% del beneficio.\nGeometria sintetica fija; sin calibracion CLDN18.2. Controles temporales en el informe.",fontsize=9)
    fig.savefig(args.output,dpi=160)
if __name__=="__main__":main()
