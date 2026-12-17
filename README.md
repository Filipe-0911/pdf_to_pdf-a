# Conversor de PDF para PDF/A

Script em Python para converter automaticamente todos os arquivos `.pdf` da pasta `arquivos_pdf` para o formato **PDF/A** (padrão `PDF/A-2b`) e salvar os resultados na pasta `arquivos_pdfa`.

## Estrutura de pastas

```text
.
├── arquivos_pdf/      # Coloque aqui os arquivos .pdf originais
├── arquivos_pdfa/     # Os arquivos convertidos em PDF/A serão salvos aqui
├── converter_pdfa.py  # Script de conversão para PDF/A
└── verificar_pdfa.py  # Script de verificação recursiva de PDF/A
```

## Pré-requisitos

- **Python 3.10+** (usa apenas a biblioteca padrão do Python)
- **Ghostscript** (`gs` no Linux/macOS ou `gswin64c` no Windows)

No Ubuntu/Debian, caso ainda não esteja instalado:

```bash
sudo apt install ghostscript
```

## Como usar

1. Coloque seus arquivos `.pdf` dentro da pasta `arquivos_pdf`.
2. Execute o script:

```bash
python3 converter_pdfa.py
```

3. Os documentos convertidos aparecerão em `arquivos_pdfa` com o mesmo nome.

### Opções úteis

- Escolher outra versão do padrão PDF/A (`1` = PDF/A-1b, `2` = PDF/A-2b, `3` = PDF/A-3b):
  ```bash
  python3 converter_pdfa.py --pdfa 1
  ```
- Não reconverter arquivos que já existem em `arquivos_pdfa`:
  ```bash
  python3 converter_pdfa.py --ignorar-existentes
  ```
- Processar também subpastas dentro de `arquivos_pdf`:
  ```bash
  python3 converter_pdfa.py --recursivo
  ```

## Verificar se os arquivos estão em PDF/A

O script `verificar_pdfa.py` percorre **recursivamente** a pasta `arquivos_pdfa` (incluindo subpastas) e verifica se todos os arquivos possuem cabeçalho PDF válido e metadados do padrão PDF/A (`pdfaid:part` e `pdfaid:conformance`).

```bash
python3 verificar_pdfa.py
```

O script retorna código de saída `0` se todos os arquivos forem PDF/A válidos, ou `1` caso algum arquivo seja inválido.

### Opções úteis do verificador

- Exibir apenas os arquivos que **não** estão em PDF/A:
  ```bash
  python3 verificar_pdfa.py --somente-erros
  ```
- Exigir também o perfil de saída `OutputIntent (/GTS_PDFA1)`:
  ```bash
  python3 verificar_pdfa.py --exigir-output-intent
  ```
- Verificar outra pasta específica:
  ```bash
  python3 verificar_pdfa.py --pasta /caminho/da/pasta
  ```
