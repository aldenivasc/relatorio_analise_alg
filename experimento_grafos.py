import csv
import ctypes
import os
import platform
import random
import statistics
import subprocess
import sys
import time
import tracemalloc
from typing import Dict, List, Optional, Tuple


def _validar_vertice(v: int, total_vertices: int, nome: str = "v") -> None:
    if not isinstance(v, int) or isinstance(v, bool) or v < 0 or v >= total_vertices:
        raise ValueError(f"Índice de vértice inválido para '{nome}': {v} (esperado entre 0 e {total_vertices - 1}).")


def obter_ram_total_gb() -> str:
    """Tenta obter a memória RAM total da máquina de forma portátil."""
    if sys.platform == "win32":
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(stat)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                gb = stat.ullTotalPhys / (1024 ** 3)
                return f"{gb:.2f} GB"
        except Exception:
            pass

    if os.path.exists("/proc/meminfo"):
        try:
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                for linha in f:
                    if linha.startswith("MemTotal:"):
                        kb = int(linha.split()[1])
                        return f"{kb / (1024 ** 2):.2f} GB"
        except Exception:
            pass

    return "Não detectada automaticamente (informar manualmente)"


def obter_modelo_cpu() -> str:
    """Tenta obter o nome do processador."""
    cpu = platform.processor().strip()
    if cpu:
        return cpu
    if sys.platform == "win32":
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
            if out:
                return " / ".join(linha.strip() for linha in out.splitlines() if linha.strip())
        except Exception:
            pass
    return "Não detectado automaticamente (informar manualmente)"


class MatrizAdjacencia:
    """Representação de grafo via matriz densa V x V."""

    def __init__(self, num_vertices: int, direcionado: bool = False, ponderado: bool = True):
        if num_vertices <= 0:
            raise ValueError("num_vertices deve ser maior que zero.")
        self.v = num_vertices
        self.direcionado = direcionado
        self.ponderado = ponderado
        self.matriz: List[List[Optional[float]]] = [
            [None for _ in range(num_vertices)] for _ in range(num_vertices)
        ]
        self.num_arestas = 0

    def inserir_aresta(self, u: int, v: int, peso: float = 1.0) -> None:
        _validar_vertice(u, self.v, "u")
        _validar_vertice(v, self.v, "v")
        w = float(peso) if self.ponderado else 1.0
        if self.matriz[u][v] is None:
            self.num_arestas += 1
        self.matriz[u][v] = w
        if not self.direcionado:
            self.matriz[v][u] = w

    def existe_aresta(self, u: int, v: int) -> bool:
        _validar_vertice(u, self.v, "u")
        _validar_vertice(v, self.v, "v")
        return self.matriz[u][v] is not None

    def vizinhos(self, u: int) -> List[Tuple[int, float]]:
        _validar_vertice(u, self.v, "u")
        resultado: List[Tuple[int, float]] = []
        linha = self.matriz[u]
        for v in range(self.v):
            peso = linha[v]
            if peso is not None:
                resultado.append((v, peso))
        return resultado

    def memoria_bytes(self) -> int:
        total = sys.getsizeof(self.matriz)
        for linha in self.matriz:
            total += sys.getsizeof(linha)
            for item in linha:
                total += sys.getsizeof(item)
        return total


class ListaAdjacencia:
    """Representação de grafo via lista de adjacência."""

    def __init__(
        self,
        num_vertices: int,
        direcionado: bool = False,
        ponderado: bool = True,
        permitir_duplicatas: bool = True,
    ):
        if num_vertices <= 0:
            raise ValueError("num_vertices deve ser maior que zero.")
        self.v = num_vertices
        self.direcionado = direcionado
        self.ponderado = ponderado
        self.permitir_duplicatas = permitir_duplicatas
        self.adj: List[List[Tuple[int, float]]] = [[] for _ in range(num_vertices)]
        self.num_arestas = 0

    def _contem_vizinho(self, origem: int, alvo: int) -> bool:
        for viz, _ in self.adj[origem]:
            if viz == alvo:
                return True
        return False

    def inserir_aresta(self, u: int, v: int, peso: float = 1.0) -> None:
        _validar_vertice(u, self.v, "u")
        _validar_vertice(v, self.v, "v")
        w = float(peso) if self.ponderado else 1.0

        # Em modo sem duplicatas, verificar existência custa O(deg(u))
        if not self.permitir_duplicatas and self._contem_vizinho(u, v):
            return

        self.adj[u].append((v, w))
        self.num_arestas += 1

        if not self.direcionado:
            if not self.permitir_duplicatas and self._contem_vizinho(v, u):
                return
            self.adj[v].append((u, w))

    def existe_aresta(self, u: int, v: int) -> bool:
        _validar_vertice(u, self.v, "u")
        _validar_vertice(v, self.v, "v")
        return self._contem_vizinho(u, v)

    def vizinhos(self, u: int) -> List[Tuple[int, float]]:
        _validar_vertice(u, self.v, "u")
        return self.adj[u]

    def memoria_bytes(self) -> int:
        total = sys.getsizeof(self.adj)
        for lista in self.adj:
            total += sys.getsizeof(lista)
            for tupla in lista:
                total += sys.getsizeof(tupla)
                for elem in tupla:
                    total += sys.getsizeof(elem)
        return total


