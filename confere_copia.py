"""Confira duas árvores de arquivos sem modificá-las. Requer Python 3.9+."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


INGLES = {
    __doc__: "Compare two directory trees without modifying them. Requires Python 3.9+.",
    "origem": "source",
    "cópia": "copy",
    "pasta": "directory",
    "arquivo": "file",
    "link ou ponto de reanálise": "link or reparse point",
    "link ou arquivo especial": "link or special file",
    "{lado}: {categoria} fora da verificação": "{lado}: cannot verify a {categoria}",
    "arquivo alterado antes da leitura": "file changed before it could be read",
    "arquivo alterado durante a leitura": "file changed while being read",
    "arquivo substituído durante a leitura": "file was replaced while being read",
    "selecione uma pasta comum: {caminho}": "choose a regular directory: {caminho}",
    "selecione pastas distintas, uma fora da outra": "choose separate directories, neither inside the other",
    "presente somente na cópia": "only present in the copy",
    "faltando na cópia": "missing from the copy",
    "{a} na origem e {b} na cópia": "{a} in the source, {b} in the copy",
    "tamanhos diferentes": "file sizes differ",
    "conteúdos diferentes": "file contents differ",
    "erro": "error",
    "extra": "extra",
    "ausente": "missing",
    "tipo": "type mismatch",
    "diferente": "different",
    "Cópia conferida.": "Copy verified.",
    "Diferenças encontradas.": "Differences found.",
    "Verificação incompleta.": "Verification incomplete.",
    "Arquivos idênticos": "Identical files",
    "pasta com os arquivos originais": "directory containing the original files",
    "pasta da cópia que deseja conferir": "directory containing the copy to verify",
    "emitir relatório JSON": "output a JSON report",
    "idioma das mensagens (padrão: pt)": "language for messages (default: pt)",
}


def tipo(info):
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return "link ou ponto de reanálise"
    if stat.S_ISREG(info.st_mode):
        return "arquivo"
    if stat.S_ISDIR(info.st_mode):
        return "pasta"
    return "link ou arquivo especial"


def inventario(raiz, lado, registrar, traduzir=str):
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
                        detalhe = traduzir("{lado}: {categoria} fora da verificação")
                        registrar("erro", caminho, detalhe.format(lado=lado, categoria=traduzir(categoria)))
        except OSError as erro:
            registrar("erro", pasta, f"{lado}: {erro.strerror}")
    return entradas


def assinatura(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def resumo_sha256(caminho, esperado, traduzir=str):
    digest = hashlib.sha256()
    if assinatura(caminho.lstat()) != assinatura(esperado):
        raise ValueError(traduzir("arquivo alterado antes da leitura"))
    with caminho.open("rb") as arquivo:
        aberto = os.fstat(arquivo.fileno())
        if aberto.st_size != esperado.st_size:
            raise ValueError(traduzir("arquivo alterado antes da leitura"))
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            digest.update(bloco)
        if assinatura(os.fstat(arquivo.fileno())) != assinatura(aberto):
            raise ValueError(traduzir("arquivo alterado durante a leitura"))
    if assinatura(caminho.lstat()) != assinatura(esperado):
        raise ValueError(traduzir("arquivo substituído durante a leitura"))
    return digest.digest()


def conferir(origem, copia, traduzir=str):
    ocorrencias = []
    conferidos = 0

    def registrar(estado, caminho, detalhe):
        ocorrencias.append(dict(estado=estado, caminho=Path(caminho).as_posix(), detalhe=detalhe))

    try:
        for caminho in (origem, copia):
            if tipo(caminho.lstat()) != "pasta":
                raise ValueError(traduzir("selecione uma pasta comum: {caminho}").format(caminho=caminho))
        origem, copia = origem.resolve(), copia.resolve()
        if origem.samefile(copia) or origem in copia.parents or copia in origem.parents:
            raise ValueError(traduzir("selecione pastas distintas, uma fora da outra"))
        fonte = inventario(origem, traduzir("origem"), registrar, traduzir)
        destino = inventario(copia, traduzir("cópia"), registrar, traduzir)
        # Um inventário incompleto não permite concluir que um caminho está ausente.
        if not ocorrencias:
            for nome in sorted(fonte.keys() | destino.keys()):
                if nome not in fonte:
                    registrar("extra", nome, traduzir("presente somente na cópia"))
                elif nome not in destino:
                    registrar("ausente", nome, traduzir("faltando na cópia"))
                elif fonte[nome][0] != destino[nome][0]:
                    detalhe = traduzir("{a} na origem e {b} na cópia")
                    registrar("tipo", nome, detalhe.format(a=traduzir(fonte[nome][0]), b=traduzir(destino[nome][0])))
                elif fonte[nome][0] == "arquivo":
                    info_a, info_b = fonte[nome][1], destino[nome][1]
                    if info_a.st_size != info_b.st_size:
                        registrar("diferente", nome, traduzir("tamanhos diferentes"))
                        continue
                    try:
                        a = resumo_sha256(origem / nome, info_a, traduzir)
                        b = resumo_sha256(copia / nome, info_b, traduzir)
                    except (OSError, ValueError) as erro:
                        registrar("erro", nome, str(erro))
                        continue
                    if a != b:
                        registrar("diferente", nome, traduzir("conteúdos diferentes"))
                    else:
                        conferidos += 1
    except (OSError, ValueError, RuntimeError) as erro:
        registrar("erro", ".", str(erro))
    ocorrencias.sort(key=lambda item: (item["caminho"], item["detalhe"]))
    codigo = 2 if any(item["estado"] == "erro" for item in ocorrencias) else int(bool(ocorrencias))
    return dict(codigo=codigo, arquivos_identicos=conferidos, ocorrencias=ocorrencias)


def main():
    seletor = argparse.ArgumentParser(add_help=False)
    seletor.add_argument("--lang", choices=("pt", "en"), default="pt")
    idioma, _ = seletor.parse_known_args()
    traduzir = INGLES.__getitem__ if idioma.lang == "en" else str
    parser = argparse.ArgumentParser(description=traduzir(__doc__))
    parser.add_argument("origem", metavar=traduzir("origem"), type=Path, help=traduzir("pasta com os arquivos originais"))
    parser.add_argument("copia", metavar="copy" if idioma.lang == "en" else "copia", type=Path,
                        help=traduzir("pasta da cópia que deseja conferir"))
    parser.add_argument("--lang", choices=("pt", "en"), default="pt", help=traduzir("idioma das mensagens (padrão: pt)"))
    parser.add_argument("--json", action="store_true", help=traduzir("emitir relatório JSON"))
    args = parser.parse_args()
    resultado = conferir(args.origem, args.copia, str if args.json else traduzir)
    if args.json:
        print(json.dumps(resultado, ensure_ascii=True, indent=2))
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="backslashreplace")
        for item in resultado["ocorrencias"]:
            nome = json.dumps(item["caminho"], ensure_ascii=False)
            print(f'{traduzir(item["estado"]).upper()}  {nome}  ({item["detalhe"]})')
        mensagens = ["Cópia conferida.", "Diferenças encontradas.", "Verificação incompleta."]
        print(f'{traduzir(mensagens[resultado["codigo"]])} {traduzir("Arquivos idênticos")}: {resultado["arquivos_identicos"]}.')
    return resultado["codigo"]


if __name__ == "__main__":
    sys.exit(main())
