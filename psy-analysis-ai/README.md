# IA Clínica de Psicanálise - Case Prático


## Como Rodar

**Instale as dependências:**
   ``` bash
   pip install openai pydantic langgraph
```

Para executar o pipeline:

```Bash
python pipeline.py
```
obs: O projeto está configurado por padrão no modo mock, por conta do erro que eu tive ao utilizar a API, conforme abordei no NOTES.md


## Como Funciona o Pipeline
O sistema processa os arquivos da pasta data/input/ seguindo este fluxo:

Generation Node: Lê o texto e gera uma análise clínica (simulada ou via LLM).

Validation Node: Recebe o JSON cru e valida contra o Schema Pydantic.

Verifica tipos de dados e regras de negócio (ex: mínimo de 3 temas).

Captura erros de formatação sem quebrar a execução.

Output: Salva os resultados consolidados em results.json.

## Escolha de Prompts
Os templates estão na pasta prompts/:

v1 : Prompt básico e aberto.

v2 : Prompt otimizado com System Persona e regras de formatação JSON rígidas.

Para trocar a versão: Altere o parâmetro prompt_version="v1" na função main dentro do arquivo pipeline.py.

## Os Resultados
O arquivo gerado results.json contém:

ok: true se o laudo passou na validação.

output: O objeto JSON estruturado (Análise, Temas, Hipóteses, Risco, Laudo).

errors: Lista de erros de validação (caso ok seja false).