def gerar_arestas(
    num_vertices: int,
    densidade: float,
    direcionado: bool = False,
    seed: int = 42,
) -> List[Tuple[int, int, float]]:
    """Gera conjunto de arestas simples sem laços para uma dada densidade em [0, 1]."""
    rng = random.Random(seed)
    candidatos: List[Tuple[int, int]] = []
    if direcionado:
        for u in range(num_vertices):
            for v in range(num_vertices):
                if u != v:
                    candidatos.append((u, v))
    else:
        for u in range(num_vertices):
            for v in range(u + 1, num_vertices):
                candidatos.append((u, v))

    alvo = int(round(densidade * len(candidatos)))
    alvo = max(0, min(alvo, len(candidatos)))
    escolhidas = rng.sample(candidatos, alvo)
    return [(u, v, round(rng.uniform(1.0, 100.0), 2)) for (u, v) in escolhidas]


def medir_estrutura(
    cls_repr,
    num_vertices: int,
    arestas: List[Tuple[int, int, float]],
    repeticoes: int = 5,
    seed: int = 123,
) -> Dict[str, float]:
    """Mede tempo de inserção, consulta de adjacência, enumeração de vizinhos e memória."""
    rng = random.Random(seed)
    pares_consulta = [
        (rng.randrange(num_vertices), rng.randrange(num_vertices))
        for _ in range(min(2000, max(200, num_vertices * 4)))
    ]
    vertices_viz = [rng.randrange(num_vertices) for _ in range(min(500, max(50, num_vertices)))]

    tempos_insercao: List[float] = []
    tempos_consulta: List[float] = []
    tempos_vizinhos: List[float] = []
    memorias_getsizeof: List[int] = []
    memorias_pico_tracemalloc: List[int] = []

    for _ in range(repeticoes):
        tracemalloc.start()
        t0 = time.perf_counter()
        grafo = cls_repr(num_vertices, direcionado=False, ponderado=True)
        for u, v, w in arestas:
            grafo.inserir_aresta(u, v, w)
        t1 = time.perf_counter()
        _, pico = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        tempos_insercao.append((t1 - t0) * 1000.0)
        memorias_getsizeof.append(grafo.memoria_bytes())
        memorias_pico_tracemalloc.append(pico)

        t2 = time.perf_counter()
        acc_consulta = 0
        for u, v in pares_consulta:
            if grafo.existe_aresta(u, v):
                acc_consulta += 1
        t3 = time.perf_counter()
        tempos_consulta.append((t3 - t2) * 1e6)

        t4 = time.perf_counter()
        acc_viz = 0
        for u in vertices_viz:
            acc_viz += len(grafo.vizinhos(u))
        t5 = time.perf_counter()
        tempos_vizinhos.append((t5 - t4) * 1e6)

        if acc_consulta + acc_viz < 0:
            print(acc_consulta)

    return {
        "insercao_ms_mediana": statistics.median(tempos_insercao),
        "consulta_lote_us_mediana": statistics.median(tempos_consulta),
        "vizinhos_lote_us_mediana": statistics.median(tempos_vizinhos),
        "mem_estrutura_kb": statistics.median(memorias_getsizeof) / 1024.0,
        "mem_pico_tracemalloc_kb": statistics.median(memorias_pico_tracemalloc) / 1024.0,
    }


def rodar_experimentos(
    tamanhos: Optional[List[int]] = None,
    densidades: Optional[List[float]] = None,
    repeticoes: int = 5,
    arquivo_csv: str = "resultados_grafos.csv",
) -> None:
    if tamanhos is None:
        tamanhos = [100, 300, 600]
    if densidades is None:
        densidades = [0.05, 0.25, 0.80]

    print("=== Ambiente Computacional ===")
    print(f"Python: {platform.python_version()} ({platform.architecture()[0]})")
    print(f"SO: {platform.system()} {platform.release()} ({platform.version()})")
    print(f"CPU: {obter_modelo_cpu()} | Núcleos lógicos: {os.cpu_count()}")
    print(f"RAM Total: {obter_ram_total_gb()}")
    print(f"Parâmetros: |V|={tamanhos} | Densidades={densidades} | Repetições={repeticoes}\n")

    linhas_csv = []
    for n in tamanhos:
        for d in densidades:
            arestas = gerar_arestas(n, d, direcionado=False, seed=1000 + n + int(d * 100))
            m_stats = medir_estrutura(MatrizAdjacencia, n, arestas, repeticoes=repeticoes)
            l_stats = medir_estrutura(ListaAdjacencia, n, arestas, repeticoes=repeticoes)

            for nome_repr, stats in [("Matriz", m_stats), ("Lista", l_stats)]:
                registro = {
                    "vertices": n,
                    "densidade": d,
                    "arestas": len(arestas),
                    "representacao": nome_repr,
                    **{k: round(v, 4) for k, v in stats.items()},
                }
                linhas_csv.append(registro)

            print(
                f"|V|={n:4d} | d={d:4.2f} | |E|={len(arestas):6d} || "
                f"Mem(KB) Mat/Lis: {m_stats['mem_estrutura_kb']:7.1f} / {l_stats['mem_estrutura_kb']:7.1f} | "
                f"Ins(ms): {m_stats['insercao_ms_mediana']:6.2f} / {l_stats['insercao_ms_mediana']:6.2f} | "
                f"Cons(us): {m_stats['consulta_lote_us_mediana']:6.1f} / {l_stats['consulta_lote_us_mediana']:6.1f} | "
                f"Viz(us): {m_stats['vizinhos_lote_us_mediana']:6.1f} / {l_stats['vizinhos_lote_us_mediana']:6.1f}"
            )

    with open(arquivo_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(linhas_csv[0].keys()))
        writer.writeheader()
        writer.writerows(linhas_csv)

    print(f"\nResultados exportados para '{arquivo_csv}'.")


if __name__ == "__main__":
    rodar_experimentos()