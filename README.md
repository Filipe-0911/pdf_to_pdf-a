# Conversor de PDF para PDF/A

Script em Python para converter automaticamente todos os arquivos `.pdf` da pasta `arquivos_pdf` para o formato **PDF/A** (padrão `PDF/A-2b`) e salvar os resultados na pasta `arquivos_pdfa`.

## Estrutura de pastas

```text
.
├── arquivos_pdf/      # Coloque aqui os arquivos .pdf originais
├── arquivos_pdfa/     # Os arquivos convertidos em PDF/A serão salvos aqui
└── converter_pdfa.py  # Script principal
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
