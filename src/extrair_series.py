import json
import socket
import time
from datetime import date, timedelta
from pathlib import Path

import duckdb
import requests
import urllib3.util.connection as conexao_urllib3

conexao_urllib3.allowed_gai_family = lambda: socket.AF_INET

SERIES = {
    1: "dolar_ptax",
    432: "selic_meta",
    433: "ipca",
}

MAX_TENTATIVAS = 3
DATA_INICIAL_PADRAO = date(2020, 1, 1)
OVERLAP_DIAS = {
    1: 7,     # dólar PTAX, diário
    432: 7,   # Selic meta, diária
    433: 45,  # IPCA, mensal e sujeito a revisão
}
BANCO = Path("data/bcb.duckdb")


def baixar_serie(codigo: int, data_inicial: date, data_final: date) -> list[dict]:
    url = (
        f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
        f"?formato=json"
        f"&dataInicial={data_inicial:%d/%m/%Y}"
        f"&dataFinal={data_final:%d/%m/%Y}"
    )

    for tentativa in range(1, MAX_TENTATIVAS + 1):
        try:
            print(f"  tentativa {tentativa} de {MAX_TENTATIVAS}...")
            resposta = requests.get(url, timeout=30)
            resposta.raise_for_status()
            return resposta.json()
        except requests.RequestException as erro:
            print(f"  falhou: {erro.__class__.__name__}")
            if tentativa < MAX_TENTATIVAS:
                espera = tentativa * 10
                print(f"  aguardando {espera}s pra tentar de novo...")
                time.sleep(espera)

    raise SystemExit(
        f"API do Banco Central indisponível para a série {codigo}. "
        "Tente novamente mais tarde."
    )


def salvar_raw(nome: str, dados: list[dict]) -> Path:
    pasta = Path("data/raw") / nome
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / f"{nome}_{date.today():%Y%m%d}.json"
    arquivo.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return arquivo


def data_inicial_incremental(codigo: int) -> date:
    """Última data já carregada menos o overlap; sem banco, carga completa."""
    if not BANCO.exists():
        return DATA_INICIAL_PADRAO

    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        resultado = con.execute(
            "SELECT max(data) FROM indicadores WHERE serie_codigo = ?",
            [codigo],
        ).fetchone()
    except duckdb.CatalogException:
        return DATA_INICIAL_PADRAO
    finally:
        con.close()

    ultima_data = resultado[0] if resultado else None
    if ultima_data is None:
        return DATA_INICIAL_PADRAO
    return ultima_data - timedelta(days=OVERLAP_DIAS[codigo])


if __name__ == "__main__":
    hoje = date.today()

    for codigo, nome in SERIES.items():
        inicio = data_inicial_incremental(codigo)
        print(f"Baixando {nome} (série {codigo}) de {inicio} até {hoje}...")
        dados = baixar_serie(codigo, inicio, hoje)
        arquivo = salvar_raw(nome, dados)
        print(f"  registros: {len(dados)}")
        if dados:
            print(f"  primeiro: {dados[0]}")
            print(f"  último: {dados[-1]}")
        print(f"  salvo em: {arquivo}")