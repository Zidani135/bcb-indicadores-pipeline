import json
import time
from datetime import date
from pathlib import Path

import requests
import socket
import urllib3.util.connection as conexao_urllib3


conexao_urllib3.allowed_gai_family = lambda: socket.AF_INET
SERIE_DOLAR = 1
DATA_INICIAL = "01/01/2020"
DATA_FINAL = date.today().strftime("%d/%m/%Y")
MAX_TENTATIVAS = 3

url = (
    f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{SERIE_DOLAR}/dados"
    f"?formato=json&dataInicial={DATA_INICIAL}&dataFinal={DATA_FINAL}"
)

dados = None
for tentativa in range(1, MAX_TENTATIVAS + 1):
    try:
        print(f"Tentativa {tentativa} de {MAX_TENTATIVAS}...")
        resposta = requests.get(url, timeout=30)
        resposta.raise_for_status()
        dados = resposta.json()
        break
    except requests.RequestException as erro:
        print(f"Falhou: {erro.__class__.__name__}")
        if tentativa < MAX_TENTATIVAS:
            espera = tentativa * 10
            print(f"Aguardando {espera}s pra tentar de novo...")
            time.sleep(espera)

if dados is None:
    raise SystemExit("API do Banco Central indisponível no momento. Tente novamente mais tarde.")

pasta = Path("data/raw")
pasta.mkdir(parents=True, exist_ok=True)
arquivo = pasta / f"dolar_ptax_{date.today():%Y%m%d}.json"
arquivo.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"Registros baixados: {len(dados)}")
print(f"Primeiro: {dados[0]}")
print(f"Último: {dados[-1]}")
print(f"Salvo em: {arquivo}")