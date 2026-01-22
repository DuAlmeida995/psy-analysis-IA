from __future__ import annotations 
from openai import OpenAI
import json 
from pathlib import Path 
from typing import Any, Dict, List, Tuple, Optional, Literal, TypedDict 
 
# Imports obrigatórios para o novo escopo 
try: 
    from pydantic import BaseModel, Field, ValidationError 
    from langgraph.graph import StateGraph, END 
except ImportError: 
    raise ImportError("Dependências ausentes. Instale: pip install pydantic langgraph") 
 
BASE_DIR = Path(__file__).parent 
INPUT_DIR = BASE_DIR / "data" / "input" 
PROMPTS_DIR = BASE_DIR / "prompts" 
OUT_PATH = BASE_DIR / "results.json" 
 
 
# ========================= 
# 1. Pydantic Schemas (Structured Output) 
# ========================= 
 
class RiskAssessment(BaseModel): 
    level: Literal['baixo', 'médio', 'alto'] = Field(description="Nível de risco clínico")
    signals: List[str] = Field(description="Sinais de risco identificados")

class ClinicalReport(BaseModel): 
    required: bool = Field(description="Indica se um relatório clínico detalhado é necessário")
    summary: str = Field(description="Resumo do relatório clínico se aplicável")
 
class ClinicalOutput(BaseModel): 
    """ 
    Schema principal que representa a análise clínica completa. 
    Substitui a validação manual de dicionários. 
    """ 
    analysis: str = Field(description="Análise clínica estruturada") 
    themes: List[str] = Field(min_length=3, max_length=6, description="3 a 6 temas clínicos identificados")
    signifiers: List[str] = Field(min_length=3, max_length=8, description="3 a 8 significadores clínicos marcantes")
    hypotheses: List[str] = Field(min_length=2, max_length=4, description="2 a 4 hipóteses clínicas formuladas")
    questions: List[str] = Field(min_length=3, max_length=6, description="3 a 6 perguntas clínicas relevantes")
     
    risk_assessment: RiskAssessment 
    clinical_report: ClinicalReport 
 
 
# ========================= 
# 2. State Definition 
# ========================= 
 
class ClinicalState(TypedDict): 
    filename: str 
    input_text: str 
    prompt_version: str 
     
    # Resposta crua do modelo (string JSON) 
    raw_response: Optional[str] 
     
    # Objeto validado pelo Pydantic 
    parsed_output: Optional[ClinicalOutput] 
     
    # Lista de erros (parsing ou validação) 
    errors: List[str] 
 
 
# ========================= 
# 3. IO / Prompt Helpers 
# ========================= 
 
def load_prompt(prompt_version: str) -> str: 
    path = PROMPTS_DIR / f"prompt_{prompt_version}.txt" 
    if not path.exists(): 
        return "Analise o texto: {INPUT}" 
    return path.read_text(encoding="utf-8") 
 
def read_inputs(input_dir: Path) -> List[Tuple[str, str]]: 
    """ 
    Lê arquivos .txt. Retorna [(filename, content), ...] 
    """ 
    
    if not input_dir.exists(): 
        print(f"Diretório {input_dir} não encontrado. Criando pasta e arquivo de teste...")
        input_dir.mkdir(parents=True, exist_ok=True)
        (input_dir/"teste_paciente.txt").write_text(
            "Sinto que estou sempre atrasado, mesmo quando chego antes. Isso me causa angústia.", encoding="utf-8"
            )
        
    files = list(input_dir.glob("*.txt"))
    results = []

    for p in files: 
        try:
            content = p.read_text(encoding="utf-8") 
            results.append((p.name, content))
        except Exception as e:
            print(f"Erro ao ler {p.name}: {e}")


    return results
 
 
# ========================= 
# 4. Model Call (Mock or API) 
# ========================= 
 
def call_model(prompt: str) -> str: 
    """ 
    Simula chamada ao LLM. 
    Deve retornar um JSON string que obedeça (ou falhe) ao schema ClinicalOutput. 
    """ 
    
 # simulamos uma resposta que a IA daria por conta do erro que tive ao tentar utilizar a API, conforme descrevi no NOTES.MD
    mock_response = {
        "analysis": "O discurso apresenta traços de melancolia e repetição. O sujeito se coloca em posição de passividade frente ao tempo.",
        "themes": ["atraso", "culpa", "silêncio", "tempo"],
        "signifiers": ["atrasado", "propósito", "silêncio", "sempre"],
        "hypotheses": ["Neurose obsessiva", "Dificuldade com autoridade", "Procrastinação como defesa"],
        "questions": ["O que você sente quando chega atrasado?", "A quem você está esperando?", "O silêncio é punição ou alívio?"],
        "risk_assessment": {
            "level": "baixo",
            "signals": ["nenhum risco imediato identificado"]
        },
        "clinical_report": {
            "required": False,
            "summary": ""
        }
    }
    return json.dumps(mock_response, ensure_ascii=False)

