"""Confira duas árvores de arquivos sem modificá-las. Requer Python 3.9+."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


def tipo(info):
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return "link ou ponto de reanálise"
    if stat.S_ISREG(info.st_mode):
        return "arquivo"
    if stat.S_ISDIR(info.st_mode):
        return "pasta"
    return "link ou arquivo especial"


def inventario(raiz, lado, registrar):
    entradas = {}
    pendentes = [Path(".")]
    while pendentes:
        pasta = pendentes.pop()
        try:
            with os.scandir(raiz / pasta) as itens:
                for item in itens:
                    caminho = pasta / item.name
                    try:
                        info = os.stat(item.path, follow_symlinks=False)
                    except OSError as erro:
                        registrar("erro", caminho, f"{lado}: {erro.strerror}")
                        continue
                    categoria = tipo(info)
                    entradas[caminho.as_posix()] = (categoria, info)
                    if categoria == "pasta":
                        pendentes.append(caminho)
                    elif categoria != "arquivo":
                        registrar("erro", caminho, f"{lado}: {categoria} fora da verificação")
        except OSError as erro:
            registrar("erro", pasta, f"{lado}: {erro.strerror}")
    return entradas


def assinatura(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def resumo_sha256(caminho, esperado):
    digest = hashlib.sha256()
    if assinatura(caminho.lstat()) != assinatura(esperado):
        raise ValueError("arquivo alterado antes da leitura")
    with caminho.open("rb") as arquivo:
        aberto = os.fstat(arquivo.fileno())
        if aberto.st_size != esperado.st_size:
            raise ValueError("arquivo alterado antes da leitura")
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            digest.update(bloco)
        if assinatura(os.fstat(arquivo.fileno())) != assinatura(aberto):
            raise ValueError("arquivo alterado durante a leitura")
    if assinatura(caminho.lstat()) != assinatura(esperado):
        raise ValueError("arquivo substituído durante a leitura")
    return digest.digest()


def conferir(origem, copia):
    ocorrencias = []
    conferidos = 0

    def registrar(estado, caminho, detalhe):
        ocorrencias.append(dict(estado=estado, caminho=Path(caminho).as_posix(), detalhe=detalhe))

    try:
        for caminho in (origem, copia):
            if tipo(caminho.lstat()) != "pasta":
                raise ValueError(f"selecione uma pasta comum: {caminho}")
        origem, copia = origem.resolve(), copia.resolve()
        if origem.samefile(copia) or origem in copia.parents or copia in origem.parents:
            raise ValueError("selecione pastas distintas, uma fora da outra")
        fonte = inventario(origem, "origem", registrar)
        destino = inventario(copia, "cópia", registrar)
        # Um inventário incompleto não permite concluir que um caminho está ausente.
        if not ocorrencias:
            for nome in sorted(fonte.keys() | destino.keys()):
                if nome not in fonte:
                    registrar("extra", nome, "presente somente na cópia")
                elif nome not in destino:
                    registrar("ausente", nome, "faltando na cópia")
                elif fonte[nome][0] != destino[nome][0]:
                    registrar("tipo", nome, f"{fonte[nome][0]} na origem e {destino[nome][0]} na cópia")
                elif fonte[nome][0] == "arquivo":
                    info_a, info_b = fonte[nome][1], destino[nome][1]
                    if info_a.st_size != info_b.st_size:
                        registrar("diferente", nome, "tamanhos diferentes")
                        continue
                    try:
                        a = resumo_sha256(origem / nome, info_a)
                        b = resumo_sha256(copia / nome, info_b)
                    except (OSError, ValueError) as erro:
                        registrar("erro", nome, str(erro))
                        continue
                    if a != b:
                        registrar("diferente", nome, "conteúdos diferentes")
                    else:
                        conferidos += 1
    except (OSError, ValueError, RuntimeError) as erro:
        registrar("erro", ".", str(erro))
    ocorrencias.sort(key=lambda item: (item["caminho"], item["detalhe"]))
    codigo = 2 if any(item["estado"] == "erro" for item in ocorrencias) else int(bool(ocorrencias))
    return dict(codigo=codigo, arquivos_identicos=conferidos, ocorrencias=ocorrencias)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origem", type=Path, help="pasta com os arquivos originais")
    parser.add_argument("copia", type=Path, help="pasta da cópia que deseja conferir")
    parser.add_argument("--json", action="store_true", help="emitir relatório JSON")
    args = parser.parse_args()
    resultado = conferir(args.origem, args.copia)
    if args.json:
        print(json.dumps(resultado, ensure_ascii=True, indent=2))
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="backslashreplace")
        for item in resultado["ocorrencias"]:
            nome = json.dumps(item["caminho"], ensure_ascii=False)
            print(f'{item["estado"].upper()}  {nome}  ({item["detalhe"]})')
        mensagens = ["Cópia conferida.", "Diferenças encontradas.", "Verificação incompleta."]
        print(f'{mensagens[resultado["codigo"]]} Arquivos idênticos: {resultado["arquivos_identicos"]}.')
    return resultado["codigo"]


if __name__ == "__main__":
    sys.exit(main())
