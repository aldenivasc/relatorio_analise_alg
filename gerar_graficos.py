import csv
from collections import defaultdict
import matplotlib.pyplot as plt


def carregar_dados(caminho_csv: str = "resultados_grafos.csv"):
    dados = defaultdict(lambda: {"Matriz": {}, "Lista": {}})
    densidades_set = set()
    vertices_set = set()

    with open(caminho_csv, mode="r", encoding="utf-8") as f:
        leitor = csv.DictReader(f)
        for linha in leitor:
            v = int(linha["vertices"])
            d = float(linha["densidade"])
            rep = linha["representacao"]

            vertices_set.add(v)
            densidades_set.add(d)

            dados[(v, d)][rep] = {
                "arestas": int(linha["arestas"]),
                "memoria": float(linha["mem_estrutura_kb"]),
                "insercao": float(linha["insercao_ms_mediana"]),
                "consulta": float(linha["consulta_lote_us_mediana"]),
                "vizinhos": float(linha["vizinhos_lote_us_mediana"]),
            }

    return dados, sorted(vertices_set), sorted(densidades_set)


def plotar_metrica(
    dados,
    vertices,
    densidades,
    chave_metrica: str,
    titulo_geral: str,
    rotulo_y: str,
    arquivo_saida: str,
    escala_log: bool = False,
):
    fig, axes = plt.subplots(1, len(densidades), figsize=(14, 4.5), sharey=False)
    if len(densidades) == 1:
        axes = [axes]

    x = list(range(len(vertices)))
    largura = 0.36

    for idx, d in enumerate(densidades):
        ax = axes[idx]
        vals_matriz = [dados[(v, d)]["Matriz"][chave_metrica] for v in vertices]
        vals_lista = [dados[(v, d)]["Lista"][chave_metrica] for v in vertices]

        barras_m = ax.bar(
            [i - largura / 2 for i in x],
            vals_matriz,
            width=largura,
            label="Matriz de Adjacência",
            color="#2b5c8f",
        )
        barras_l = ax.bar(
            [i + largura / 2 for i in x],
            vals_lista,
            width=largura,
            label="Lista de Adjacência",
            color="#d97724",
        )

        ax.set_title(f"Densidade d = {d:.2f}", fontsize=11, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels([f"|V|={v}" for v in vertices])
        ax.set_xlabel("Tamanho do Grafo")
        if idx == 0:
            ax.set_ylabel(rotulo_y)

        if escala_log:
            ax.set_yscale("log")

        ax.grid(axis="y", linestyle="--", alpha=0.4)

        # Rótulos numéricos no topo das barras
        for barra in list(barras_m) + list(barras_l):
            altura = barra.get_height()
            ax.annotate(
                f"{altura:.1f}",
                xy=(barra.get_x() + barra.get_width() / 2, altura),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.5,
                rotation=0,
            )

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=True, bbox_to_anchor=(0.5, 0.96))
    fig.suptitle(titulo_geral, fontsize=13, fontweight="bold", y=1.03)
    plt.tight_layout()
    plt.savefig(arquivo_saida, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Gráfico salvo: {arquivo_saida}")


def main():
    dados, vertices, densidades = carregar_dados("resultados_grafos.csv")

    plotar_metrica(
        dados,
        vertices,
        densidades,
        chave_metrica="memoria",
        titulo_geral="Consumo de Memória Estrutural: Matriz vs. Lista de Adjacência",
        rotulo_y="Memória (KB)",
        arquivo_saida="grafico_memoria.png",
        escala_log=False,
    )

    plotar_metrica(
        dados,
        vertices,
        densidades,
        chave_metrica="insercao",
        titulo_geral="Tempo Mediano de Inserção de Arestas",
        rotulo_y="Tempo (ms)",
        arquivo_saida="grafico_insercao.png",
        escala_log=False,
    )

    plotar_metrica(
        dados,
        vertices,
        densidades,
        chave_metrica="consulta",
        titulo_geral="Tempo Mediano de Consulta de Adjacência (escala log)",
        rotulo_y="Tempo do lote (µs) [log]",
        arquivo_saida="grafico_consulta.png",
        escala_log=True,
    )

    plotar_metrica(
        dados,
        vertices,
        densidades,
        chave_metrica="vizinhos",
        titulo_geral="Tempo Mediano de Enumeração de Vizinhos (escala log)",
        rotulo_y="Tempo do lote (µs) [log]",
        arquivo_saida="grafico_vizinhos.png",
        escala_log=True,
    )


if __name__ == "__main__":
    main()