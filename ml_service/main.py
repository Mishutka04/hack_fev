from fastapi import FastAPI
from pydantic import BaseModel


class SuggestRequest(BaseModel):
  email_from: str
  subject: str
  body: str


class SuggestResponse(BaseModel):
  suggested_reply: str


app = FastAPI(title="Enigma ML Service")


@app.get("/health")
def health() -> dict:
  return {"status": "ok"}


@app.post("/suggest-reply", response_model=SuggestResponse)
def suggest_reply(payload: SuggestRequest) -> SuggestResponse:
  # Здесь будет настоящая ML-логика (Transformers / RAG и т.д.)
  # Сейчас — простая заглушка, использующая тему и часть текста письма.
  preview = payload.body[:160].replace("\n", " ")
  suggested = (
    "Здравствуйте!\n\n"
    "Спасибо за обращение в службу поддержки. "
    "Мы получили ваш запрос по теме: \"{subject}\".\n\n"
    "Краткое содержание обращения:\n"
    "\"{preview}\"\n\n"
    "Мы изучим ситуацию и вернемся к вам с ответом в ближайшее время.\n\n"
    "С уважением,\n"
    "Команда поддержки"
  ).format(subject=payload.subject, preview=preview)

  return SuggestResponse(suggested_reply=suggested)

