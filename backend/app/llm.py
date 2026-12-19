import base64
import json
import time
from typing import Protocol
import httpx
from pydantic import BaseModel, Field
from typing import Literal
from . import config

class Calculation(BaseModel):
    expression: str
    variables: dict[str,float]

class Draft(BaseModel):
    answer: str | None
    evidence_status: Literal["sufficient","partial","insufficient"]
    confidence: float = Field(ge=0,le=1)
    source_ids: list[str]
    assumptions: list[str] = []
    abstain_reason: str | None = None
    calculation: Calculation | None = None
    needs_clarification: bool = False
    candidates: list[str] = []
    value_types: dict[str,Literal["labelled","estimated"]] = {}

class Verification(BaseModel):
    supported: bool
    reason: str
    source_ids: list[str] = []

class ExtractedQuestion(BaseModel):
    number: str
    question: str
    page: int
    source_ids: list[str]
    options: dict[str,str] = {}

class QuestionSet(BaseModel):
    questions: list[ExtractedQuestion]

class SolvedQuestion(BaseModel):
    id: str
    answer: str | None
    option: str | None = None
    source_ids: list[str] = []

class AnswerSet(BaseModel):
    answers: list[SolvedQuestion]

class ItemCheck(BaseModel):
    id: str
    supported: bool
    reason: str

class AnswerChecks(BaseModel):
    checks: list[ItemCheck]

class LLMClient(Protocol):
    def complete(self, instruction: str, payload: dict, image: bytes | None = None, schema=None) -> tuple[dict, dict]: ...

class GeminiClient:
    def complete(self, instruction, payload, image=None, schema=None):
        parts=[{"text":json.dumps(payload,ensure_ascii=False)}]
        if image:
            parts.append({"inlineData":{"mimeType":"image/png","data":base64.b64encode(image).decode()}})
        body={
            "systemInstruction":{"parts":[{"text":instruction + " Return one JSON object as the root, never a JSON array." + (" Required response schema: " + json.dumps(schema.model_json_schema()) if schema else "")}]},
            "contents":[{"role":"user","parts":parts}],
            "generationConfig":{"responseMimeType":"application/json","maxOutputTokens":8192}
        }
        last=None
        for attempt in range(3):
            try:
                response=httpx.post(
                    "https://generativelanguage.googleapis.com/v1beta/models/"+config.MODEL+":generateContent",
                    json=body,headers={"x-goog-api-key":config.MODEL_KEY},timeout=60)
                response.raise_for_status()
                result=response.json()
                parts_out=result["candidates"][0]["content"]["parts"]
                parsed=json.loads("".join(p.get("text","") for p in parts_out if not p.get("thought")))
                if isinstance(parsed,list) and schema is Draft:
                    if len(parsed)==1 and isinstance(parsed[0],dict) and "evidence_status" in parsed[0]:
                        parsed=parsed[0]
                    elif parsed and all(isinstance(item,dict) and ("answer" in item or "solution" in item) for item in parsed):
                        answers=[]
                        ids=[]
                        for index,item in enumerate(parsed,1):
                            label=item.get("question") or item.get("number") or str(index)
                            answers.append(f"{label}. {item.get('answer') or item.get('solution')}")
                            ids.extend(item.get("source_ids", []))
                        parsed={"answer":"\n".join(answers),"evidence_status":"partial","confidence":0.6,"source_ids":list(dict.fromkeys(ids))}
                if schema:
                    parsed=schema.model_validate(parsed).model_dump()
                usage=result.get("usageMetadata",{})
                ti=usage.get("promptTokenCount",0)
                to=usage.get("candidatesTokenCount",0)+usage.get("thoughtsTokenCount",0)
                cost=0.0 if config.GEMINI_FREE_TIER else (ti*config.INPUT_PRICE+to*config.OUTPUT_PRICE)/1_000_000
                return parsed,{"tokens_in":ti,"tokens_out":to,"cost_usd":cost}
            except (httpx.HTTPError,ValueError,KeyError,IndexError) as exc:
                last=exc
                if attempt<2:
                    time.sleep(2**attempt)
        raise RuntimeError("Gemini request unavailable") from last

class OpenAIClient:
    def complete(self, instruction, payload, image=None, schema=None):
        content = [{"type":"text","text":json.dumps(payload,ensure_ascii=False)}]
        if image:
            content.append({"type":"image_url","image_url":{"url":"data:image/png;base64,"+base64.b64encode(image).decode()}})
        body = {"model":config.MODEL,"temperature":0,"response_format":{"type":"json_object"},
                "messages":[{"role":"system","content":instruction},{"role":"user","content":content}]}
        last = None
        for attempt in range(3):
            try:
                response = httpx.post(config.MODEL_URL+"/chat/completions",json=body,
                    headers={"Authorization":"Bearer "+config.MODEL_KEY},timeout=60)
                response.raise_for_status()
                result = response.json()
                parsed = json.loads(result["choices"][0]["message"]["content"])
                if schema:
                    parsed=schema.model_validate(parsed).model_dump()
                usage = result.get("usage",{})
                ti,to = usage.get("prompt_tokens",0),usage.get("completion_tokens",0)
                return parsed,{"tokens_in":ti,"tokens_out":to,"cost_usd":(ti*config.INPUT_PRICE+to*config.OUTPUT_PRICE)/1_000_000}
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                last = exc
                if attempt < 2:
                    time.sleep(2**attempt)
        raise RuntimeError("Model request unavailable") from last

def model_client() -> LLMClient:
    if config.MODEL_PROVIDER=="gemini":
        return GeminiClient()
    if config.MODEL_PROVIDER=="openai":
        return OpenAIClient()
    raise ValueError("Unknown model provider")