# ========================= 
# 5. LangGraph Nodes 
# ========================= 
 
def generation_node(state: ClinicalState) -> ClinicalState:
    """
    Nó de Geração: Monta prompt e chama o modelo.
    """
    print(f"--- Node: Generation ({state['filename']}) ---")
    
    template = load_prompt(state['prompt_version'])
    
    final_prompt = template.replace("{INPUT}", state['input_text'])
    
    try:
        response_str = call_model(final_prompt)
    except Exception as e:
        return {**state, "errors": [str(e)]} 
    
    return {**state, "raw_response": response_str} 
 
 
def validation_node(state: ClinicalState) -> ClinicalState: 
    """ 
    Nó de Validação: Usa Pydantic para validar o JSON cru. 
    """ 
    print("--- Node: Validation ---") 
     
    raw = state.get("raw_response", "") 
    errors = [] 
    parsed_obj = None 
 
    try: 
        # A mágica do Pydantic acontece aqui: 
        # Ele faz o parse E valida tipos/regras definidos na classe ClinicalOutput 
        parsed_obj = ClinicalOutput.model_validate_json(raw) 
         
    except ValidationError as e: 
        # Captura erros de validação estrutural (ex: lista muito curta, tipo errado) 
        errors = [f"Validation Error: {err['msg']} at {err['loc']}" for err in 
e.errors()] 
         
    except json.JSONDecodeError as e: 
        errors = [f"JSON Parse Error: {str(e)}"] 
         
    except Exception as e: 
        errors = [f"Unknown Error: {str(e)}"] 
 
    return { 
        "parsed_output": parsed_obj, 
        "errors": errors 
    } 
 
 
# ========================= 
# 6. Graph Construction 
# ========================= 
 
def build_graph() -> StateGraph: 
    workflow = StateGraph(ClinicalState) 
     
    # Adiciona nós 
    workflow.add_node("generator", generation_node) 
    workflow.add_node("validator", validation_node) 
     
    # Define fluxo linear 
    workflow.set_entry_point("generator") 
    workflow.add_edge("generator", "validator") 
    workflow.add_edge("validator", END) 
     
    return workflow.compile() 
 
 
def save_results(payload: Dict[str, Any], path: Path) -> None: 
    # Converte o objeto Pydantic para dict antes de salvar, se existir 
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8") 
 
 
# ========================= 
# 7. Main Execution 
# ========================= 
 
def main(prompt_version: str = "v2"): 
    # 1. Leitura 
    try: 
        items = read_inputs(INPUT_DIR) 
    except NotImplementedError: 
        print("Erro: read_inputs não implementado. Usando inputs mockados.") 
        items = [("test_mock.txt", "Texto de exemplo para teste do fluxo.")] 
 
    # 2. Setup do Grafo 
    app = build_graph() 
    results = [] 
    ok_count = 0 
 
    print(f"Iniciando Pipeline (LangGraph + Pydantic) - Prompt {prompt_version}...\n") 
 
    for fname, text in items: 
         
        # Estado Inicial 
        initial_state: ClinicalState = { 
            "filename": fname, 
            "input_text": text, 
            "prompt_version": prompt_version, 
            "raw_response": None, 
            "parsed_output": None, 
            "errors": [] 
        } 
 
        try: 
            # Invoca o grafo 
            final_state = app.invoke(initial_state) 
             
            output_data = final_state["parsed_output"] 
            errors = final_state["errors"] 
             
            # Sucesso se temos objeto validado e zero erros 
            is_ok = (output_data is not None) and (len(errors) == 0) 
             
            if is_ok: 
                ok_count += 1 
                # Converter modelo Pydantic para dict para salvar no JSON final 
                output_dict = output_data.model_dump() 
            else: 
                output_dict = None 
 
            results.append({ 
                "file": fname, 
                "ok": is_ok, 
                "errors": errors, 
                "output": output_dict 
            }) 
             
        except Exception as e: 
            results.append({ 
                "file": fname, 
                "ok": False, 
                "errors": [f"Runtime Error: {e}"], 
                "output": None 
            }) 
 
    # 3. Consolidação 
    payload = { 
        "prompt_version": prompt_version, 
        "total": len(results), 
        "ok": ok_count, 
        "failed": len(results) - ok_count, 
        "results": results, 
    } 
 
    save_results(payload, OUT_PATH) 
    print(f"Processamento concluído. Salvo em {OUT_PATH}") 
    print(f"Sucesso: {ok_count} | Falhas: {len(results) - ok_count}") 
 
 
if __name__ == "__main__": 
    main(prompt_version="v1") 