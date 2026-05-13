import httpx, functools
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime

app = FastAPI(title="API de CEP", description="Wrapper com cache para consulta de CEP (ViaCEP)")

cache: dict[str,dict] = {}

class Endereco(BaseModel):
    cep: str; logradouro: str; bairro: str
    cidade: str; estado: str; ibge: str
    consultado_em: str

async def buscar_viacep(cep: str) -> dict:
    cep_limpo = "".join(c for c in cep if c.isdigit())
    if len(cep_limpo) != 8:
        raise HTTPException(400, "CEP deve ter 8 dígitos")
    if cep_limpo in cache:
        return {**cache[cep_limpo], "cache": True}
    async with httpx.AsyncClient(timeout=8) as client:
        r = await client.get(f"https://viacep.com.br/ws/{cep_limpo}/json/")
    if r.status_code != 200 or r.json().get("erro"):
        raise HTTPException(404, "CEP não encontrado")
    data = r.json()
    result = {"cep":data["cep"],"logradouro":data["logradouro"],"bairro":data["bairro"],
              "cidade":data["localidade"],"estado":data["uf"],"ibge":data["ibge"],
              "consultado_em":datetime.now().isoformat(),"cache":False}
    cache[cep_limpo] = result
    return result

@app.get("/cep/{cep}", tags=["CEP"])
async def consultar(cep: str):
    return await buscar_viacep(cep)

@app.get("/cache/stats", tags=["Admin"])
def cache_stats():
    return {"total_ceps_cacheados": len(cache), "ceps": list(cache.keys())}

@app.delete("/cache", tags=["Admin"])
def limpar_cache():
    n = len(cache); cache.clear()
    return {"cleared": n}
