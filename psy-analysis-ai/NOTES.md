# Notas de Desenvolvimento

## Abordagem do Problema
O objetivo foi criar um pipeline robusto capaz de transformar dados não estruturados em dados estruturados (JSON) para tomada de decisão.
Utilizei LangGraph para orquestrar o fluxo linear (Leitura -> Geração -> Validação) e Pydantic para garantir Type Safety. Como na área da saúde a validade dos dados é extremamente importante para não colocar em risco a vida de qualquer paciente, tal abordagem foi útil e necessária para evitar alucinações

## Decisões Técnicas

### Mock vs API Real
Durante o desenvolvimento, optei por entregar o projeto configurado com um Mock
* **Motivo:** Tentei utilizar a API Real, porém recebi o seguinte erro: " Error code: 429 - {'error': {'message': 'Your account is not active, please check your billing details on our website.', 'type': 'billing_not_active', 'param': None, 'code': 'billing_not_active'}} ".
Portanto, acabei optando por utilizar Mock, assim é possível avaliar o código imediatamente.


### Prompt Engineering (v1 vs v2)
* **Prompt v1 :** Aberto e sujeito a erros de parse.
* **Prompt v2 :** Utiliza a técnica de Persona de especialista clinico e One-Shot/Schema Definitio* para forçar a saída JSON, duas coisas feitas com o objetivo de reduzir a chance de falha no nó de validação.

### Validação 
Implementei validadores de tamanho (`min_length`, `max_length`) nas listas de temas e hipóteses. Se o mock retornar menos itens do que o protocolo clínico exige, o sistema captura o erro no nó de validação antes de salvar.

