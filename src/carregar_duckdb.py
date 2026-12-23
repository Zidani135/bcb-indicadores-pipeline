import json
from datetime import datetime
from pathlib import Path

import duckdb

from extrair_series import SERIES

BANCO = Path("data/bcb.duckdb")


def arquivo_mais_recente(nome: str) -> Path:
    pasta = Path("data/raw") / nome
    arquivos = sorted(pasta.glob(f"{nome}_*.json"))
    if not arquivos:
        raise SystemExit(f"Nenhum raw encontrado para {nome}. Rode a extração antes.")
    return arquivos[-1]


def criar_tabela(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS indicadores (
            serie_codigo INTEGER NOT NULL,
            serie_nome VARCHAR NOT NULL,
            data DATE NOT NULL,
            valor DOUBLE NOT NULL,
            atualizado_em TIMESTAMP NOT NULL DEFAULT now(),
            PRIMARY KEY (serie_codigo, data)
        )
        """
    )


def carregar_serie(con: duckdb.DuckDBPyConnection, codigo: int, nome: str) -> int:
    arquivo = arquivo_mais_recente(nome)
    dados = json.loads(arquivo.read_text(encoding="utf-8"))

    linhas = [
        (
            codigo,
            nome,
            datetime.strptime(item["data"], "%d/%m/%Y").date(),
            float(item["valor"]),
        )
        for item in dados
    ]

    con.executemany(
        """
        INSERT INTO indicadores (serie_codigo, serie_nome, data, valor)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (serie_codigo, data)
        DO UPDATE SET
            valor = excluded.valor,
            atualizado_em = now()
        """,
        linhas,
    )
    return len(linhas)


if __name__ == "__main__":
    BANCO.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(BANCO))
    criar_tabela(con)

    for codigo, nome in SERIES.items():
        total = carregar_serie(con, codigo, nome)
        print(f"{nome}: {total} registros processados")

    print("\nResumo da tabela:")
    for nome, total, inicio, fim in con.execute(
        """
        SELECT serie_nome, count(*), min(data), max(data)
        FROM indicadores
        GROUP BY serie_nome
        ORDER BY serie_nome
        """
    ).fetchall():
        print(f"  {nome}: {total} linhas, de {inicio} até {fim}")

    con.close()