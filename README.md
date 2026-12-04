# ConfereCópia

Português · [English](README.en.md)

Copiou suas fotos para um HD externo e quer saber se chegaram inteiras? O ConfereCópia compara duas pastas, percorre as subpastas e mostra o caminho de cada diferença. Arquivos de mesmo tamanho passam por uma comparação de conteúdo com SHA-256.

Funciona no terminal com Python 3.9 ou superior. Usa apenas a biblioteca padrão, trabalha offline e abre os arquivos somente para leitura.

## Conferir uma cópia

Baixe o projeto em **Code → Download ZIP**, extraia o ZIP e abra o terminal na pasta que contém `confere_copia.py`. O primeiro caminho é a origem e o segundo é a cópia. Se o backup está em `E:\Backup\Fotos`, passe a pasta `Fotos` inteira como segundo caminho.

**Windows (PowerShell)**

```powershell
py -3 confere_copia.py "C:\Fotos de família" "E:\Backup\Fotos de família"
```

**Linux ou macOS**

```sh
python3 confere_copia.py "$HOME/Fotos" "/Volumes/Backup/Fotos"
```

As mensagens aparecem em português por padrão. Para conferir a cópia em inglês, acrescente `--lang en` ao comando. Para ver a ajuda em inglês, use `python confere_copia.py --lang en --help`.

Exemplo de resultado quando uma foto falta e outra tem conteúdo alterado, apesar de manter o tamanho original:

```text
AUSENTE  "2024/praia.jpg"  (faltando na cópia)
DIFERENTE  "2025/festa.jpg"  (conteúdos diferentes)
Diferenças encontradas. Arquivos idênticos: 38.
```

Um arquivo **ausente** existe só na origem. Um arquivo **extra** existe só na cópia. O programa também detecta pastas vazias e caminhos que são arquivos de um lado e pastas do outro. Use os caminhos do relatório para revisar sua cópia.

## Usar em scripts

Acrescente `--json` para obter os campos `codigo`, `arquivos_identicos` e `ocorrencias`. Cada ocorrência contém `estado`, `caminho` e `detalhe`. O relatório JSON usa os mesmos campos e valores em ambos os idiomas para que os scripts existentes continuem funcionando.

| Código de saída | O que aconteceu |
| --- | --- |
| `0` | As duas árvores conferem. |
| `1` | A conferência terminou e encontrou diferenças. |
| `2` | A conferência ficou incompleta. Consulte os erros antes de confiar na cópia. |

## O que entra na conferência

- Os nomes relativos são comparados exatamente, inclusive maiúsculas, minúsculas e acentos. Os dados dos arquivos são lidos em blocos de 1 MiB. Permissões, datas, fluxos alternativos de dados e outros metadados ficam fora da comparação.
- Use duas pastas distintas, uma fora da outra, e deixe os arquivos em repouso até a conclusão. Uma verificação de diretórios em uso não produz um retrato de um único instante.
- Links simbólicos, junções do Windows, outros pontos de reanálise e arquivos especiais geram código `2`. Quando o inventário de qualquer pasta fica incompleto, a comparação para antes de classificar os caminhos. Para arquivos de nuvem, prefira verificar uma cópia local comum.

## Contribuir

Para relatar um problema, abra uma issue com a versão do Python, o sistema operacional, o código de saída e um exemplo mínimo usando nomes fictícios. Para propor uma correção, inclua um caso que reproduza o comportamento e rode a suíte na raiz do projeto:

```sh
python -m unittest discover -s tests -v
```

A suíte usa pastas temporárias. O fluxo do GitHub Actions está configurado para executar nos três sistemas. A [licença MIT](LICENSE) permite reutilizar e adaptar o código.
