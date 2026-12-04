"""Plot gain and interaction under original and releasable contact rules."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def read(path):
    with path.open() as f:return list(csv.DictReader(f))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study",type=Path);parser.add_argument("output",type=Path)
    args=parser.parse_args()
    gains=read(args.study/"gains.csv");interaction=read(args.study/"interactions.csv")
    fine=min(float(r["dt"]) for r in gains)
    fig,axes=plt.subplots(1,2,figsize=(11,5),constrained_layout=True)
    for regime,label,color,offset in (("immediate","Retirada inmediata","#147d92",-.14),("delayed","Retirada lenta","#c15a32",.14)):
        rows=[next(r for r in gains if r["contact_rule"]==rule and r["regime"]==regime and float(r["dt"])==fine) for rule in ("locked","releasable")]
        means=[float(r["paired_mean"]) for r in rows]
        axes[0].errorbar([offset,1+offset],means,
            yerr=[[m-float(r["ci95_low"]) for m,r in zip(means,rows)],
                  [float(r["ci95_high"])-m for m,r in zip(means,rows)]],
            fmt="o",capsize=5,color=color,label=label)
    rows=[next(r for r in interaction if r["contact_rule"]==rule and float(r["dt"])==fine) for rule in ("locked","releasable")]
    means=[float(r["paired_mean"]) for r in rows]
    axes[1].errorbar([0,1],means,
        yerr=[[m-float(r["ci95_low"]) for m,r in zip(means,rows)],
              [float(r["ci95_high"])-m for m,r in zip(means,rows)]],
        fmt="o",capsize=5,color="#48538b")
    axes[0].set(title="Beneficio de aumentar ataque 1 a 4/min",ylabel="Celulas adicionales eliminadas a 30 min")
    axes[1].set(title="Interaccion: beneficio inmediata - lenta",ylabel="Diferencia entre beneficios (celulas)")
    for ax in axes:
        ax.set_xticks([0,1],["Sin desprendimiento","Con desprendimiento"])
        ax.axhline(0,color="gray",lw=.8);ax.grid(axis="y",alpha=.2)
        ax.spines[["top","right"]].set_visible(False)
    axes[0].legend(fontsize=9)
    fig.suptitle("Prueba de robustez de la regla de contacto",fontsize=16)
    fig.supxlabel("32 semillas emparejadas; dt=0.0125 min. Intervalos bootstrap 95% exploratorios.\nAlternativa: desprendimiento 1/min, reorientacion y 0.5 min sin ataque. Geometria sintetica; sin calibracion CLDN18.2.",fontsize=9)
    fig.savefig(args.output,dpi=160)
if __name__=="__main__":main()
