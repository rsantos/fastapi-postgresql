from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Annotated
import models
from database import SessionLocal, engine
from sqlalchemy.orm import Session

app = FastAPI()
models.Base.metadata.create_all(bind=engine)


class ChoiceBase(BaseModel):
    choice_text: str
    is_correct: bool


class QuestionBase(BaseModel):
    question_text: str
    choices: List[ChoiceBase]


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]


@app.get("/questions/{question_id}")
async def read_question(question_id: int, db: db_dependency):
    question = (
        db.query(models.Questions).filter(models.Questions.id == question_id).first()
    )

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    choices = (
        db.query(models.Choices).filter(models.Choices.question_id == question_id).all()
    )
    return {
        "id": question.id,
        "question_text": question.question_text,
        "choices": [
            {
                "id": choice.id,
                "choice_text": choice.choice_text,
                "is_correct": choice.is_correct,
            }
            for choice in choices
        ],
    }


@app.get("/choices/{question_id}")
async def read_choices(question_id: int, db: db_dependency):
    choices = (
        db.query(models.Choices).filter(models.Choices.question_id == question_id).all()
    )
    if not choices:
        raise HTTPException(status_code=404, detail="Choices not found")

    return [
        {
            "id": choice.id,
            "choice_text": choice.choice_text,
            "is_correct": choice.is_correct,
        }
        for choice in choices
    ]


@app.post("/questions/")
async def create_question(question: QuestionBase, db: db_dependency):
    db_question = models.Questions(question_text=question.question_text)
    db.add(db_question)
    db.commit()
    db.refresh(db_question)

    for choice in question.choices:
        db_choice = models.Choices(
            question_id=db_question.id,
            choice_text=choice.choice_text,
            is_correct=choice.is_correct,
        )
        db.add(db_choice)

    db.commit()
    return {"id": db_question.id, "question_text": db_question.question_text}
